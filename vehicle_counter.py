# -*- coding: utf-8 -*-
"""
基于 Ultralytics YOLOv8 的车辆自动计数系统
============================================

本项目在开源仓库 ultralytics/ultralytics 的目标检测能力之上做功能扩展：
  1. 使用 YOLO 检测视频/图片中的车辆（汽车、摩托车、公交车、卡车）；
  2. 借助 YOLO 自带的多目标跟踪（tracker）保持同一车辆的 ID 跨帧一致；
  3. 绘制一条计数触发线，当车辆中心由线的一侧穿越到另一侧时计数一次，
     并记录方向（上行 / 下行）；
  4. 按车型分类统计数量，输出标注后的视频/图片与一份 JSON 统计结果。

开源基础项目：https://github.com/ultralytics/ultralytics
"""

import argparse
import json
import os
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np
import yaml
from ultralytics import YOLO


# --------------------------------------------------------------------------- #
# 计数工具类
# --------------------------------------------------------------------------- #
class VehicleCounter:
    """跨帧跟踪车辆并在穿越计数线时累加计数。"""

    def __init__(self, count_line, class_names, track_buffer=30):
        """
        Args:
            count_line: [x1, y1, x2, y2]，计数触发直线两点坐标。
            class_names: {class_id: 显示名称}。
            track_buffer: 目标丢失后保留 ID 的最大帧数。
        """
        self.line = np.array(count_line, dtype=float)
        self.class_names = class_names
        self.track_buffer = track_buffer

        # track_id -> {side, cls, frames_missed}
        self.tracks = {}
        # 分车型 + 分方向计数
        self.counts = defaultdict(lambda: {"up": 0, "down": 0})
        self.total = 0

    # --- 几何：判断点位于直线哪一侧 -------------------------------------- #
    def _side(self, point):
        """用直线方程 (x2-x1)(y-y1) - (y2-y1)(x-x1) 的符号表示两侧。"""
        x, y = point
        x1, y1, x2, y2 = self.line
        return (x2 - x1) * (y - y1) - (y2 - y1) * (x - x1)

    def update(self, tracks):
        """
        处理一帧的跟踪结果。

        Args:
            tracks: 列表，每项 dict 含 track_id, cls, center(x,y), bbox。
        """
        active_ids = set()

        for t in tracks:
            tid = t["track_id"]
            cls = t["cls"]
            center = t["center"]
            active_ids.add(tid)
            side = np.sign(self._side(center))

            if tid not in self.tracks:
                # 新目标：先记录所在侧，不计数
                self.tracks[tid] = {"side": side, "cls": cls, "missed": 0}
                continue

            prev = self.tracks[tid]
            prev_side = prev["side"]

            # 两侧符号发生翻转（且不为 0）说明穿越了计数线
            if prev_side != 0 and side != 0 and prev_side != side:
                name = self.class_names.get(cls, str(cls))
                direction = "up" if side < 0 else "down"
                self.counts[name][direction] += 1
                self.total += 1
                prev["cls"] = cls

            # 更新侧别与存活计数
            prev["side"] = side
            prev["missed"] = 0

        # 清理长时间丢失的 ID
        for tid in list(self.tracks.keys()):
            if tid not in active_ids:
                self.tracks[tid]["missed"] += 1
                if self.tracks[tid]["missed"] > self.track_buffer:
                    del self.tracks[tid]

    def summary(self):
        """返回可序列化的统计结果。"""
        detail = {name: dict(dirs) for name, dirs in self.counts.items()}
        return {"total": self.total, "by_class": detail}


# --------------------------------------------------------------------------- #
# 可视化绘制
# --------------------------------------------------------------------------- #
def draw_line(frame, line):
    x1, y1, x2, y2 = map(int, line)
    cv2.line(frame, (x1, y1), (x2, y2), (0, 0, 255), 2)
    cv2.putText(frame, "COUNT LINE", (x1 + 5, y1 - 8),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)


def draw_stats(frame, counter, fps_text=""):
    h, w = frame.shape[:2]
    panel = np.zeros((150, w, 3), dtype=np.uint8)
    panel[:] = (40, 40, 40)

    lines = [f"TOTAL: {counter.total}"]
    for name, dirs in counter.summary()["by_class"].items():
        lines.append(f"{name:10s} up={dirs['up']}  down={dirs['down']}")
    if fps_text:
        lines.append(fps_text)

    for i, text in enumerate(lines):
        cv2.putText(panel, text, (15, 30 + i * 28),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
    return np.vstack([panel, frame])


# --------------------------------------------------------------------------- #
# 主流程
# --------------------------------------------------------------------------- #
def load_config(path):
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def extract_tracks(result, vehicle_classes):
    """从 YOLO 结果中提取跟踪目标列表。"""
    out = []
    if result.boxes.id is None:
        return out
    ids = result.boxes.id.cpu().numpy().astype(int)
    clss = result.boxes.cls.cpu().numpy().astype(int)
    confs = result.boxes.conf.cpu().numpy()
    xyxy = result.boxes.xyxy.cpu().numpy()

    for i, tid in enumerate(ids):
        cls = int(clss[i])
        if cls not in vehicle_classes:
            continue
        x1, y1, x2, y2 = xyxy[i]
        center = ((x1 + x2) / 2, (y1 + y2) / 2)
        out.append({
            "track_id": int(tid),
            "cls": cls,
            "conf": float(confs[i]),
            "center": center,
            "bbox": (x1, y1, x2, y2),
        })
    return out


def process(cfg):
    base = Path(__file__).resolve().parent
    model_path = base / cfg["model"]
    source = cfg["source"]
    if not Path(source).is_absolute():
        source = str(base / source)

    out_dir = base / cfg["output_dir"]
    out_dir.mkdir(parents=True, exist_ok=True)

    model = YOLO(str(model_path))
    counter = VehicleCounter(
        count_line=cfg["count_line"],
        class_names=cfg["class_names"],
        track_buffer=cfg.get("track_buffer", 30),
    )

    is_image = Path(source).suffix.lower() in {".jpg", ".jpeg", ".png", ".bmp"}
    # 输入为 0/1 等数字时按摄像头编号处理
    is_camera = source.isdigit()
    writer = None
    frame_idx = 0
    fps = 0.0
    image_frame = None
    # 抽帧步长：每隔 stride 帧做一次推理（视频提速用），1 表示逐帧
    stride = max(1, int(cfg.get("frame_stride", 1)))
    last_annotated = None

    if is_image:
        image_frame = cv2.imread(source)
        if image_frame is None:
            raise FileNotFoundError(f"无法读取图片: {source}")
    else:
        cam_idx = int(source) if is_camera else source
        cap = cv2.VideoCapture(cam_idx)
        if not cap.isOpened():
            raise FileNotFoundError(f"无法打开输入源: {source}")
        fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
        w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        scale = cfg.get("resize", 1.0)
        # 标注帧与 Writer 统一使用缩放后尺寸
        ow, oh = int(w * scale), int(h * scale)
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        writer = cv2.VideoWriter(str(out_dir / "counted.mp4"), fourcc, fps, (ow, oh + 150))

    while True:
        if is_image:
            if frame_idx >= 1:
                break
            frame = image_frame
        else:
            ok, frame = cap.read()
            if not ok:
                break
        frame_idx += 1

        # 跳帧：非推理帧沿用上一帧标注，保证输出视频连贯
        if (not is_image) and stride > 1 and (frame_idx % stride != 1) and last_annotated is not None:
            if writer is not None:
                writer.write(last_annotated)
            continue

        if cfg.get("resize", 1.0) != 1.0:
            frame = cv2.resize(frame, None, fx=cfg["resize"], fy=cfg["resize"])

        # 跟踪推理：persist=True 表示跨帧保持 ID；显式指定 bytetrack 跟踪器
        results = model.track(
            frame,
            persist=True,
            tracker="bytetrack.yaml",
            conf=cfg["confidence"],
            iou=cfg["iou"],
            verbose=False,
        )
        result = results[0]
        tracks = extract_tracks(result, cfg["vehicle_classes"])
        counter.update(tracks)

        # 在帧上绘制检测框（沿用 ultralytics 的标注）
        annotated = result.plot()
        draw_line(annotated, cfg["count_line"])
        annotated = draw_stats(annotated, counter, f"FPS ~ {fps:.1f}")
        last_annotated = annotated

        if writer is not None:
            writer.write(annotated)
        else:
            cv2.imwrite(str(out_dir / "counted.jpg"), annotated)

        if cfg.get("show_window", False):
            cv2.imshow("vehicle counter", annotated)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    if not is_image:
        cap.release()
    if writer is not None:
        writer.release()
    cv2.destroyAllWindows()

    # 输出 JSON 统计结果
    summary = counter.summary()
    summary["frames"] = frame_idx
    with open(out_dir / "result.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print("===== 计数完成 =====")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"输出目录: {out_dir}")
    return summary


def parse_args():
    parser = argparse.ArgumentParser(description="基于 YOLOv8 的车辆自动计数系统")
    parser.add_argument("--config", default="config.yaml", help="配置文件路径")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    cfg = load_config(args.config)
    process(cfg)
