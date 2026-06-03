# C12 RGB-IR相机标定和融合完整指南

## 概述

本指南包含三个主要步骤：
1. **红外相机单目标定** - 获取IR相机内参和畸变系数
2. **RGB-IR双目标定** - 计算两个相机之间的单应性矩阵
3. **去畸变融合** - 使用标定参数进行高质量的图像融合

---

## 第一步：红外相机单目标定

### 目的
获取红外相机的内参矩阵和畸变系数，用于矫正镜头畸变。

### 操作步骤

**1. 启动相机流**
```bash
source ~/c12_ws/install/setup.bash
ros2 run c12_stream_node c12_dual_stream_node
```

**2. 在新终端启动IR标定节点**
```bash
source ~/c12_ws/install/setup.bash
ros2 run c12_stream_node c12_ir_calibration_node
```

**3. 采集标定图像**
- 将棋盘格标定板（12×9格子，11×8内部角点）放在IR相机前
- 当窗口显示 "Chessboard detected!" 时，按 **'c'** 键捕获
- 采集15-20张不同角度和位置的图像：
  - 左、中、右位置
  - 上、中、下位置
  - 不同倾斜角度
  - 不同距离（近、中、远）

**4. 执行标定**
- 按 **'s'** 键开始标定
- 等待计算完成，查看重投影误差（应 < 1.0像素）
- 标定结果保存到 `ir_camera_calibration.json`

**5. 退出**
- 按 **'q'** 键退出

### 输出文件
- `ir_camera_calibration.json` - IR相机标定参数

---

## 第二步：RGB-IR双目标定

### 目的
计算RGB和IR相机之间的单应性矩阵（Homography），实现两个相机视野的精确对齐。

### 前提条件
- 已完成第一步IR单目标定
- `ir_camera_calibration.json` 文件存在

### 操作步骤

**1. 启动相机流**
```bash
source ~/c12_ws/install/setup.bash
ros2 run c12_stream_node c12_dual_stream_node
```

**2. 在新终端启动双目标定节点**
```bash
source ~/c12_ws/install/setup.bash
ros2 run c12_stream_node c12_stereo_calibration_node
```

**3. 采集图像对**
- 将标定板同时放在RGB和IR相机的共同视野内
- 当两个窗口都显示 "Both detected!" 时，按 **'c'** 键捕获
- 采集至少10-15对图像，要求：
  - 标定板在视野的不同位置
  - 不同倾斜角度
  - 标定板要在两个相机都能清晰看到的区域

**4. 计算单应性矩阵**
- 按 **'s'** 键开始计算
- 查看重投影误差和内点率（inlier ratio应 > 90%）
- 会显示配准效果预览
- 结果保存到 `homography_ir_to_rgb.json`

**5. 退出**
- 按 **'q'** 键退出

### 输出文件
- `homography_ir_to_rgb.json` - RGB-IR单应性矩阵

---

## 第三步：使用标定参数进行融合

### 方案A：带去畸变的高质量融合（推荐）

使用 `c12_fusion_undistort_node`，自动对IR图像去畸变后再融合。

```bash
source ~/c12_ws/install/setup.bash
ros2 run c12_stream_node c12_fusion_undistort_node --ros-args \
  -p ir_calibration_file:=ir_camera_calibration.json \
  -p homography_json:=homography_ir_to_rgb.json \
  -p enable_undistort:=true \
  -p ir_colormap:=JET \
  -p rgb_weight:=0.6 \
  -p ir_weight:=0.4
```

**发布的话题：**
- `/c12/fused/image_raw` - RGB和IR融合后的图像
- `/c12/ir/aligned/image_raw` - 对齐到RGB空间的IR图像
- `/c12/ir/undistorted/image_raw` - 去畸变后的IR图像

### 方案B：基础融合（不去畸变）

使用原始的 `c12_fusion_node`：

```bash
source ~/c12_ws/install/setup.bash
ros2 run c12_stream_node c12_fusion_node --ros-args \
  -p homography_json:=homography_ir_to_rgb.json \
  -p ir_colormap:=JET \
  -p rgb_weight:=0.6 \
  -p ir_weight:=0.4
```

---

## 完整工作流示例

### 终端1：启动相机
```bash
cd ~/c12_ws
source install/setup.bash
ros2 run c12_stream_node c12_dual_stream_node
```

### 终端2：执行标定流程
```bash
cd ~/c12_ws
source install/setup.bash

# 步骤1：IR单目标定
ros2 run c12_stream_node c12_ir_calibration_node
# ... 采集15-20张图像，按's'标定，按'q'退出

# 步骤2：RGB-IR双目标定
ros2 run c12_stream_node c12_stereo_calibration_node
# ... 采集10-15对图像，按's'标定，按'q'退出

# 步骤3：运行融合节点
ros2 run c12_stream_node c12_fusion_undistort_node --ros-args \
  -p ir_calibration_file:=ir_camera_calibration.json \
  -p homography_json:=homography_ir_to_rgb.json
```

### 终端3：查看融合结果
```bash
source ~/c12_ws/install/setup.bash

# 查看融合图像
ros2 run rqt_image_view rqt_image_view /c12/fused/image_raw

# 或查看去畸变的IR图像
ros2 run rqt_image_view rqt_image_view /c12/ir/undistorted/image_raw
```

---

## 参数说明

### 通用参数
- `ir_colormap` - IR伪彩色映射: JET, HOT, INFERNO, MAGMA, PLASMA, TURBO, BONE, NONE
- `rgb_weight` - RGB图像权重 (0.0-1.0)
- `ir_weight` - IR图像权重 (0.0-1.0)

### 融合节点专用参数
- `enable_undistort` - 是否启用去畸变 (true/false)
- `ir_calibration_file` - IR相机标定文件路径
- `rgb_calibration_file` - RGB相机标定文件路径（可选）
- `homography_json` - 单应性矩阵文件路径

---

## 质量评估标准

### IR单目标定
- ✅ **优秀**: 重投影误差 < 0.5 像素
- ⚠️ **良好**: 重投影误差 0.5-1.0 像素
- ❌ **需重做**: 重投影误差 > 1.0 像素

### RGB-IR双目标定
- ✅ **优秀**: 重投影误差 < 2.0 像素，内点率 > 95%
- ⚠️ **良好**: 重投影误差 2.0-5.0 像素，内点率 > 90%
- ❌ **需重做**: 重投影误差 > 5.0 像素或内点率 < 90%

---

## 故障排除

### 问题1：检测不到棋盘格
- 确保标定板平整且光照充足
- 调整标定板与相机的距离
- 对于IR相机，确保标定板表面温度有差异

### 问题2：标定误差大
- 增加标定图像数量
- 确保采集的图像覆盖整个视野
- 标定板要在各个角度都有采集
- 检查标定板是否变形

### 问题3：融合效果不好
- 检查单应性矩阵是否准确
- 确保两个相机的时间同步
- 调整rgb_weight和ir_weight比例
- 尝试不同的ir_colormap

### 问题4：NumPy版本错误
```bash
pip install "numpy<2"
```

---

## 标定文件格式

### ir_camera_calibration.json
```json
{
  "camera_matrix": [[fx, 0, cx], [0, fy, cy], [0, 0, 1]],
  "distortion_coefficients": [[k1, k2, p1, p2, k3]],
  "image_width": 640,
  "image_height": 480,
  "mean_reprojection_error": 0.45
}
```

### homography_ir_to_rgb.json
```json
{
  "homography_ir_to_rgb": [
    [h11, h12, h13],
    [h21, h22, h23],
    [h31, h32, h33]
  ],
  "mean_reprojection_error": 1.8,
  "inlier_ratio": 0.96
}
```

---

## 进阶应用

标定参数还可用于：
1. **3D重建** - 结合双目标定进行深度估计
2. **目标检测** - 在去畸变图像上进行更准确的检测
3. **测量应用** - 利用相机内参进行尺寸测量
4. **SLAM/定位** - 提供准确的相机模型参数

---

## 节点列表

| 节点名称 | 功能 | 输入 | 输出 |
|---------|------|------|------|
| `c12_dual_stream_node` | 采集RGB和IR流 | RTSP流 | ROS2图像话题 |
| `c12_ir_calibration_node` | IR单目标定 | IR话题 | 标定JSON |
| `c12_stereo_calibration_node` | RGB-IR双目标定 | RGB+IR话题 | 单应性JSON |
| `c12_fusion_node` | 基础融合 | RGB+IR话题 | 融合图像 |
| `c12_fusion_undistort_node` | 去畸变融合 | RGB+IR话题+标定文件 | 融合+去畸变图像 |
