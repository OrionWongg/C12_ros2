#!/usr/bin/env python3
import json
import os
from typing import Optional

import cv2
import numpy as np
import rclpy
from cv_bridge import CvBridge
from message_filters import ApproximateTimeSynchronizer, Subscriber
from rclpy.node import Node
from sensor_msgs.msg import Image


class C12FusionNode(Node):
    def __init__(self) -> None:
        super().__init__("c12_fusion_node")

        self.declare_parameter("rgb_topic", "/c12/rgb/image_raw")
        self.declare_parameter("ir_topic", "/c12/ir/image_raw")
        self.declare_parameter("fused_topic", "/c12/fused/image_raw")
        self.declare_parameter("aligned_ir_topic", "/c12/ir/aligned/image_raw")
        self.declare_parameter("rgbt_topic", "/c12/rgbt/image_raw")
        self.declare_parameter("homography_json", "")
        self.declare_parameter("homography_matrix", [0.0] * 9)
        self.declare_parameter("rgb_weight", 0.6)
        self.declare_parameter("ir_weight", 0.4)
        self.declare_parameter("ir_colormap", "JET")
        self.declare_parameter("slop_ms", 50.0)
        self.declare_parameter("queue_size", 10)

        self.rgb_topic = self.get_parameter("rgb_topic").value
        self.ir_topic = self.get_parameter("ir_topic").value
        self.fused_topic = self.get_parameter("fused_topic").value
        self.aligned_ir_topic = self.get_parameter("aligned_ir_topic").value
        self.rgbt_topic = self.get_parameter("rgbt_topic").value
        self.rgb_weight = float(self.get_parameter("rgb_weight").value)
        self.ir_weight = float(self.get_parameter("ir_weight").value)
        self.colormap_name = str(self.get_parameter("ir_colormap").value).upper()
        slop = float(self.get_parameter("slop_ms").value) / 1000.0
        queue_size = int(self.get_parameter("queue_size").value)

        self.H = self._load_homography()
        if self.H is not None:
            self.get_logger().info(f"Loaded homography IR->RGB:\n{self.H}")
        else:
            self.get_logger().info("No homography provided — IR will be center-aligned to RGB")

        self.bridge = CvBridge()

        self.pub_fused = self.create_publisher(Image, self.fused_topic, 10)
        self.pub_aligned_ir = self.create_publisher(Image, self.aligned_ir_topic, 10)
        self.pub_rgbt = self.create_publisher(Image, self.rgbt_topic, 10)

        self.sub_rgb = Subscriber(self, Image, self.rgb_topic)
        self.sub_ir = Subscriber(self, Image, self.ir_topic)
        self.sync = ApproximateTimeSynchronizer(
            [self.sub_rgb, self.sub_ir], queue_size=queue_size, slop=slop
        )
        self.sync.registerCallback(self._on_pair)

        self.get_logger().info(
            f"Subscribed: rgb='{self.rgb_topic}', ir='{self.ir_topic}'. "
            f"Publishing fused='{self.fused_topic}', aligned_ir='{self.aligned_ir_topic}', rgbt='{self.rgbt_topic}'."
        )

    def _load_homography(self) -> Optional[np.ndarray]:
        json_path = str(self.get_parameter("homography_json").value)
        if json_path:
            if not os.path.isfile(json_path):
                raise RuntimeError(f"homography_json not found: {json_path}")
            with open(json_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            H = np.array(data["homography_ir_to_rgb"], dtype=np.float64)
            if H.shape != (3, 3):
                raise RuntimeError("homography_ir_to_rgb must be 3x3")
            return H

        flat = list(self.get_parameter("homography_matrix").value)
        if len(flat) == 9 and any(abs(v) > 1e-12 for v in flat):
            return np.array(flat, dtype=np.float64).reshape(3, 3)

        return None

    def _colormap(self) -> Optional[int]:
        mapping = {
            "JET": cv2.COLORMAP_JET,
            "HOT": cv2.COLORMAP_HOT,
            "INFERNO": cv2.COLORMAP_INFERNO,
            "MAGMA": cv2.COLORMAP_MAGMA,
            "PLASMA": cv2.COLORMAP_PLASMA,
            "TURBO": cv2.COLORMAP_TURBO,
            "BONE": cv2.COLORMAP_BONE,
            "NONE": None,
        }
        return mapping.get(self.colormap_name, cv2.COLORMAP_JET)

    def _ir_to_bgr(self, ir: np.ndarray) -> np.ndarray:
        if ir.ndim == 2:
            gray = ir
            if gray.dtype != np.uint8:
                gray = cv2.normalize(gray, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
            cmap = self._colormap()
            if cmap is None:
                return cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
            return cv2.applyColorMap(gray, cmap)

        if ir.ndim == 3 and ir.shape[2] == 3:
            return ir
        return cv2.cvtColor(ir, cv2.COLOR_GRAY2BGR)

    def _on_pair(self, rgb_msg: Image, ir_msg: Image) -> None:
        try:
            rgb = self.bridge.imgmsg_to_cv2(rgb_msg, desired_encoding="bgr8")
        except Exception as exc:
            self.get_logger().warn(f"RGB decode failed: {exc}")
            return
        try:
            ir_raw = self.bridge.imgmsg_to_cv2(ir_msg, desired_encoding="passthrough")
        except Exception as exc:
            self.get_logger().warn(f"IR decode failed: {exc}")
            return

        ir_bgr = self._ir_to_bgr(ir_raw)
        h, w = rgb.shape[:2]
        ir_h, ir_w = ir_bgr.shape[:2]

        # 将IR原始灰度图对齐到RGB空间（用于RGBT）
        if ir_raw.ndim == 3:
            ir_gray = cv2.cvtColor(ir_raw, cv2.COLOR_BGR2GRAY)
        else:
            ir_gray = ir_raw

        # 确保IR灰度图是uint8
        if ir_gray.dtype != np.uint8:
            ir_gray = cv2.normalize(ir_gray, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)

        if self.H is not None:
            aligned_ir = cv2.warpPerspective(ir_bgr, self.H, (w, h))
            aligned_ir_gray = cv2.warpPerspective(ir_gray, self.H, (w, h))
            fused = cv2.addWeighted(rgb, self.rgb_weight, aligned_ir, self.ir_weight, 0.0)
        else:
            # center IR on RGB canvas
            off_x = (w - ir_w) // 2
            off_y = (h - ir_h) // 2
            aligned_ir = np.zeros((h, w, 3), dtype=np.uint8)
            aligned_ir_gray = np.zeros((h, w), dtype=np.uint8)
            x1 = max(off_x, 0)
            y1 = max(off_y, 0)
            x2 = min(off_x + ir_w, w)
            y2 = min(off_y + ir_h, h)
            src_x1 = x1 - off_x
            src_y1 = y1 - off_y
            aligned_ir[y1:y2, x1:x2] = ir_bgr[src_y1:src_y1 + (y2 - y1), src_x1:src_x1 + (x2 - x1)]
            aligned_ir_gray[y1:y2, x1:x2] = ir_gray[src_y1:src_y1 + (y2 - y1), src_x1:src_x1 + (x2 - x1)]
            fused = rgb.copy()
            roi = fused[y1:y2, x1:x2]
            fused[y1:y2, x1:x2] = cv2.addWeighted(roi, self.rgb_weight, aligned_ir[y1:y2, x1:x2], self.ir_weight, 0.0)

        # 创建RGBT四通道图像 (BGR + Thermal)
        rgbt = np.dstack([rgb, aligned_ir_gray])  # Shape: (h, w, 4)

        fused_msg = self.bridge.cv2_to_imgmsg(fused, encoding="bgr8")
        fused_msg.header = rgb_msg.header
        self.pub_fused.publish(fused_msg)

        aligned_msg = self.bridge.cv2_to_imgmsg(aligned_ir, encoding="bgr8")
        aligned_msg.header = rgb_msg.header
        self.pub_aligned_ir.publish(aligned_msg)

        # 发布RGBT图像 (使用bgra8编码)
        rgbt_msg = self.bridge.cv2_to_imgmsg(rgbt, encoding="bgra8")
        rgbt_msg.header = rgb_msg.header
        self.pub_rgbt.publish(rgbt_msg)


def main() -> None:
    rclpy.init()
    node = C12FusionNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
