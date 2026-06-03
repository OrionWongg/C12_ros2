# C12 ROS2 Camera Package

ROS 2 package for C12 dual camera (RGB + IR) streaming, calibration, and image fusion.

## Package Structure

```
linux_ros2_c12_stream/
├── c12_stream_node/
│   ├── c12_dual_stream_node.py          # Dual camera streaming node
│   ├── c12_fusion_node.py               # IR/RGB fusion node
│   ├── c12_ir_calibration_node.py       # IR camera calibration
│   └── c12_stereo_calibration_node.py   # Stereo calibration (homography)
├── calibration/                          # Calibration data
│   ├── ir_camera_calibration.json       # IR camera intrinsics (example)
│   └── homography_ir_to_rgb.json        # IR→RGB transformation (example)
├── launch/                               # Launch files
└── README.md
```

## Quick Start

### 1. Start Camera Streams

```bash
ros2 run c12_stream_node c12_dual_stream_node
```

**Published Topics:**
- `/c12/rgb/image_raw` - RGB camera stream
- `/c12/ir/image_raw` - IR camera stream

**Parameters:**
- `rgb_uri` - RGB RTSP URL (default: `rtsp://192.168.144.108:554/stream=1`)
- `ir_uri` - IR RTSP URL (default: `rtsp://192.168.144.108:555/stream=2`)
- `fps` - Publishing rate (default: 30.0)
- `show_window` - Display preview windows (default: true)
- `rtsp_transport` - RTSP transport protocol: tcp/udp (default: tcp)

### 2. View Fused Image

```bash
ros2 run c12_stream_node c12_fusion_node --ros-args \
  -p homography_json:=calibration/homography_ir_to_rgb.json \
  -p ir_colormap:=JET \
  -p rgb_weight:=0.6 \
  -p ir_weight:=0.4
```

**Published Topics:**
- `/c12/fused/image_raw` - Fused RGB+IR image
- `/c12/ir/aligned/image_raw` - IR image aligned to RGB frame
- `/c12/rgbt/image_raw` - RGBT image (4 channels: B, G, R, Thermal)

**View the result:**
```bash
ros2 run image_view image_view --ros-args --remap image:=/c12/fused/image_raw
```

## Calibration Workflow

### Step 1: IR Camera Calibration

Calibrate IR camera intrinsics using a chessboard pattern.

**Requirements:**
- Chessboard: 12×9 squares, 25mm square size
- Inner corners: 11×8
- Minimum 15 images from different angles

**Run calibration:**
```bash
ros2 run c12_stream_node c12_ir_calibration_node
```

**Controls:**
- Press **'c'** - Capture current frame (when chessboard detected)
- Press **'s'** - Start calibration (after collecting ≥15 images)
- Press **'q'** - Quit

**Output:** `ir_camera_calibration.json`

### Step 2: Stereo Calibration (Homography)

Compute the IR→RGB transformation matrix using synchronized chessboard detections.

**Requirements:**
- Same chessboard as Step 1
- IR calibration file from Step 1
- Minimum 10 synchronized frame pairs

**Run calibration:**
```bash
ros2 run c12_stream_node c12_stereo_calibration_node --ros-args \
  -p ir_calibration_file:=calibration/ir_camera_calibration.json
```

**Controls:**
- Adjust trackbars until both RGB and IR detect the chessboard
- Press **'c'** - Capture frame pair (when both detected)
- Press **'s'** - Compute homography (after collecting ≥10 pairs)
- Press **'q'** - Quit

**Output:** `homography_ir_to_rgb.json`

**Tips:**
- Move the chessboard to different positions and angles
- Cover the entire field of view
- Ensure good lighting for RGB detection
- Use the trackbar controls to enhance RGB detection if needed

## Nodes Reference

### c12_dual_stream_node

Streams RGB and IR cameras via RTSP.

**Topics:**
- Published: `/c12/rgb/image_raw`, `/c12/ir/image_raw`

**Parameters:**
- `rgb_uri`, `ir_uri` - RTSP URLs
- `rgb_topic`, `ir_topic` - Output topic names
- `fps` - Publishing rate (default: 30.0)
- `show_window` - Display preview (default: true)
- `ir_grayscale` - Convert IR to grayscale (default: false)
- `rtsp_transport` - Transport protocol: tcp/udp (default: tcp)

### c12_fusion_node

Fuses IR and RGB images using calibrated homography.

**Topics:**
- Subscribed: `/c12/rgb/image_raw`, `/c12/ir/image_raw`
- Published: `/c12/fused/image_raw`, `/c12/ir/aligned/image_raw`, `/c12/rgbt/image_raw`

**Parameters:**
- `homography_json` - Path to homography file
- `rgb_weight` - RGB blending weight (default: 0.6)
- `ir_weight` - IR blending weight (default: 0.4)
- `ir_colormap` - IR colormap: JET, HOT, INFERNO, MAGMA, PLASMA, TURBO, BONE, NONE (default: JET)
- `slop_ms` - Time sync tolerance in ms (default: 50.0)

### c12_ir_calibration_node

Calibrates IR camera intrinsics using chessboard pattern.

**Topics:**
- Subscribed: `/c12/ir/image_raw`

**Parameters:**
- `chessboard_rows` - Inner corner rows (default: 8)
- `chessboard_cols` - Inner corner columns (default: 11)
- `square_size` - Square size in mm (default: 25.0)
- `min_captures` - Minimum calibration images (default: 15)
- `output_file` - Output JSON path (default: ir_camera_calibration.json)

### c12_stereo_calibration_node

Computes IR→RGB homography transformation.

**Topics:**
- Subscribed: `/c12/rgb/image_raw`, `/c12/ir/image_raw`

**Parameters:**
- `chessboard_rows` - Inner corner rows (default: 8)
- `chessboard_cols` - Inner corner columns (default: 11)
- `min_captures` - Minimum frame pairs (default: 10)
- `ir_calibration_file` - IR calibration JSON (default: ir_camera_calibration.json)
- `output_file` - Output JSON path (default: homography_ir_to_rgb.json)
- `refine_on_processed` - Refine corners on enhanced image (default: true)

## RGBT Image Format

The `/c12/rgbt/image_raw` topic publishes 4-channel images with encoding `bgra8`:

- **B** (Blue) - Blue channel, 1 byte (0-255)
- **G** (Green) - Green channel, 1 byte (0-255)
- **R** (Red) - Red channel, 1 byte (0-255)
- **A** (Alpha/Thermal) - Aligned IR thermal value, 1 byte (0-255)

**Image dimensions:** 1280×720, 4 bytes per pixel

**Python example:**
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
    
    # Extract pixel at (x=640, y=360)
    pixel = rgbt[360, 640]  # [B, G, R, T]
```

## Calibration File Formats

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

## Build Instructions

```bash
cd ~/c12_ws
colcon build --packages-select c12_stream_node
source install/setup.bash
```

## Dependencies

- ROS 2 (Humble/Foxy)
- OpenCV (with FFMPEG support)
- cv_bridge
- sensor_msgs
- message_filters

## License

MIT

## Repository

https://github.com/OrionWongg/c12_ros2
