#!/usr/bin/env python3
import json
import os
from pathlib import Path

import cv2
import numpy as np
import rclpy
from cv_bridge import CvBridge
from rclpy.node import Node
from sensor_msgs.msg import Image


class C12IRCalibrationNode(Node):
    def __init__(self) -> None:
        super().__init__("c12_ir_calibration_node")

        # Declare parameters
        self.declare_parameter("ir_topic", "/c12/ir/image_raw")
        self.declare_parameter("chessboard_rows", 8)  # 内部角点行数 (9格-1)
        self.declare_parameter("chessboard_cols", 11)  # 内部角点列数 (12格-1)
        self.declare_parameter("square_size", 25.0)  # 格子尺寸 mm
        self.declare_parameter("min_captures", 15)  # 最少需要的标定图像数量
        self.declare_parameter("output_file", "ir_camera_calibration.json")
        self.declare_parameter("capture_key", ord('c'))  # 按'c'键捕获
        self.declare_parameter("calibrate_key", ord('s'))  # 按's'键开始标定
        self.declare_parameter("quit_key", ord('q'))  # 按'q'键退出

        # Get parameters
        ir_topic = self.get_parameter("ir_topic").get_parameter_value().string_value
        self.rows = self.get_parameter("chessboard_rows").get_parameter_value().integer_value
        self.cols = self.get_parameter("chessboard_cols").get_parameter_value().integer_value
        self.square_size = self.get_parameter("square_size").get_parameter_value().double_value
        self.min_captures = self.get_parameter("min_captures").get_parameter_value().integer_value
        self.output_file = self.get_parameter("output_file").get_parameter_value().string_value
        self.capture_key = self.get_parameter("capture_key").get_parameter_value().integer_value
        self.calibrate_key = self.get_parameter("calibrate_key").get_parameter_value().integer_value
        self.quit_key = self.get_parameter("quit_key").get_parameter_value().integer_value

        # Initialize
        self.bridge = CvBridge()
        self.current_frame = None
        self.objpoints = []  # 3D世界坐标点
        self.imgpoints = []  # 2D图像坐标点
        self.image_size = None

        # 准备棋盘格的3D坐标 (0,0,0), (25,0,0), (50,0,0) ...
        objp = np.zeros((self.rows * self.cols, 3), np.float32)
        objp[:, :2] = np.mgrid[0:self.cols, 0:self.rows].T.reshape(-1, 2)
        objp *= self.square_size
        self.objp = objp

        # Subscribe to IR image
        self.ir_sub = self.create_subscription(
            Image, ir_topic, self._ir_callback, 10
        )

        self.get_logger().info(
            f"IR calibration node started. Chessboard: {self.cols}x{self.rows}, "
            f"Square: {self.square_size}mm"
        )
        self.get_logger().info(
            f"Press 'c' to capture, 's' to calibrate (min {self.min_captures} images), 'q' to quit"
        )

    def _ir_callback(self, msg: Image) -> None:
        try:
            # 转换为OpenCV格式
            if msg.encoding == "mono8":
                frame = self.bridge.imgmsg_to_cv2(msg, desired_encoding="mono8")
            else:
                frame = self.bridge.imgmsg_to_cv2(msg, desired_encoding="bgr8")
                frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

            self.current_frame = frame

            if self.image_size is None:
                self.image_size = (frame.shape[1], frame.shape[0])

            # 检测棋盘格角点
            ret, corners = cv2.findChessboardCorners(
                frame,
                (self.cols, self.rows),
                cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_NORMALIZE_IMAGE
            )

            # 显示图像
            display_frame = cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR)

            if ret:
                # 亚像素精度优化
                criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001)
                corners_refined = cv2.cornerSubPix(frame, corners, (11, 11), (-1, -1), criteria)

                # 绘制角点
                cv2.drawChessboardCorners(display_frame, (self.cols, self.rows), corners_refined, ret)

                # 显示提示信息
                cv2.putText(
                    display_frame,
                    f"Chessboard detected! Press 'c' to capture",
                    (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 255, 0),
                    2
                )
            else:
                cv2.putText(
                    display_frame,
                    f"No chessboard detected",
                    (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 0, 255),
                    2
                )

            # 显示已捕获的图像数量
            cv2.putText(
                display_frame,
                f"Captured: {len(self.imgpoints)}/{self.min_captures}",
                (10, 60),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 255, 0),
                2
            )

            cv2.imshow("IR Calibration", display_frame)
            key = cv2.waitKey(1) & 0xFF

            # 处理按键
            if key == self.capture_key:
                if ret:
                    self.objpoints.append(self.objp)
                    self.imgpoints.append(corners_refined)
                    self.get_logger().info(
                        f"Captured image {len(self.imgpoints)}/{self.min_captures}"
                    )
                else:
                    self.get_logger().warn("Cannot capture: no chessboard detected")

            elif key == self.calibrate_key:
                if len(self.imgpoints) >= self.min_captures:
                    self._calibrate()
                else:
                    self.get_logger().warn(
                        f"Need at least {self.min_captures} images, got {len(self.imgpoints)}"
                    )

            elif key == self.quit_key:
                self.get_logger().info("Quitting...")
                raise KeyboardInterrupt

        except Exception as e:
            self.get_logger().error(f"Error processing image: {e}")

    def _calibrate(self) -> None:
        """执行相机标定"""
        self.get_logger().info(f"Starting calibration with {len(self.imgpoints)} images...")

        # 执行标定
        ret, camera_matrix, dist_coeffs, rvecs, tvecs = cv2.calibrateCamera(
            self.objpoints,
            self.imgpoints,
            self.image_size,
            None,
            None
        )

        if not ret:
            self.get_logger().error("Calibration failed!")
            return

        # 计算重投影误差
        mean_error = 0
        for i in range(len(self.objpoints)):
            imgpoints2, _ = cv2.projectPoints(
                self.objpoints[i], rvecs[i], tvecs[i], camera_matrix, dist_coeffs
            )
            error = cv2.norm(self.imgpoints[i], imgpoints2, cv2.NORM_L2) / len(imgpoints2)
            mean_error += error

        mean_error /= len(self.objpoints)

        self.get_logger().info(f"Calibration successful!")
        self.get_logger().info(f"Mean reprojection error: {mean_error:.4f} pixels")

        # 保存标定结果
        calibration_data = {
            "image_width": self.image_size[0],
            "image_height": self.image_size[1],
            "camera_matrix": camera_matrix.tolist(),
            "distortion_coefficients": dist_coeffs.tolist(),
            "mean_reprojection_error": float(mean_error),
            "num_images": len(self.imgpoints),
            "chessboard_size": [self.cols, self.rows],
            "square_size_mm": self.square_size
        }

        output_path = Path(self.output_file).resolve()
        with open(output_path, 'w') as f:
            json.dump(calibration_data, f, indent=2)

        self.get_logger().info(f"Calibration saved to: {output_path}")
        self.get_logger().info(f"Camera matrix:\n{camera_matrix}")
        self.get_logger().info(f"Distortion coefficients:\n{dist_coeffs.ravel()}")

        # 显示去畸变效果
        if self.current_frame is not None:
            undistorted = cv2.undistort(self.current_frame, camera_matrix, dist_coeffs)
            display_undistorted = cv2.cvtColor(undistorted, cv2.COLOR_GRAY2BGR)
            cv2.putText(
                display_undistorted,
                "Undistorted (press any key to continue)",
                (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 0),
                2
            )
            cv2.imshow("Undistorted", display_undistorted)
            cv2.waitKey(0)
            cv2.destroyWindow("Undistorted")

    def destroy_node(self) -> bool:
        cv2.destroyAllWindows()
        return super().destroy_node()


def main(args=None) -> None:
    rclpy.init(args=args)
    node = C12IRCalibrationNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
