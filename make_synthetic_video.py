# -*- coding: utf-8 -*-
"""
合成一段车辆横向移动的测试视频，用于验证视频跟踪与越线计数链路。
从示例图中裁出 bus 区域，在画面中由左向右平移穿越计数线，
输出 data/synthetic_traffic.mp4。
"""
from pathlib import Path
import cv2
import numpy as np
from PIL import Image

base = Path(__file__).resolve().parent
src = base / "data" / "bus.png"
out = base / "data" / "synthetic_traffic.mp4"

# 用 PIL 读取（OpenCV 自带解码器对该 PNG 兼容不佳），再转 BGR
pil = Image.open(str(src)).convert("RGB")
img = cv2.cvtColor(np.array(pil), cv2.COLOR_RGB2BGR)
h, w = img.shape[:2]

# 裁出公交车区域（依据检测框 23,231,805,757）
x1, y1, x2, y2 = 23, 231, 805, 757
vehicle = img[y1:y2, x1:x2]
vh, vw = vehicle.shape[:2]

# 画布尺寸与视频参数
W, H = 960, 720
fps = 15
frames = 60
fourcc = cv2.VideoWriter_fourcc(*"mp4v")
writer = cv2.VideoWriter(str(out), fourcc, fps, (W, H))

bg = cv2.resize(img, (W, H))
speed = 18  # 每帧右移像素
start_x = -vw

for f in range(frames):
    frame = bg.copy()
    x = start_x + speed * f
    y = 80
    if y + vh > H:
        y = H - vh - 20
    if x < W and x + vw > 0:
        # 计算可粘贴区域
        sx = max(0, -x)
        ex = min(vw, W - x)
        if ex > sx and y + vh <= H:
            frame[y:y + vh, x + sx:x + ex] = vehicle[:, sx:ex]
    writer.write(frame)

writer.release()
print(f"saved: {out}  {W}x{H} {fps}fps {frames} frames")
