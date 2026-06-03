#!/usr/bin/env python3
import os
import threading
import time
from typing import Optional

import cv2
import rclpy
from cv_bridge import CvBridge
from rclpy.node import Node
from sensor_msgs.msg import Image


class StreamReader:
    def __init__(self, uri: str, stream_name: str, rtsp_transport: str):
        self.uri = uri
        self.stream_name = stream_name
        self.rtsp_transport = rtsp_transport
        self.cap: Optional[cv2.VideoCapture] = None
        self.lock = threading.Lock()
        self.frame = None
        self.running = False
        self.thread: Optional[threading.Thread] = None
        self.last_ok_time = 0.0

    def start(self) -> None:
        self.running = True
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.thread.start()

    def stop(self) -> None:
        self.running = False
        if self.thread is not None:
            self.thread.join(timeout=1.0)
        if self.cap is not None:
            self.cap.release()
            self.cap = None

    def read(self):
        with self.lock:
            return None if self.frame is None else self.frame.copy()

    def _open(self) -> bool:
        if self.cap is not None:
            self.cap.release()
            self.cap = None
        if self.uri.startswith("rtsp://"):
            transport = self.rtsp_transport.lower()
            if transport in ("tcp", "udp"):
                os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = f"rtsp_transport;{transport}"
        self.cap = cv2.VideoCapture(self.uri, cv2.CAP_FFMPEG)
        if self.cap is not None and self.cap.isOpened():
            self.last_ok_time = time.time()
            return True
        return False

    def _loop(self) -> None:
        while self.running:
            if self.cap is None or not self.cap.isOpened():
                if not self._open():
                    time.sleep(1.0)
                    continue
            ok, frame = self.cap.read()
            if not ok or frame is None:
                time.sleep(0.05)
                if time.time() - self.last_ok_time > 2.0:
                    self._open()
                continue
            self.last_ok_time = time.time()
            with self.lock:
                self.frame = frame


class C12DualStreamNode(Node):
    def __init__(self) -> None:
        super().__init__("c12_dual_stream_node")
        self.declare_parameter(
            "rgb_uri",
            "rtsp://192.168.144.108:554/stream=1",
        )
        self.declare_parameter(
            "ir_uri",
            "rtsp://192.168.144.108:555/stream=2",
        )
        self.declare_parameter("rgb_topic", "/c12/rgb/image_raw")
        self.declare_parameter("ir_topic", "/c12/ir/image_raw")
        self.declare_parameter("fps", 30.0)
        self.declare_parameter("show_window", True)
        self.declare_parameter("ir_grayscale", False)
        self.declare_parameter("rtsp_transport", "tcp")

        rgb_uri = self.get_parameter("rgb_uri").get_parameter_value().string_value
        ir_uri = self.get_parameter("ir_uri").get_parameter_value().string_value
        rgb_topic = self.get_parameter("rgb_topic").get_parameter_value().string_value
        ir_topic = self.get_parameter("ir_topic").get_parameter_value().string_value
        fps = self.get_parameter("fps").get_parameter_value().double_value
        self.show_window = self.get_parameter("show_window").get_parameter_value().bool_value
        self.ir_grayscale = self.get_parameter("ir_grayscale").get_parameter_value().bool_value
        rtsp_transport = (
            self.get_parameter("rtsp_transport").get_parameter_value().string_value
        )

        self.bridge = CvBridge()
        self.rgb_pub = self.create_publisher(Image, rgb_topic, 10)
        self.ir_pub = self.create_publisher(Image, ir_topic, 10)

        self.rgb_reader = StreamReader(rgb_uri, "rgb", rtsp_transport)
        self.ir_reader = StreamReader(ir_uri, "ir", rtsp_transport)
        self.rgb_reader.start()
        self.ir_reader.start()

        timer_period = 1.0 / max(1.0, fps)
        self.timer = self.create_timer(timer_period, self._publish_once)

        self.get_logger().info(
            f"C12 dual stream node started. rgb_uri={rgb_uri}, ir_uri={ir_uri}, rtsp_transport={rtsp_transport}"
        )

    def _publish_once(self) -> None:
        rgb_frame = self.rgb_reader.read()
        ir_frame = self.ir_reader.read()
        now = self.get_clock().now().to_msg()

        if rgb_frame is not None:
            rgb_msg = self.bridge.cv2_to_imgmsg(rgb_frame, encoding="bgr8")
            rgb_msg.header.stamp = now
            rgb_msg.header.frame_id = "c12_rgb_optical_frame"
            self.rgb_pub.publish(rgb_msg)

        if ir_frame is not None:
            if self.ir_grayscale and len(ir_frame.shape) == 3:
                ir_frame = cv2.cvtColor(ir_frame, cv2.COLOR_BGR2GRAY)
            encoding = "mono8" if len(ir_frame.shape) == 2 else "bgr8"
            ir_msg = self.bridge.cv2_to_imgmsg(ir_frame, encoding=encoding)
            ir_msg.header.stamp = now
            ir_msg.header.frame_id = "c12_ir_optical_frame"
            self.ir_pub.publish(ir_msg)

        if self.show_window:
            if rgb_frame is not None:
                cv2.imshow("C12 RGB", rgb_frame)
            if ir_frame is not None:
                cv2.imshow("C12 IR", ir_frame)
            cv2.waitKey(1)

    def destroy_node(self) -> bool:
        self.rgb_reader.stop()
        self.ir_reader.stop()
        cv2.destroyAllWindows()
        return super().destroy_node()


def main(args=None) -> None:
    rclpy.init(args=args)
    node = C12DualStreamNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
