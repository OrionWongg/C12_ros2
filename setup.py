from setuptools import setup


package_name = "c12_stream_node"


setup(
    name=package_name,
    version="0.1.0",
    packages=[package_name],
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
        ("share/" + package_name + "/launch", [
            "launch/c12_dual_stream.launch.py",
            "launch/c12_gimbal_control.launch.py",
            "launch/c12_full_system.launch.py",
        ]),
        ("share/" + package_name + "/config", [
            "config/homography_ir_to_rgb.json",
            "config/ir_camera_calibration.json",
        ]),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="qianhai",
    maintainer_email="qianhai@example.com",
    description="ROS2 node for C12 RGB and infrared streams.",
    license="MIT",
    tests_require=["pytest"],
    entry_points={
        "console_scripts": [
            "c12_dual_stream_node = c12_stream_node.c12_dual_stream_node:main",
            "c12_fusion_node = c12_stream_node.c12_fusion_node:main",
            "c12_ir_calibration_node = c12_stream_node.c12_ir_calibration_node:main",
            "c12_stereo_calibration_node = c12_stream_node.c12_stereo_calibration_node:main",
            "c12_gimbal_control = c12_stream_node.c12_gimbal_control_node:main",
        ],
    },
)
