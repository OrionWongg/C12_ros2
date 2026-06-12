# C12 完整系统使用指南

一键启动 C12 双路视频流、云台控制和图像融合系统。

## 功能特性

该 launch 文件同时启动以下三个节点：

1. **双路视频流节点** - RGB + 红外实时视频流
2. **云台键盘控制节点** - WASD 键盘控制云台运动
3. **图像融合节点** - RGB 与红外图像配准融合

## 快速启动

### 使用默认参数

```bash
source /home/qianhai/c12_ws/install/setup.bash
ros2 launch c12_stream_node c12_full_system.launch.py
```

### 自定义参数

```bash
ros2 launch c12_stream_node c12_full_system.launch.py \
  control_speed:=3.0 \
  rgb_weight:=0.7 \
  ir_weight:=0.3 \
  ir_colormap:=HOT
```

## 参数说明

### 视频流参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `rgb_uri` | rtsp://192.168.144.108:554/stream=1 | RGB 视频流地址 |
| `ir_uri` | rtsp://192.168.144.108:555/stream=2 | 红外视频流地址 |
| `rtsp_transport` | tcp | RTSP 传输协议 (tcp/udp) |

### 云台控制参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `gimbal_ip` | 192.168.144.108 | C12 云台 IP 地址 |
| `gimbal_port` | 5000 | C12 云台 UDP 端口 |
| `control_speed` | 3.0 | 云台控制速度 (°/s) |

### 图像融合参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `homography_json` | config/homography_ir_to_rgb.json | 单应性矩阵标定文件 |
| `ir_colormap` | JET | 红外伪彩映射 |
| `rgb_weight` | 0.6 | RGB 图像融合权重 |
| `ir_weight` | 0.4 | 红外图像融合权重 |

## 云台键盘控制

启动系统后，在运行节点的终端中使用键盘控制：

| 按键 | 功能 |
|------|------|
| **W** | 向上移动 |
| **S** | 向下移动 |
| **A** | 向左移动 |
| **D** | 向右移动 |
| **空格** | 回中 |
| **1** | 一键向上 |
| **2** | 一键回中 |
| **3** | 一键向下 |
| **Q/Esc** | 退出控制 |

## 话题列表

启动后可使用的 ROS2 话题：

```bash
# 原始图像
/c12/rgb/image_raw          # RGB 原始图像
/c12/ir/image_raw           # 红外原始图像

# 融合图像
/c12/fusion/image           # RGB-红外融合图像
/c12/ir/colorized           # 伪彩色红外图像
```

## 可视化

### 使用 Rviz2

```bash
# 新终端
rviz2
```

在 Rviz2 中添加 Image 显示：
- **RGB 原始图像**: `/c12/rgb/image_raw`
- **红外原始图像**: `/c12/ir/image_raw`
- **融合图像**: `/c12/fusion/image`

### 使用 rqt_image_view

```bash
# 查看融合图像
rqt_image_view /c12/fusion/image

# 查看 RGB 图像
rqt_image_view /c12/rgb/image_raw

# 查看红外图像
rqt_image_view /c12/ir/image_raw
```

## 配置文件

标定配置文件位于：
- **单应性矩阵**: `install/c12_stream_node/share/c12_stream_node/config/homography_ir_to_rgb.json`
- **红外相机标定**: `install/c12_stream_node/share/c12_stream_node/config/ir_camera_calibration.json`

如需重新标定，请参考：
- `CALIBRATION_GUIDE.md` - RGB-红外配准标定
- `IR_CALIBRATION_README.md` - 红外相机畸变标定

## 使用示例

### 示例 1: 慢速控制 + 高对比度伪彩

```bash
ros2 launch c12_stream_node c12_full_system.launch.py \
  control_speed:=2.0 \
  ir_colormap:=HOT
```

### 示例 2: 快速控制 + 自定义融合权重

```bash
ros2 launch c12_stream_node c12_full_system.launch.py \
  control_speed:=10.0 \
  rgb_weight:=0.5 \
  ir_weight:=0.5
```

### 示例 3: UDP 传输

```bash
ros2 launch c12_stream_node c12_full_system.launch.py \
  rtsp_transport:=udp
```

## 故障排查

### 无法连接 C12

检查网络连接：
```bash
ping 192.168.144.108
```

### 云台无响应

1. 确保云台控制终端处于激活状态
2. 检查控制速度参数（推荐 3.0 或 10.0）
3. 测试 UDP 连接：
```bash
nc -zvu 192.168.144.108 5000
```

### 图像融合错误

确保标定文件存在：
```bash
ls install/c12_stream_node/share/c12_stream_node/config/
```

重新标定请参考 `CALIBRATION_GUIDE.md`。

### 视频流卡顿

尝试切换传输协议：
```bash
ros2 launch c12_stream_node c12_full_system.launch.py rtsp_transport:=udp
```

## 分别启动各个节点

如果不需要完整系统，可以单独启动各个节点：

### 仅视频流

```bash
ros2 launch c12_stream_node c12_dual_stream.launch.py
```

### 仅云台控制

```bash
ros2 run c12_stream_node c12_gimbal_control
```

### 仅图像融合

```bash
ros2 run c12_stream_node c12_fusion_node --ros-args \
  -p homography_json:=install/c12_stream_node/share/c12_stream_node/config/homography_ir_to_rgb.json
```

## 性能优化

### 降低 CPU 占用

减少融合图像分辨率或帧率，修改融合节点中的降采样参数。

### 降低网络带宽

使用 UDP 传输并降低视频质量：
```bash
ros2 launch c12_stream_node c12_full_system.launch.py rtsp_transport:=udp
```

## 注意事项

1. **终端焦点**: 云台键盘控制需要终端窗口处于激活状态
2. **权限**: 首次运行可能需要配置防火墙允许 UDP 5000 端口
3. **标定**: 更换镜头或调整云台角度后需要重新标定
4. **并发**: 确保没有其他程序占用相同的端口

## 相关文档

- [README.md](README.md) - 项目总览
- [README_GIMBAL.md](README_GIMBAL.md) - 云台控制详细说明
- [CALIBRATION_GUIDE.md](CALIBRATION_GUIDE.md) - 标定指南
- [IR_CALIBRATION_README.md](IR_CALIBRATION_README.md) - 红外相机标定
