"""Live probe: print which columns of one row are hot right now.

Usage: python probe_live.py [PORT] [THRESHOLD] [ROW]
  Wire on 4067 I0 (row 0). Touch one pin, read the line, move to the next pin.
  Unlike legtest.py, every change is printed, not only the first time a column lights.
Ctrl+C to stop.
"""
import sys
import time

import numpy as np
import serial

PORT = sys.argv[1] if len(sys.argv) > 1 else "COM13"
TH = int(sys.argv[2]) if len(sys.argv) > 2 else 20
ROW = int(sys.argv[3]) if len(sys.argv) > 3 else 0
ROWS, COLS, N = 16, 32, 512

s = serial.Serial(PORT, 2_000_000, timeout=0.05)
s.reset_input_buffer()
buf = bytearray()
last = None
last_print = 0.0
print(f"row={ROW} threshold={TH}. Touch a pin. Output: leg number (value).", flush=True)
try:
    while True:
        buf += s.read(8192)
        f = None
        while True:
            i = buf.find(b"\xAA\x55")
            if i < 0 or len(buf) < i + 2 + N:
                break
            f = np.frombuffer(bytes(buf[i + 2:i + 2 + N]), np.uint8).reshape(ROWS, COLS)
            del buf[:i + 2 + N]
        if len(buf) > 50000:
            del buf[:-1000]
        if f is None:
            continue
        hot = [c for c in range(COLS) if f[ROW, c] > TH]
        now = time.time()
        if hot != last and now - last_print > 0.2:
            txt = "  ".join(f"leg {c + 1} ({f[ROW, c]})" for c in hot) or "-"
            print(f"{time.strftime('%H:%M:%S')}  {txt}", flush=True)
            last = hot
            last_print = now
except KeyboardInterrupt:
    pass
