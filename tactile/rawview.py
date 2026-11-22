"""Live raw tactile view: no baseline, no threshold.

Usage: python rawview.py [PORT] [FULL_SCALE]
FULL_SCALE (default 64) maps to the top of the color map, so weak signals are visible.
Keys: + / - change FULL_SCALE, q quits. Max taxel and value are drawn on the image.
"""
import sys

import cv2
import numpy as np
import serial

PORT = sys.argv[1] if len(sys.argv) > 1 else "COM13"
scale = int(sys.argv[2]) if len(sys.argv) > 2 else 64
ROWS, COLS = 16, 32
N = ROWS * COLS
PX = 30

s = serial.Serial(PORT, 2_000_000, timeout=0.02)
s.reset_input_buffer()
buf = bytearray()
latest = np.zeros((ROWS, COLS), np.uint8)
while True:
    buf += s.read(8192)
    while True:
        i = buf.find(b"\xAA\x55")
        if i < 0 or len(buf) < i + 2 + N:
            break
        latest = np.frombuffer(bytes(buf[i + 2:i + 2 + N]), np.uint8).reshape(ROWS, COLS).copy()
        del buf[:i + 2 + N]
    if len(buf) > 50000:
        del buf[:-1000]

    img = np.clip(latest.astype(np.float32) * 255.0 / scale, 0, 255).astype(np.uint8)
    img = cv2.applyColorMap(cv2.resize(img, (COLS * PX, ROWS * PX), interpolation=cv2.INTER_NEAREST),
                            cv2.COLORMAP_VIRIDIS)
    r, c = np.unravel_index(np.argmax(latest), latest.shape)
    cv2.putText(img, f"max r{r} c{c} = {latest[r, c]}   full scale {scale}   (+/- , q)",
                (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
    cv2.imshow("raw tactile (row 0 at top, col 0 at left)", img)
    k = cv2.waitKey(1) & 0xFF
    if k == ord("q"):
        break
    if k in (ord("+"), ord("=")):
        scale = max(4, scale // 2)
    if k == ord("-"):
        scale = min(255, scale * 2)
s.close()
cv2.destroyAllWindows()
