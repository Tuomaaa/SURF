"""Print raw tactile stats (no baseline, no threshold) every 0.25 s.

Usage: python rawprobe.py [PORT] [SECONDS]
Prints the max taxel (row, col, value), the number of taxels > 3, and frame rate.
"""
import sys
import time

import numpy as np
import serial

PORT = sys.argv[1] if len(sys.argv) > 1 else "COM13"
SECONDS = float(sys.argv[2]) if len(sys.argv) > 2 else 20.0
ROWS, COLS = 16, 32
N = ROWS * COLS

s = serial.Serial(PORT, 2_000_000, timeout=0.05)
s.reset_input_buffer()
buf = bytearray()
t0 = time.time()
last = t0
nframes = 0
peak = np.zeros((ROWS, COLS), np.uint8)
latest = None
while time.time() - t0 < SECONDS:
    buf += s.read(8192)
    while True:
        i = buf.find(b"\xAA\x55")
        if i < 0 or len(buf) < i + 2 + N:
            break
        latest = np.frombuffer(bytes(buf[i + 2:i + 2 + N]), np.uint8).reshape(ROWS, COLS)
        peak = np.maximum(peak, latest)
        del buf[:i + 2 + N]
        nframes += 1
    now = time.time()
    if now - last >= 0.25 and latest is not None:
        r, c = np.unravel_index(np.argmax(latest), latest.shape)
        print(f"t={now - t0:5.2f}  max r{r:2d} c{c:2d} = {latest[r, c]:3d}  "
              f"n>3 = {(latest > 3).sum():3d}  fps={nframes / (now - t0):.0f}", flush=True)
        last = now
s.close()
print("peak over run: max", peak.max(), "taxels ever > 3:", (peak > 3).sum())
print("rows ever > 3:", sorted(set(np.where(peak > 3)[0].tolist())))
print("cols ever > 3:", sorted(set(np.where(peak > 3)[1].tolist())))
