#!/usr/bin/env python3
"""
C12 完整系统 Launch 文件
同时启动：
1. 双路视频流（RGB + 红外）
2. 云台键盘控制
3. 图像融合节点
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare
import os


def generate_launch_description():
    """生成 launch 描述"""

    # 获取包的共享目录
    pkg_share = FindPackageShare('c12_stream_node')

    # ========== 视频流参数 ==========
    rgb_uri_arg = DeclareLaunchArgument(
        'rgb_uri',
        default_value='rtsp://192.168.144.108:554/stream=1',
        description='C12 RGB 视频流 RTSP URI'
    )

    ir_uri_arg = DeclareLaunchArgument(
        'ir_uri',
        default_value='rtsp://192.168.144.108:555/stream=2',
        description='C12 红外视频流 RTSP URI'
    )

    rtsp_transport_arg = DeclareLaunchArgument(
        'rtsp_transport',
        default_value='tcp',
        description='RTSP 传输协议 (tcp/udp)'
    )

    # ========== 云台控制参数 ==========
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
        description='云台控制速度 (°/s)'
    )

    # ========== 图像融合参数 ==========
    homography_json_arg = DeclareLaunchArgument(
        'homography_json',
        default_value=PathJoinSubstitution([
            pkg_share,
            'config',
            'homography_ir_to_rgb.json'
        ]),
        description='单应性矩阵标定文件路径'
    )

    ir_colormap_arg = DeclareLaunchArgument(
        'ir_colormap',
        default_value='JET',
        description='红外伪彩映射 (JET/HOT/BONE/etc.)'
    )

    rgb_weight_arg = DeclareLaunchArgument(
        'rgb_weight',
        default_value='0.6',
        description='RGB 图像融合权重'
    )

    ir_weight_arg = DeclareLaunchArgument(
        'ir_weight',
        default_value='0.4',
        description='红外图像融合权重'
    )

    # ========== 节点定义 ==========

    # 1. 双路视频流节点
    dual_stream_node = Node(
        package='c12_stream_node',
        executable='c12_dual_stream_node',
        name='c12_dual_stream_node',
        output='screen',
        parameters=[{
            'rgb_uri': LaunchConfiguration('rgb_uri'),
            'ir_uri': LaunchConfiguration('ir_uri'),
            'rtsp_transport': LaunchConfiguration('rtsp_transport'),
        }]
    )

    # 2. 云台控制节点
    gimbal_control_node = Node(
        package='c12_stream_node',
        executable='c12_gimbal_control',
        name='c12_gimbal_control_node',
        output='screen',
        parameters=[{
            'gimbal_ip': LaunchConfiguration('gimbal_ip'),
            'gimbal_port': LaunchConfiguration('gimbal_port'),
            'control_speed': LaunchConfiguration('control_speed'),
        }]
    )

    # 3. 图像融合节点
    fusion_node = Node(
        package='c12_stream_node',
        executable='c12_fusion_node',
        name='c12_fusion_node',
        output='screen',
        parameters=[{
            'homography_json': LaunchConfiguration('homography_json'),
            'ir_colormap': LaunchConfiguration('ir_colormap'),
            'rgb_weight': LaunchConfiguration('rgb_weight'),
            'ir_weight': LaunchConfiguration('ir_weight'),
        }]
    )

    return LaunchDescription([
        # 参数声明
        rgb_uri_arg,
        ir_uri_arg,
        rtsp_transport_arg,
        gimbal_ip_arg,
        gimbal_port_arg,
        control_speed_arg,
        homography_json_arg,
        ir_colormap_arg,
        rgb_weight_arg,
        ir_weight_arg,
        # 节点启动
        dual_stream_node,
        gimbal_control_node,
        fusion_node,
    ])
