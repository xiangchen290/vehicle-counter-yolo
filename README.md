# 基于 YOLOv8 的车辆自动计数系统

在开源项目 [Ultralytics YOLOv8](https://github.com/ultralytics/ultralytics) 的目标检测能力之上做功能扩展，实现的一个小型计算机视觉应用：**对视频/图片中的车辆进行检测、跨帧跟踪与越线自动计数，并按车型分类统计**。

## 1. 功能说明

- **车辆检测**：使用 COCO 预训练的 YOLOv8n 模型，识别汽车（car）、摩托车（motorcycle）、公交车（bus）、卡车（truck）四类车辆。
- **跨帧跟踪**：采用 ByteTrack 多目标跟踪器，为同一车辆在连续帧间保持稳定 ID，避免重复计数。
- **越线计数**：画面中绘制一条计数触发线，当车辆目标中心从线的一侧穿越到另一侧时计数一次，并记录行驶方向（上行 / 下行）。
- **分类统计**：按车型汇总数量，在画面顶部实时显示总数与分车型、分方向统计；运行结束后输出 JSON 结果文件。
- **结果导出**：图片输入输出标注图 `output/counted.jpg`；视频/摄像头输入输出标注视频 `output/counted.mp4` 与统计结果 `output/result.json`。

## 2. 环境信息

| 项目 | 配置 |
| --- | --- |
| 操作系统 | Windows |
| Python | 3.10.11（独立虚拟环境 `.venv`） |
| 推理后端 | CPU（AMD Radeon 780M 核显，无 CUDA） |
| 模型 | YOLOv8n（`models/yolov8n.pt`，COCO 预训练） |
| 主要依赖 | ultralytics 8.4.250、torch 2.14.1+cpu、opencv-python 5.1.0、numpy、PyYAML、scipy、lap |

## 3. 目录结构

```
vehicle-counter-yolo/
├── vehicle_counter.py      # 主程序：检测 + 跟踪 + 越线计数 + 统计输出
├── capture_camera.py       # 摄像头采集脚本：录制演示用车流视频
├── config.yaml             # 配置文件：模型、输入源、计数线、置信度、车型类别等
├── requirements.txt        # 依赖清单
├── models/
│   └── yolov8n.pt          # YOLOv8n 权重（本地离线加载）
├── data/
│   ├── bus.png             # 示例图片
│   └── traffic.mp4        # 真实道路车流演示视频
├── output/                 # 运行产物：标注图/标注视频/result.json
├── make_synthetic_video.py # 备用：合成测试视频脚本（链路自检用）
└── docs/
    └── 实验报告.md
```

## 4. 快速开始

### 4.1 创建虚拟环境并安装依赖

```powershell
# 使用 Python 3.10 创建虚拟环境
python -m venv .venv
# 激活（PowerShell）
.venv\Scripts\Activate.ps1
# 安装依赖
pip install -r requirements.txt
```

### 4.2 准备模型权重

权重文件已置于 `models/yolov8n.pt`。若需重新下载，可在 GitHub  Release 获取：
`https://github.com/ultralytics/assets/releases`（国内网络可经 GitHub 代理镜像下载）。

### 4.3 运行图片计数

```powershell
python vehicle_counter.py --config config.yaml
```
配置文件中 `source: data/bus.png` 为图片输入，结果输出到 `output/counted.jpg`。

### 4.4 运行视频 / 摄像头计数

把待统计的车流视频放到 `data/` 目录（例如 `data/traffic.mp4`），再把 `config.yaml` 中的 `source` 改为：

- 视频文件：`data/traffic.mp4`
- 摄像头编号：`0`

> 说明：`data/traffic.mp4` 为本项目使用的真实道路车流视频；如需更换素材，把新的车流 mp4 放入 `data/`，并将 `source` 指向对应文件即可。

```powershell
python vehicle_counter.py --config config.yaml
```

如需先采集一段车流素材：

```powershell
python capture_camera.py 0
```

按 `q` 结束录制，视频保存到 `data/traffic.mp4`。

## 5. 关键配置项（config.yaml）

| 字段 | 含义 |
| --- | --- |
| `model` | 权重路径 |
| `source` | 图片/视频路径或摄像头编号 |
| `confidence` / `iou` | 置信度阈值与 NMS IOU 阈值 |
| `count_line` | 计数触发线 `[x1, y1, x2, y2]` |
| `vehicle_classes` | 计入统计的 COCO 类别 ID（2 汽车 / 3 摩托 / 5 公交 / 7 卡车） |
| `track_buffer` | 目标丢失后保留 ID 的最大帧数 |
| `resize` | 画面缩放比例（CPU 推理可缩小提速） |

## 6. 计数原理

1. 每一帧由 YOLO 输出车辆检测框、类别与置信度；
2. ByteTrack 依据框的位置与外观特征做跨帧关联，分配并维护跟踪 ID；
3. 计数工具类记录每个 ID 上一帧位于计数线的哪一侧（由直线方程符号判断）；
4. 当同一 ID 中心所在侧发生翻转，判定为穿越计数线，对应车型计数 +1，并记录方向；
5. 目标丢失超过 `track_buffer` 帧后清除其记录，避免陈旧 ID 残留。

## 7. 开源基础与扩展对照

| 开源项目原有能力 | 本项目扩展 |
| --- | --- |
| YOLO 单帧目标检测框与类别 | 接入多目标跟踪，跨帧保持车辆 ID |
| 官方示例仅输出检测标注 | 新增越线计数、方向判别、分车型统计与 JSON 结果导出 |
| 无业务场景封装 | 封装为可配置的车辆计数小应用，支持图片/视频/摄像头输入 |

## 8. 参考

- Ultralytics YOLOv8 文档：https://docs.ultralytics.com/
- 开源仓库：https://github.com/ultralytics/ultralytics
- ByteTrack 跟踪：https://github.com/ifzhang/ByteTrack
