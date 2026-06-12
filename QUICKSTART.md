# C12 系统快速启动

## 一键启动完整系统

```bash
source /home/qianhai/c12_ws/install/setup.bash
ros2 launch c12_stream_node c12_full_system.launch.py
```

**功能包含：**
- ✅ RGB + 红外双路视频流
- ✅ WASD 键盘云台控制（默认 3.0°/s）
- ✅ RGB-红外图像融合显示

## 键盘控制

| 按键 | 功能 | 按键 | 功能 |
|------|------|------|------|
| **W** | 向上 | **S** | 向下 |
| **A** | 向左 | **D** | 向右 |
| **空格** | 回中 | **1/2/3** | 一键上/中/下 |
| **Q/Esc** | 退出 | | |

## ROS2 话题

```bash
/c12/rgb/image_raw      # RGB 原始图像
/c12/ir/image_raw       # 红外原始图像
/c12/fusion/image       # 融合图像
```

## 可视化

```bash
# Rviz2
rviz2

# rqt
rqt_image_view /c12/fusion/image
```

## 常用参数

```bash
# 慢速控制
ros2 launch c12_stream_node c12_full_system.launch.py control_speed:=2.0

# 快速控制
ros2 launch c12_stream_node c12_full_system.launch.py control_speed:=10.0

# 调整融合权重
ros2 launch c12_stream_node c12_full_system.launch.py rgb_weight:=0.7 ir_weight:=0.3

# 切换伪彩
ros2 launch c12_stream_node c12_full_system.launch.py ir_colormap:=HOT
```

## 配置文件位置

```bash
# 标定文件
install/c12_stream_node/share/c12_stream_node/config/
├── homography_ir_to_rgb.json      # RGB-红外配准
└── ir_camera_calibration.json     # 红外相机畸变
```

## 详细文档

- **[FULL_SYSTEM_GUIDE.md](FULL_SYSTEM_GUIDE.md)** - 完整系统使用指南
- **[README_GIMBAL.md](README_GIMBAL.md)** - 云台控制说明
- **[CALIBRATION_GUIDE.md](CALIBRATION_GUIDE.md)** - 标定指南
- **[README.md](README.md)** - 项目总览
