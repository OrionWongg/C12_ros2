# C12 云台键盘控制节点

通过键盘 WASD 控制 C12 云台运动的 ROS2 节点。

## 功能特性

- 实时键盘控制云台俯仰（上下）和偏航（左右）
- 可调节控制速度
- 一键回中、向上、向下功能
- UDP 通信（端口 5000）

## 编译

```bash
cd /home/qianhai/c12_ws
colcon build --packages-select c12_stream_node
source install/setup.bash
```

## 启动节点

### 方法 1: 直接运行（推荐）

```bash
ros2 run c12_stream_node c12_gimbal_control
```

### 方法 2: 使用 launch 文件（需要 xterm）

```bash
# 安装 xterm（如果没有）
sudo apt install xterm

# 启动（会打开新的 xterm 窗口）
ros2 launch c12_stream_node c12_gimbal_control.launch.py
```

### 方法 3: 自定义参数

```bash
# 直接运行并设置参数
ros2 run c12_stream_node c12_gimbal_control --ros-args \
  -p gimbal_ip:=192.168.144.108 \
  -p gimbal_port:=5000 \
  -p control_speed:=3.0
```

## 键盘控制

启动节点后，在终端中按以下按键控制云台：

| 按键 | 功能 | 说明 |
|------|------|------|
| **W** | 向上移动 | 俯仰角增加（pitch +） |
| **S** | 向下移动 | 俯仰角减少（pitch -） |
| **A** | 向左移动 | 偏航角减少（yaw -） |
| **D** | 向右移动 | 偏航角增加（yaw +） |
| **Space** | 回中 | 云台回到中间位置 |
| **1** | 一键向上 | 快速移动到最上位置 |
| **2** | 一键回中 | 快速回到中间位置 |
| **3** | 一键向下 | 快速移动到最下位置 |
| **Q/Esc** | 退出 | 停止控制并退出程序 |

## 参数说明

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `gimbal_ip` | string | 192.168.144.108 | C12 云台 IP 地址 |
| `gimbal_port` | int | 5000 | C12 云台 UDP 端口 |
| `control_speed` | float | 5.0 | 云台控制速度（°/s），范围 0.1 ~ 9.9 |

## 技术细节

- **通信协议**: UDP
- **控制方式**: 速度控制（°/s）
- **俯仰范围**: -90° ~ +90°
- **偏航范围**: -150° ~ +150°
- **速度范围**: -9.9°/s ~ +9.9°/s

## 使用示例

### 同时启动取流和云台控制

```bash
# 终端 1: 启动图像流
ros2 launch c12_stream_node c12_dual_stream.launch.py

# 终端 2: 启动云台控制
ros2 launch c12_stream_node c12_gimbal_control.launch.py control_speed:=3.0
```

### 自定义控制速度

```bash
# 慢速控制（适合精细调整）
ros2 launch c12_stream_node c12_gimbal_control.launch.py control_speed:=2.0

# 快速控制（适合大范围移动）
ros2 launch c12_stream_node c12_gimbal_control.launch.py control_speed:=8.0
```

## 注意事项

1. 确保 C12 云台已连接并可通过 `192.168.144.108:5000` 访问
2. 控制节点需要独占终端输入，因此必须在前台运行
3. 按键响应为非阻塞式，支持实时控制
4. 退出时会自动停止云台运动并关闭连接

## 故障排查

### 无法连接云台

检查网络连接：
```bash
ping 192.168.144.108
```

### 按键无响应

确保终端窗口处于激活状态，光标在运行节点的终端中。

### 控制速度过快/过慢

调整 `control_speed` 参数（范围 0.1 ~ 9.9）。
