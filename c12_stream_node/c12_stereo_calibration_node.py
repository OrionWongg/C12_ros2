#!/usr/bin/env python3
"""
RGB-IR双目标定节点（带实时滑条调参）
用于计算RGB和IR相机之间的单应性矩阵（Homography）

滑条控制与 c12_interactive_detector.py 完全一致，方便把交互检测器里
调好的参数直接复现到标定流程中。RGB 预处理顺序：
    反相(可选) -> CLAHE -> 去噪(二选一) -> 锐化(可选)
"""
import json
from pathlib import Path

import cv2
import numpy as np
import rclpy
from cv_bridge import CvBridge
from message_filters import ApproximateTimeSynchronizer, Subscriber
from rclpy.node import Node
from sensor_msgs.msg import Image


class C12StereoCalibrationNode(Node):
    def __init__(self) -> None:
        super().__init__("c12_stereo_calibration_node")

        # Declare parameters
        self.declare_parameter("rgb_topic", "/c12/rgb/image_raw")
        self.declare_parameter("ir_topic", "/c12/ir/image_raw")
        self.declare_parameter("chessboard_rows", 8)
        self.declare_parameter("chessboard_cols", 11)
        self.declare_parameter("min_captures", 10)
        self.declare_parameter("output_file", "homography_ir_to_rgb.json")
        self.declare_parameter("ir_calibration_file", "ir_camera_calibration.json")
        self.declare_parameter("capture_key", ord('c'))
        self.declare_parameter("calibrate_key", ord('s'))
        self.declare_parameter("quit_key", ord('q'))
        # 角点亚像素refine是否在预处理图上做（低对比度建议True）
        self.declare_parameter("refine_on_processed", True)

        # Get parameters
        rgb_topic = self.get_parameter("rgb_topic").value
        ir_topic = self.get_parameter("ir_topic").value
        self.rows = self.get_parameter("chessboard_rows").value
        self.cols = self.get_parameter("chessboard_cols").value
        self.min_captures = self.get_parameter("min_captures").value
        self.output_file = self.get_parameter("output_file").value
        self.ir_calib_file = self.get_parameter("ir_calibration_file").value
        self.capture_key = self.get_parameter("capture_key").value
        self.calibrate_key = self.get_parameter("calibrate_key").value
        self.quit_key = self.get_parameter("quit_key").value
        self.refine_on_processed = self.get_parameter("refine_on_processed").value

        # Initialize
        self.bridge = CvBridge()
        self.rgb_frame = None
        self.ir_frame = None
        self.rgb_points = []  # RGB相机中的角点
        self.ir_points = []   # IR相机中的角点

        # ---- 可调参数（与交互式检测器一致的初始值）----
        self.use_clahe = 1
        self.clip_limit = 20  # CLAHE clip limit * 0.1  -> 2.0
        self.tile_size = 8
        self.use_bilateral = 0
        self.bilateral_d = 9
        self.bilateral_sigma_color = 75
        self.bilateral_sigma_space = 75
        self.use_gaussian = 0
        self.gaussian_kernel = 5
        self.use_sharpen = 0
        self.sharpen_amount = 10  # *0.1 -> 1.0
        self.use_invert = 0

        # 加载IR相机标定参数（用于去畸变）
        self.ir_camera_matrix = None
        self.ir_dist_coeffs = None
        self._load_ir_calibration()

        # ---- 控制窗口与滑条（与 interactive detector 完全一致）----
        cv2.namedWindow("Controls")
        cv2.createTrackbar("CLAHE", "Controls", self.use_clahe, 1, self._on_trackbar)
        cv2.createTrackbar("Clip Limit x0.1", "Controls", self.clip_limit, 100, self._on_trackbar)
        cv2.createTrackbar("Tile Size", "Controls", self.tile_size, 16, self._on_trackbar)
        cv2.createTrackbar("Bilateral", "Controls", self.use_bilateral, 1, self._on_trackbar)
        cv2.createTrackbar("Bilateral d", "Controls", self.bilateral_d, 15, self._on_trackbar)
        cv2.createTrackbar("Bilateral s_color", "Controls", self.bilateral_sigma_color, 200, self._on_trackbar)
        cv2.createTrackbar("Bilateral s_space", "Controls", self.bilateral_sigma_space, 200, self._on_trackbar)
        cv2.createTrackbar("Gaussian", "Controls", self.use_gaussian, 1, self._on_trackbar)
        cv2.createTrackbar("Gaussian Kernel", "Controls", self.gaussian_kernel, 15, self._on_trackbar)
        cv2.createTrackbar("Sharpen", "Controls", self.use_sharpen, 1, self._on_trackbar)
        cv2.createTrackbar("Sharpen Amount", "Controls", self.sharpen_amount, 20, self._on_trackbar)
        cv2.createTrackbar("Invert", "Controls", self.use_invert, 1, self._on_trackbar)

        # Subscribers
        self.sub_rgb = Subscriber(self, Image, rgb_topic)
        self.sub_ir = Subscriber(self, Image, ir_topic)
        self.sync = ApproximateTimeSynchronizer(
            [self.sub_rgb, self.sub_ir], queue_size=10, slop=0.05
        )
        self.sync.registerCallback(self._on_pair)

        self.get_logger().info(
            f"Stereo calibration node started. Chessboard corners: {self.cols}x{self.rows}"
        )
        self.get_logger().info(
            "Tune trackbars until RGB shows corners, then: 'c' capture, 's' calibrate, 'q' quit"
        )

    def _on_trackbar(self, val):
        """更新参数（与 interactive detector 一致）"""
        self.use_clahe = cv2.getTrackbarPos("CLAHE", "Controls")
        self.clip_limit = cv2.getTrackbarPos("Clip Limit x0.1", "Controls")
        self.tile_size = max(1, cv2.getTrackbarPos("Tile Size", "Controls"))
        self.use_bilateral = cv2.getTrackbarPos("Bilateral", "Controls")
        self.bilateral_d = max(1, cv2.getTrackbarPos("Bilateral d", "Controls"))
        self.bilateral_sigma_color = cv2.getTrackbarPos("Bilateral s_color", "Controls")
        self.bilateral_sigma_space = cv2.getTrackbarPos("Bilateral s_space", "Controls")
        self.use_gaussian = cv2.getTrackbarPos("Gaussian", "Controls")
        self.gaussian_kernel = max(1, cv2.getTrackbarPos("Gaussian Kernel", "Controls"))
        self.use_sharpen = cv2.getTrackbarPos("Sharpen", "Controls")
        self.sharpen_amount = cv2.getTrackbarPos("Sharpen Amount", "Controls")
        self.use_invert = cv2.getTrackbarPos("Invert", "Controls")

    def _load_ir_calibration(self) -> None:
        """加载IR相机标定参数"""
        try:
            with open(self.ir_calib_file, "r") as f:
                data = json.load(f)
            self.ir_camera_matrix = np.array(data["camera_matrix"], dtype=np.float64)
            self.ir_dist_coeffs = np.array(data["distortion_coefficients"], dtype=np.float64)
            self.get_logger().info(f"Loaded IR calibration from {self.ir_calib_file}")
        except Exception as e:
            self.get_logger().warn(f"Could not load IR calibration: {e}")

    def _preprocess_rgb(self, gray_img):
        """
        RGB预处理（与 interactive detector 完全一致的顺序）：
        反相 -> CLAHE -> 去噪(二选一) -> 锐化
        """
        processed = gray_img.copy()

        # 1. 反相
        if self.use_invert:
            processed = cv2.bitwise_not(processed)

        # 2. CLAHE
        if self.use_clahe:
            clip_limit = max(1.0, self.clip_limit / 10.0)
            tile_size = max(1, self.tile_size)
            clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=(tile_size, tile_size))
            processed = clahe.apply(processed)

        # 3. 去噪（二选一）
        if self.use_bilateral:
            d = self.bilateral_d | 1
            processed = cv2.bilateralFilter(
                processed, d,
                self.bilateral_sigma_color,
                self.bilateral_sigma_space,
            )
        elif self.use_gaussian:
            k = self.gaussian_kernel | 1
            processed = cv2.GaussianBlur(processed, (k, k), 0)

        # 4. 锐化
        if self.use_sharpen:
            amount = self.sharpen_amount / 10.0
            blurred = cv2.GaussianBlur(processed, (0, 0), 3)
            processed = cv2.addWeighted(processed, 1.0 + amount, blurred, -amount, 0)

        return processed

    def _detect_chessboard(self, gray_img):
        """检测棋盘格，输入应为已预处理灰度图。返回 (ret, corners)"""
        flags_list = [
            cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_NORMALIZE_IMAGE,
            cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_NORMALIZE_IMAGE + cv2.CALIB_CB_FAST_CHECK,
            cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_NORMALIZE_IMAGE + cv2.CALIB_CB_EXHAUSTIVE,
            cv2.CALIB_CB_ADAPTIVE_THRESH,
            cv2.CALIB_CB_NORMALIZE_IMAGE,
            0,
        ]
        for flags in flags_list:
            ret, corners = cv2.findChessboardCorners(gray_img, (self.cols, self.rows), flags)
            if ret:
                return True, corners
        return False, None

    def _on_pair(self, rgb_msg: Image, ir_msg: Image) -> None:
        """处理同步的RGB和IR图像"""
        try:
            # 解码图像
            self.rgb_frame = self.bridge.imgmsg_to_cv2(rgb_msg, desired_encoding="bgr8")
            ir_raw = self.bridge.imgmsg_to_cv2(ir_msg, desired_encoding="passthrough")

            # IR转灰度
            if ir_raw.ndim == 3:
                self.ir_frame = cv2.cvtColor(ir_raw, cv2.COLOR_BGR2GRAY)
            else:
                self.ir_frame = ir_raw

            # 如果有IR标定参数，先去畸变
            if self.ir_camera_matrix is not None:
                self.ir_frame = cv2.undistort(
                    self.ir_frame, self.ir_camera_matrix, self.ir_dist_coeffs
                )

            # ---- RGB: 预处理 -> 检测 ----
            rgb_gray = cv2.cvtColor(self.rgb_frame, cv2.COLOR_BGR2GRAY)
            rgb_proc = self._preprocess_rgb(rgb_gray)
            rgb_ret, rgb_corners = self._detect_chessboard(rgb_proc)

            # ---- IR: 直接检测 ----
            ir_ret, ir_corners = self._detect_chessboard(self.ir_frame)

            # 显示
            rgb_display = self.rgb_frame.copy()
            ir_display = cv2.cvtColor(self.ir_frame, cv2.COLOR_GRAY2BGR)

            if rgb_ret and ir_ret:
                criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001)
                rgb_refine_src = rgb_proc if self.refine_on_processed else rgb_gray
                rgb_corners = cv2.cornerSubPix(
                    rgb_refine_src, rgb_corners, (11, 11), (-1, -1), criteria
                )
                ir_corners = cv2.cornerSubPix(
                    self.ir_frame, ir_corners, (11, 11), (-1, -1), criteria
                )
                cv2.drawChessboardCorners(rgb_display, (self.cols, self.rows), rgb_corners, rgb_ret)
                cv2.drawChessboardCorners(ir_display, (self.cols, self.rows), ir_corners, ir_ret)
                ok_msg = "Both detected! Press 'c' to capture"
                cv2.putText(rgb_display, ok_msg, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                cv2.putText(ir_display, ok_msg, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            else:
                status = []
                if not rgb_ret:
                    status.append("RGB")
                if not ir_ret:
                    status.append("IR")
                msg = f"No chessboard in: {', '.join(status)}"
                cv2.putText(rgb_display, msg, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                cv2.putText(ir_display, msg, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)

            count_msg = f"Captured: {len(self.rgb_points)}/{self.min_captures}"
            cv2.putText(rgb_display, count_msg, (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)
            cv2.putText(ir_display, count_msg, (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)

            # 调试窗口：预处理后的RGB灰度 + 检测器实际看到的二值图
            rgb_thresh = cv2.adaptiveThreshold(
                rgb_proc, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 11, 2
            )
            cv2.imshow("RGB Processed", rgb_proc)
            cv2.imshow("RGB Thresh (what detector sees)", rgb_thresh)
            cv2.imshow("RGB", rgb_display)
            cv2.imshow("IR", ir_display)
            key = cv2.waitKey(1) & 0xFF

            # 按键
            if key == self.capture_key:
                if rgb_ret and ir_ret:
                    self.rgb_points.append(rgb_corners.reshape(-1, 2))
                    self.ir_points.append(ir_corners.reshape(-1, 2))
                    self.get_logger().info(
                        f"Captured pair {len(self.rgb_points)}/{self.min_captures}"
                    )
                else:
                    self.get_logger().warn(
                        "Cannot capture: chessboard not detected in both cameras"
                    )
            elif key == self.calibrate_key:
                if len(self.rgb_points) >= self.min_captures:
                    self._compute_homography()
                else:
                    self.get_logger().warn(
                        f"Need at least {self.min_captures} pairs, got {len(self.rgb_points)}"
                    )
            elif key == self.quit_key:
                raise KeyboardInterrupt

        except Exception as e:
            self.get_logger().error(f"Error processing images: {e}")

    def _compute_homography(self) -> None:
        """计算单应性矩阵"""
        self.get_logger().info(
            f"Computing homography with {len(self.rgb_points)} point pairs..."
        )
        all_rgb_pts = np.vstack(self.rgb_points)
        all_ir_pts = np.vstack(self.ir_points)

        H, mask = cv2.findHomography(all_ir_pts, all_rgb_pts, cv2.RANSAC, 5.0)
        if H is None:
            self.get_logger().error("Failed to compute homography!")
            return

        ir_pts_h = np.hstack([all_ir_pts, np.ones((len(all_ir_pts), 1))])
        projected = (H @ ir_pts_h.T).T
        projected = projected[:, :2] / projected[:, 2:3]
        errors = np.linalg.norm(all_rgb_pts - projected, axis=1)
        mean_error = np.mean(errors)
        inliers = int(np.sum(mask))

        self.get_logger().info("Homography computed successfully!")
        self.get_logger().info(f"Mean reprojection error: {mean_error:.4f} pixels")
        self.get_logger().info(
            f"Inliers: {inliers}/{len(errors)} ({100*inliers/len(errors):.1f}%)"
        )

        output_data = {
            "homography_ir_to_rgb": H.tolist(),
            "mean_reprojection_error": float(mean_error),
            "num_point_pairs": len(self.rgb_points),
            "inlier_ratio": float(inliers / len(errors)),
            "chessboard_size": [self.cols, self.rows],
        }
        output_path = Path(self.output_file).resolve()
        with open(output_path, "w") as f:
            json.dump(output_data, f, indent=2)

        self.get_logger().info(f"Homography saved to: {output_path}")
        self.get_logger().info(f"Matrix:\n{H}")
        self._visualize_alignment(H)

    def _visualize_alignment(self, H: np.ndarray) -> None:
        """可视化配准效果"""
        if self.rgb_frame is None or self.ir_frame is None:
            return
        h, w = self.rgb_frame.shape[:2]
        ir_bgr = cv2.cvtColor(self.ir_frame, cv2.COLOR_GRAY2BGR)
        ir_aligned = cv2.warpPerspective(ir_bgr, H, (w, h))
        overlay = cv2.addWeighted(self.rgb_frame, 0.6, ir_aligned, 0.4, 0)
        cv2.putText(
            overlay, "Alignment preview (press any key to continue)",
            (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2,
        )
        cv2.imshow("Aligned", overlay)
        cv2.waitKey(0)
        cv2.destroyWindow("Aligned")

    def destroy_node(self) -> bool:
        cv2.destroyAllWindows()
        return super().destroy_node()


def main(args=None) -> None:
    rclpy.init(args=args)
    node = C12StereoCalibrationNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()