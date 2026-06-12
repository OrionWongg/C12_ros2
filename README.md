# C12 ROS2 完整系统

C12 双目相机（RGB + 红外）ROS2 完整解决方案，包含视频流传输、云台控制、图像融合和标定功能。

## ✨ 功能特性

- 🎥 **双路视频流** - RGB + 红外实时 RTSP 流
- 🎮 **键盘云台控制** - WASD 键盘控制云台运动
- 🔥 **图像融合** - RGB-红外配准融合显示
- 📐 **完整标定工具** - 红外相机内参标定 + RGB-红外配准标定
- 🚀 **一键启动** - 单个 launch 文件启动完整系统

## 🚀 快速启动

### 一键启动完整系统（推荐）

```bash
source /home/qianhai/c12_ws/install/setup.bash
ros2 launch c12_stream_node c12_full_system.launch.py
```

**启动包含：**
- ✅ RGB + 红外双路视频流
- ✅ WASD 键盘云台控制（默认 3.0°/s）
- ✅ RGB-红外图像融合显示

详细使用请参考 **[完整系统使用指南 →](FULL_SYSTEM_GUIDE.md)**

### 云台键盘控制

启动后在终端中使用键盘控制：

| 按键 | 功能 | 按键 | 功能 |
|------|------|------|------|
| **W** | 向上 | **S** | 向下 |
| **A** | 向左 | **D** | 向右 |
| **空格** | 回中 | **1/2/3** | 一键上/中/下 |
| **Q/Esc** | 退出 | | |

详细说明请参考 **[云台控制文档 →](README_GIMBAL.md)**

## 📡 ROS2 话题

### 原始图像流

```bash
/c12/rgb/image_raw          # RGB 原始图像 (1280×720)
/c12/ir/image_raw           # 红外原始图像 (640×480)
```

### 融合图像

```bash
/c12/fusion/image           # RGB-红外融合图像
/c12/ir/colorized           # 伪彩色红外图像
/c12/rgbt/image_raw         # RGBT 4通道图像 (B,G,R,Thermal)
```

### 可视化

```bash
# 使用 Rviz2
rviz2

# 使用 rqt_image_view
rqt_image_view /c12/fusion/image
```

## 📦 包结构

```
linux_ros2_c12_stream/
├── c12_stream_node/                      # 节点源码
│   ├── c12_dual_stream_node.py          # 双路视频流节点
│   ├── c12_gimbal_control_node.py       # 云台控制节点 ⭐新增
│   ├── c12_fusion_node.py               # 图像融合节点
│   ├── c12_ir_calibration_node.py       # 红外相机标定节点
│   └── c12_stereo_calibration_node.py   # RGB-红外配准标定节点
├── launch/                               # Launch 文件
│   ├── c12_full_system.launch.py        # 完整系统启动 ⭐新增
│   ├── c12_dual_stream.launch.py        # 视频流启动
│   └── c12_gimbal_control.launch.py     # 云台控制启动
├── config/                               # 配置文件 ⭐新增
│   ├── homography_ir_to_rgb.json        # RGB-红外配准矩阵
│   └── ir_camera_calibration.json       # 红外相机内参
├── calibration/                          # 标定数据（原始）
├── QUICKSTART.md                         # 快速启动指南 ⭐新增
├── FULL_SYSTEM_GUIDE.md                  # 完整系统使用指南 ⭐新增
├── README_GIMBAL.md                      # 云台控制详细说明 ⭐新增
├── CALIBRATION_GUIDE.md                  # RGB-红外配准标定指南
├── IR_CALIBRATION_README.md              # 红外相机标定指南
└── README.md                             # 本文档
```

## 📚 详细文档

### 使用指南

- **[QUICKSTART.md](QUICKSTART.md)** - 快速启动参考（单页速查）
- **[FULL_SYSTEM_GUIDE.md](FULL_SYSTEM_GUIDE.md)** - 完整系统详细使用指南
- **[README_GIMBAL.md](README_GIMBAL.md)** - 云台控制详细说明

### 标定指南

- **[CALIBRATION_GUIDE.md](CALIBRATION_GUIDE.md)** - RGB-红外配准标定
- **[IR_CALIBRATION_README.md](IR_CALIBRATION_README.md)** - 红外相机内参标定

## 🔧 节点详细说明

### 1. 双路视频流节点 (c12_dual_stream_node)

发布 RGB 和红外视频流。

**话题：**
- 发布: `/c12/rgb/image_raw`, `/c12/ir/image_raw`

**参数：**
- `rgb_uri` - RGB RTSP URL (默认: `rtsp://192.168.144.108:554/stream=1`)
- `ir_uri` - 红外 RTSP URL (默认: `rtsp://192.168.144.108:555/stream=2`)
- `fps` - 发布频率 (默认: 30.0)
- `show_window` - 显示预览窗口 (默认: true)
- `rtsp_transport` - 传输协议: tcp/udp (默认: tcp)

**单独启动：**
```bash
ros2 launch c12_stream_node c12_dual_stream.launch.py
```

### 2. 云台控制节点 (c12_gimbal_control_node) ⭐

通过键盘 WASD 控制 C12 云台运动。

**参数：**
- `gimbal_ip` - 云台 IP 地址 (默认: 192.168.144.108)
- `gimbal_port` - 云台 UDP 端口 (默认: 5000)
- `control_speed` - 控制速度 °/s (默认: 3.0)

**单独启动：**
```bash
ros2 run c12_stream_node c12_gimbal_control
```

详细文档: **[README_GIMBAL.md](README_GIMBAL.md)**

### 3. 图像融合节点 (c12_fusion_node)

将红外图像配准到 RGB 坐标系并融合显示。

**话题：**
- 订阅: `/c12/rgb/image_raw`, `/c12/ir/image_raw`
- 发布: `/c12/fusion/image`, `/c12/ir/aligned/image_raw`, `/c12/rgbt/image_raw`

**参数：**
- `homography_json` - 单应性矩阵文件路径
- `rgb_weight` - RGB 融合权重 (默认: 0.6)
- `ir_weight` - 红外融合权重 (默认: 0.4)
- `ir_colormap` - 红外伪彩映射: JET/HOT/INFERNO/MAGMA/PLASMA/TURBO/BONE/NONE (默认: JET)
- `slop_ms` - 时间同步容差 ms (默认: 50.0)

**单独启动：**
```bash
ros2 run c12_stream_node c12_fusion_node --ros-args \
  -p homography_json:=install/c12_stream_node/share/c12_stream_node/config/homography_ir_to_rgb.json
```

### 4. 红外相机标定节点 (c12_ir_calibration_node)

使用棋盘格标定红外相机内参。

**话题：**
- 订阅: `/c12/ir/image_raw`

**参数：**
- `chessboard_rows` - 内角点行数 (默认: 8)
- `chessboard_cols` - 内角点列数 (默认: 11)
- `square_size` - 方格尺寸 mm (默认: 25.0)
- `min_captures` - 最少标定图像数 (默认: 15)
- `output_file` - 输出 JSON 路径 (默认: ir_camera_calibration.json)

**启动：**
```bash
ros2 run c12_stream_node c12_ir_calibration_node
```

详细文档: **[IR_CALIBRATION_README.md](IR_CALIBRATION_README.md)**

### 5. RGB-红外配准标定节点 (c12_stereo_calibration_node)

计算 RGB-红外单应性变换矩阵。

**话题：**
- 订阅: `/c12/rgb/image_raw`, `/c12/ir/image_raw`

**参数：**
- `chessboard_rows` - 内角点行数 (默认: 8)
- `chessboard_cols` - 内角点列数 (默认: 11)
- `min_captures` - 最少帧对数 (默认: 10)
- `ir_calibration_file` - 红外标定 JSON (默认: ir_camera_calibration.json)
- `output_file` - 输出 JSON 路径 (默认: homography_ir_to_rgb.json)

**启动：**
```bash
ros2 run c12_stream_node c12_stereo_calibration_node --ros-args \
  -p ir_calibration_file:=calibration/ir_camera_calibration.json
```

详细文档: **[CALIBRATION_GUIDE.md](CALIBRATION_GUIDE.md)**

## 🛠️ 编译安装

```bash
cd ~/c12_ws
colcon build --packages-select c12_stream_node
source install/setup.bash
```

## 📋 依赖项

- ROS 2 (Humble 或 Foxy)
- OpenCV (带 FFMPEG 支持)
- cv_bridge
- sensor_msgs
- message_filters
- Python 3.8+

## 🎯 常用命令速查

```bash
# 完整系统启动
ros2 launch c12_stream_node c12_full_system.launch.py

# 仅视频流
ros2 launch c12_stream_node c12_dual_stream.launch.py

# 仅云台控制
ros2 run c12_stream_node c12_gimbal_control

# 查看话题列表
ros2 topic list | grep c12

# 查看话题频率
ros2 topic hz /c12/rgb/image_raw

# 可视化融合图像
rqt_image_view /c12/fusion/image
```

## 🎨 RGBT 图像格式

`/c12/rgbt/image_raw` 发布 4 通道图像，编码为 `bgra8`：

- **B** (Blue) - 蓝色通道，1 字节 (0-255)
- **G** (Green) - 绿色通道，1 字节 (0-255)
- **R** (Red) - 红色通道，1 字节 (0-255)
- **A** (Alpha/Thermal) - 配准后的红外热值，1 字节 (0-255)

**图像尺寸:** 1280×720，每像素 4 字节

**Python 示例:**
```python
from cv_bridge import CvBridge
import numpy as np

bridge = CvBridge()

def callback(msg):
    rgbt = bridge.imgmsg_to_cv2(msg, "bgra8")  # Shape: (720, 1280, 4)
    
    blue = rgbt[:, :, 0]
    green = rgbt[:, :, 1]
    red = rgbt[:, :, 2]
    thermal = rgbt[:, :, 3]
    
    # 提取坐标 (x=640, y=360) 的像素
    pixel = rgbt[360, 640]  # [B, G, R, T]
```

## 📄 配置文件格式

### ir_camera_calibration.json

```json
{
  "camera_name": "c12_ir",
  "image_width": 640,
  "image_height": 480,
  "camera_matrix": [[fx, 0, cx], [0, fy, cy], [0, 0, 1]],
  "distortion_coefficients": [[k1, k2, p1, p2, k3]],
  "mean_reprojection_error": 0.45,
  "num_images": 20,
  "chessboard_size": [11, 8],
  "square_size_mm": 25.0
}
```

### homography_ir_to_rgb.json

```json
{
  "homography_ir_to_rgb": [[h11, h12, h13], [h21, h22, h23], [h31, h32, h33]],
  "mean_reprojection_error": 0.56,
  "num_point_pairs": 880,
  "inlier_ratio": 0.98,
  "chessboard_size": [11, 8]
}
```

## 🐛 故障排查

### 无法连接 C12

```bash
# 检查网络
ping 192.168.144.108

# 检查 UDP 端口
nc -zvu 192.168.144.108 5000
```

### 云台无响应

1. 确保控制速度设为 3.0 或 10.0（预定义命令）
2. 确保终端窗口处于激活状态
3. 查看 [DEBUG] 输出确认命令发送

### 视频流卡顿

尝试切换传输协议：
```bash
ros2 launch c12_stream_node c12_full_system.launch.py rtsp_transport:=udp
```

### 图像融合偏移

重新标定配准矩阵，参考 [CALIBRATION_GUIDE.md](CALIBRATION_GUIDE.md)

## 📜 许可证

MIT

## 🔗 相关链接

- **GitHub 仓库**: https://github.com/OrionWongg/c12_ros2
- **C12 SDK 文档**: /home/qianhai/SDK-C12/README.md

## 🙏 致谢

感谢 Skydroid 提供 C12 相机和 SDK 支持。
