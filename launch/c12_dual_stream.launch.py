from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription(
        [
            DeclareLaunchArgument(
                "rgb_uri",
                default_value="rtsp://192.168.144.108:554/stream=1",
            ),
            DeclareLaunchArgument(
                "ir_uri",
                default_value="rtsp://192.168.144.108:555/stream=2",
            ),
            DeclareLaunchArgument("rtsp_transport", default_value="tcp"),
            DeclareLaunchArgument("show_window", default_value="true"),
            DeclareLaunchArgument("ir_grayscale", default_value="false"),
            Node(
                package="c12_stream_node",
                executable="c12_dual_stream_node",
                output="screen",
                parameters=[
                    {
                        "rgb_uri": LaunchConfiguration("rgb_uri"),
                        "ir_uri": LaunchConfiguration("ir_uri"),
                        "rtsp_transport": LaunchConfiguration("rtsp_transport"),
                        "show_window": LaunchConfiguration("show_window"),
                        "ir_grayscale": LaunchConfiguration("ir_grayscale"),
                    }
                ],
            ),
        ]
    )
