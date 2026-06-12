#!/usr/bin/env python3
"""
C12 Gimbal Control Node - ROS2
控制 C12 云台运动，支持键盘 WASD 控制
"""

import rclpy
from rclpy.node import Node
import socket
import struct
import sys
import termios
import tty
import select
from threading import Thread


class C12GimbalController:
    """C12 云台 UDP 控制器"""

    def __init__(self, ip='192.168.144.108', port=5000):
        self.ip = ip
        self.port = port
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.settimeout(1.0)

        # 预定义的命令映射（从 SDK 代码中提取）
        # 格式: 速度(°/s) -> 命令字符串
        self.yaw_commands = {
            10.0: b"#TPUG2wGSY6469",   # 速度 100 (10.0 * 10)
            3.0: b"#TPUG2wGSY1E75",    # 速度 30 (3.0 * 10)
            0.0: b"#TPUG2wGSY0014",    # 停止
            -3.0: b"#TPUG2wGSYE276",   # 速度 -30
            -10.0: b"#TPUG2wGSY9C7B",  # 速度 -100
        }

        self.pitch_commands = {
            10.0: b"#TPUG2wGSP6460",   # 速度 100
            3.0: b"#TPUG2wGSP1E6C",    # 速度 30
            0.0: b"#TPUG2wGSP000D",    # 停止
            -3.0: b"#TPUG2wGSPE26D",   # 速度 -30
            -10.0: b"#TPUG2wGSP9C72",  # 速度 -100
        }

    def _calculate_checksum(self, cmd_without_hash):
        """计算校验和（XOR所有字符）"""
        checksum = 0
        for c in cmd_without_hash:
            checksum ^= ord(c)
        return checksum

    def _build_command(self, cmd_type, speed):
        """
        构建 C12 云台控制命令
        使用查表法获取预定义命令，否则动态生成
        """
        # 先尝试从预定义命令中查找
        if cmd_type == 'yaw' and speed in self.yaw_commands:
            return self.yaw_commands[speed]
        elif cmd_type == 'pitch' and speed in self.pitch_commands:
            return self.pitch_commands[speed]

        # 动态生成命令
        speed_int = int(abs(speed) * 10)
        if speed >= 0:
            speed_hex = f"{speed_int:02X}"
        else:
            speed_hex = f"{(256 - speed_int):02X}"

        if cmd_type == 'yaw':
            cmd_body = f"TPUG2wGSY{speed_hex}"
        elif cmd_type == 'pitch':
            cmd_body = f"TPUG2wGSP{speed_hex}"
        else:
            return None

        # 计算校验和
        checksum = self._calculate_checksum(cmd_body)
        cmd = f"#{cmd_body}{checksum:02X}"

        return cmd.encode('ascii')

    def control_yaw(self, speed):
        """
        控制偏航（左右）
        speed: -9.9 ~ +9.9 (°/s)，负数向左，正数向右
        """
        speed = max(-9.9, min(9.9, speed))
        cmd = self._build_command('yaw', speed)
        if cmd:
            print(f"[DEBUG] 发送偏航命令: {cmd} (speed={speed})")
            self.sock.sendto(cmd, (self.ip, self.port))

    def control_pitch(self, speed):
        """
        控制俯仰（上下）
        speed: -9.9 ~ +9.9 (°/s)，负数向下，正数向上
        """
        speed = max(-9.9, min(9.9, speed))
        cmd = self._build_command('pitch', speed)
        if cmd:
            print(f"[DEBUG] 发送俯仰命令: {cmd} (speed={speed})")
            self.sock.sendto(cmd, (self.ip, self.port))

    def akey_mid(self):
        """一键回中"""
        # 根据文档，发送回中命令
        cmd = b"#TPUG2wAKEY0240"  # MID
        print(f"[DEBUG] 发送回中命令: {cmd}")
        self.sock.sendto(cmd, (self.ip, self.port))

    def akey_down(self):
        """一键向下"""
        cmd = b"#TPUG2wAKEY0341"  # DOWN
        print(f"[DEBUG] 发送向下命令: {cmd}")
        self.sock.sendto(cmd, (self.ip, self.port))

    def akey_top(self):
        """一键向上"""
        cmd = b"#TPUG2wAKEY0143"  # TOP
        print(f"[DEBUG] 发送向上命令: {cmd}")
        self.sock.sendto(cmd, (self.ip, self.port))

    def stop(self):
        """停止运动"""
        self.control_yaw(0)
        self.control_pitch(0)

    def close(self):
        """关闭连接"""
        self.sock.close()


class C12GimbalControlNode(Node):
    """ROS2 C12 云台控制节点"""

    def __init__(self):
        super().__init__('c12_gimbal_control_node')

        # 参数声明
        self.declare_parameter('gimbal_ip', '192.168.144.108')
        self.declare_parameter('gimbal_port', 5000)
        self.declare_parameter('control_speed', 3.0)  # 默认速度改为 3.0°/s（预定义命令）

        # 获取参数
        gimbal_ip = self.get_parameter('gimbal_ip').value
        gimbal_port = self.get_parameter('gimbal_port').value
        self.control_speed = self.get_parameter('control_speed').value

        # 初始化云台控制器
        self.gimbal = C12GimbalController(gimbal_ip, gimbal_port)

        self.get_logger().info(f'C12 云台控制节点已启动')
        self.get_logger().info(f'云台地址: {gimbal_ip}:{gimbal_port}')
        self.get_logger().info(f'控制速度: {self.control_speed}°/s')
        self.get_logger().info('键盘控制:')
        self.get_logger().info('  W - 向上 (pitch +)')
        self.get_logger().info('  S - 向下 (pitch -)')
        self.get_logger().info('  A - 向左 (yaw -)')
        self.get_logger().info('  D - 向右 (yaw +)')
        self.get_logger().info('  Space - 回中')
        self.get_logger().info('  1 - 一键向上')
        self.get_logger().info('  2 - 一键回中')
        self.get_logger().info('  3 - 一键向下')
        self.get_logger().info('  Q/Esc - 退出')

        # 启动键盘监听线程
        self.running = True
        self.keyboard_thread = Thread(target=self._keyboard_listener, daemon=True)
        self.keyboard_thread.start()

    def _get_key(self, tty_fd):
        """获取键盘输入（非阻塞）"""
        if select.select([tty_fd], [], [], 0)[0]:
            return tty_fd.read(1).decode('utf-8', errors='ignore')
        return None

    def _keyboard_listener(self):
        """键盘监听线程"""
        tty_fd = None
        old_settings = None

        try:
            # 尝试打开 /dev/tty 以获取直接终端访问
            try:
                tty_fd = open('/dev/tty', 'rb', buffering=0)
                old_settings = termios.tcgetattr(tty_fd)
                tty.setcbreak(tty_fd.fileno())
            except (OSError, termios.error) as e:
                self.get_logger().error(f'无法打开终端设备: {e}')
                self.get_logger().error('请直接运行节点而不是通过 launch 文件:')
                self.get_logger().error('  ros2 run c12_stream_node c12_gimbal_control')
                self.running = False
                return

            while self.running and rclpy.ok():
                key = self._get_key(tty_fd)

                if key:
                    key_lower = key.lower()

                    if key_lower == 'w':
                        self.get_logger().info('向上移动')
                        self.gimbal.control_pitch(self.control_speed)
                    elif key_lower == 's':
                        self.get_logger().info('向下移动')
                        self.gimbal.control_pitch(-self.control_speed)
                    elif key_lower == 'a':
                        self.get_logger().info('向左移动')
                        self.gimbal.control_yaw(-self.control_speed)
                    elif key_lower == 'd':
                        self.get_logger().info('向右移动')
                        self.gimbal.control_yaw(self.control_speed)
                    elif key == ' ':
                        self.get_logger().info('回中')
                        self.gimbal.akey_mid()
                    elif key == '1':
                        self.get_logger().info('一键向上')
                        self.gimbal.akey_top()
                    elif key == '2':
                        self.get_logger().info('一键回中')
                        self.gimbal.akey_mid()
                    elif key == '3':
                        self.get_logger().info('一键向下')
                        self.gimbal.akey_down()
                    elif key_lower == 'q' or ord(key) == 27:  # Q 或 Esc
                        self.get_logger().info('退出控制')
                        self.running = False
                        break

        finally:
            # 恢复终端设置
            if old_settings is not None and tty_fd is not None:
                try:
                    termios.tcsetattr(tty_fd, termios.TCSADRAIN, old_settings)
                except:
                    pass
            if tty_fd is not None:
                tty_fd.close()

    def cleanup(self):
        """清理资源"""
        self.running = False
        self.gimbal.stop()
        self.gimbal.close()
        self.get_logger().info('云台控制节点已关闭')


def main(args=None):
    rclpy.init(args=args)

    node = C12GimbalControlNode()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.cleanup()
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
