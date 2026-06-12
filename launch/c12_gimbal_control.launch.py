#!/usr/bin/env python3
"""
Launch file for C12 Gimbal Control Node
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    """生成 launch 描述"""

    # 声明启动参数
    gimbal_ip_arg = DeclareLaunchArgument(
        'gimbal_ip',
        default_value='192.168.144.108',
        description='C12 云台 IP 地址'
    )

    gimbal_port_arg = DeclareLaunchArgument(
        'gimbal_port',
        default_value='5000',
        description='C12 云台 UDP 端口'
    )

    control_speed_arg = DeclareLaunchArgument(
        'control_speed',
        default_value='3.0',
        description='云台控制速度 (°/s)，默认 3.0 使用预定义命令'
    )

    # C12 云台控制节点
    c12_gimbal_control_node = Node(
        package='c12_stream_node',
        executable='c12_gimbal_control',
        name='c12_gimbal_control_node',
        output='screen',
        emulate_tty=True,
        prefix='xterm -e',
        parameters=[{
            'gimbal_ip': LaunchConfiguration('gimbal_ip'),
            'gimbal_port': LaunchConfiguration('gimbal_port'),
            'control_speed': LaunchConfiguration('control_speed'),
        }]
    )

    return LaunchDescription([
        gimbal_ip_arg,
        gimbal_port_arg,
        control_speed_arg,
        c12_gimbal_control_node,
    ])
