# 红外相机标定指南

## 标定板参数
- 有效面积：300mm × 225mm
- 棋盘格：12 × 9 格子
- 内部角点：11 × 8
- 格子尺寸：25mm × 25mm
- 精度：0.05mm

## 使用步骤

### 1. 启动相机节点
首先在一个终端启动双流节点：
```bash
source /home/qianhai/c12_ws/install/setup.bash
ros2 run c12_stream_node c12_dual_stream_node
```

### 2. 启动标定节点
在另一个终端启动标定节点：
```bash
source /home/qianhai/c12_ws/install/setup.bash
ros2 run c12_stream_node c12_ir_calibration_node
```

### 3. 采集标定图像
- 将标定板放在红外相机视野内
- 当窗口显示 "Chessboard detected!" 时，按 **'c'** 键捕获当前图像
- 建议至少采集 **15-20** 张不同角度和位置的图像：
  - 标定板在视野的不同位置（左、中、右、上、下）
  - 不同的倾斜角度
  - 不同的距离
  - 尽量覆盖整个视野范围

### 4. 执行标定
- 当采集足够的图像后，按 **'s'** 键开始标定
- 标定完成后会显示：
  - 相机内参矩阵
  - 畸变系数
  - 平均重投影误差
  - 去畸变效果预览
- 标定结果会自动保存到 `ir_camera_calibration.json`

### 5. 退出
按 **'q'** 键退出标定程序

## 按键说明
- **c** - 捕获当前图像
- **s** - 开始标定（需要至少15张图像）
- **q** - 退出程序

## 参数配置
可以通过ROS2参数自定义配置：
```bash
ros2 run c12_stream_node c12_ir_calibration_node --ros-args \
  -p ir_topic:=/c12/ir/image_raw \
  -p chessboard_rows:=8 \
  -p chessboard_cols:=11 \
  -p square_size:=25.0 \
  -p min_captures:=15 \
  -p output_file:=ir_camera_calibration.json
```

## 输出文件格式
标定结果保存为JSON格式：
```json
{
  "image_width": 640,
  "image_height": 480,
  "camera_matrix": [[fx, 0, cx], [0, fy, cy], [0, 0, 1]],
  "distortion_coefficients": [[k1, k2, p1, p2, k3]],
  "mean_reprojection_error": 0.5,
  "num_images": 20,
  "chessboard_size": [11, 8],
  "square_size_mm": 25.0
}
```

## 标定质量评估
- **重投影误差** < 0.5 像素：优秀
- **重投影误差** 0.5-1.0 像素：良好
- **重投影误差** > 1.0 像素：需要重新标定

如果误差较大，建议：
1. 增加标定图像数量
2. 确保标定板平整
3. 改善红外图像质量
4. 采集更多不同角度的图像
