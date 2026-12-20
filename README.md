# 基于 YOLOv8 的车辆自动计数系统

在 Ultralytics YOLOv8 目标检测能力之上做扩展，实现视频/图片中车辆的检测、跨帧跟踪、越线自动计数，并按车型与方向分类统计。

## 功能
- 车辆检测：YOLOv8n 识别汽车、摩托车、公交车、卡车
- 跨帧跟踪：ByteTrack 保持稳定 ID，避免重复计数
- 越线计数：车辆穿越计数线时计数并记录方向（上行/下行）
- 分类统计：按车型汇总，输出标注图/标注视频与 result.json

## 运行
python vehicle_counter.py --config config.yaml

## 目录
- vehicle_counter.py 主程序
- config.yaml 配置文件
- requirements.txt 依赖清单
- docs/实验报告.md 实验报告
- output/ 运行产物
