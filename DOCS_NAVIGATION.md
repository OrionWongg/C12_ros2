# C12 ROS2 文档导航

## 📖 文档结构

```
README.md (主文档 - 你在这里)
├── 快速入门
│   └── QUICKSTART.md ..................... 一页速查表
│
├── 详细使用指南
│   ├── FULL_SYSTEM_GUIDE.md .............. 完整系统使用指南（推荐）
│   └── README_GIMBAL.md .................. 云台控制专题
│
└── 标定指南
    ├── IR_CALIBRATION_README.md .......... 红外相机内参标定
    └── CALIBRATION_GUIDE.md .............. RGB-红外配准标定
```

## 🎯 根据你的需求选择文档

### 我想快速上手
→ **[QUICKSTART.md](QUICKSTART.md)** - 单页命令速查

### 我需要完整的使用说明
→ **[FULL_SYSTEM_GUIDE.md](FULL_SYSTEM_GUIDE.md)** - 包含所有功能的详细说明

### 我想了解云台控制
→ **[README_GIMBAL.md](README_GIMBAL.md)** - 云台控制详细文档

### 我需要标定相机
→ **[IR_CALIBRATION_README.md](IR_CALIBRATION_README.md)** - 红外相机标定  
→ **[CALIBRATION_GUIDE.md](CALIBRATION_GUIDE.md)** - RGB-红外配准

### 我想了解节点API
→ **[README.md](README.md)** - 主文档，包含所有节点参数说明

## 📄 各文档内容概览

| 文档 | 内容 | 适合 |
|------|------|------|
| **README.md** | 项目总览、节点详细说明、API 参考 | 开发者、完整参考 |
| **QUICKSTART.md** | 单页速查、快速启动命令 | 快速上手、日常使用 |
| **FULL_SYSTEM_GUIDE.md** | 完整系统使用、参数详解、故障排查 | 首次使用、深度使用 |
| **README_GIMBAL.md** | 云台控制详细说明、协议细节 | 云台控制相关 |
| **IR_CALIBRATION_README.md** | 红外相机内参标定流程 | 相机标定 |
| **CALIBRATION_GUIDE.md** | RGB-红外配准标定流程 | 图像融合标定 |

## 🚀 推荐阅读路径

### 新用户路径
1. **[QUICKSTART.md](QUICKSTART.md)** - 快速了解基本命令
2. **[FULL_SYSTEM_GUIDE.md](FULL_SYSTEM_GUIDE.md)** - 详细学习系统功能
3. 根据需要查阅专题文档

### 开发者路径
1. **[README.md](README.md)** - 理解项目架构和 API
2. 查看 `c12_stream_node/` 源码
3. 参考专题文档实现具体功能

### 标定路径
1. **[IR_CALIBRATION_README.md](IR_CALIBRATION_README.md)** - 红外相机标定
2. **[CALIBRATION_GUIDE.md](CALIBRATION_GUIDE.md)** - RGB-红外配准
3. 将生成的 JSON 文件放入 `config/` 目录
