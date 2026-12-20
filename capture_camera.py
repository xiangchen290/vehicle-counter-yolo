# -*- coding: utf-8 -*-
"""
摄像头采集脚本：录制一段道路车流视频作为车辆计数演示素材。
按 q 结束录制，视频保存到 data/traffic.mp4。
用法: python capture_camera.py [摄像头编号，默认0]
"""
import sys
from pathlib import Path

import cv2

base = Path(__file__).resolve().parent
data_dir = base / "data"
data_dir.mkdir(exist_ok=True)
out_path = data_dir / "traffic.mp4"

cam_idx = int(sys.argv[1]) if len(sys.argv) > 1 else 0
cap = cv2.VideoCapture(cam_idx)
if not cap.isOpened():
    raise SystemExit(f"无法打开摄像头 {cam_idx}")

fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
fourcc = cv2.VideoWriter_fourcc(*"mp4v")
writer = cv2.VideoWriter(str(out_path), fourcc, fps, (w, h))

print(f"录制中 {w}x{h} @ {fps:.1f}fps，按 q 结束...")
while True:
    ok, frame = cap.read()
    if not ok:
        break
    writer.write(frame)
    cv2.imshow("capture (q to quit)", frame)
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
writer.release()
cv2.destroyAllWindows()
print(f"已保存: {out_path}")
