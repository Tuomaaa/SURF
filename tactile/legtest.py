"""Connector leg test: logs which rows/columns light up while you touch legs.

Usage: python legtest.py [PORT] [cols|rows] [THRESHOLD]
  cols: wire on 4067 I0 (row 0), touch FPC2 legs. Expect r0 c(k-1) for leg k.
  rows: wire on U2 QA (col 0), touch FPC1 legs. Expect r(k-1) c0 for leg k.
Prints each new hit as it appears, plus a status line of seen / missing every 5 s.
Writes the same to legtest_result.txt. Ctrl+C to stop.
"""
import sys
import time

import numpy as np
import serial

PORT = sys.argv[1] if len(sys.argv) > 1 else "COM13"
MODE = sys.argv[2] if len(sys.argv) > 2 else "cols"
TH = int(sys.argv[3]) if len(sys.argv) > 3 else 40
ROWS, COLS, N = 16, 32, 512
EXPECT = list(range(32)) if MODE == "cols" else list(range(12))

out = open("legtest_result.txt", "w")


def log(msg):
    print(msg, flush=True)
    out.write(msg + "\n")
    out.flush()


s = serial.Serial(PORT, 2_000_000, timeout=0.05)
s.reset_input_buffer()
buf = bytearray()
seen = {}
last = time.time()
log(f"mode={MODE} threshold={TH}, touch legs now")
try:
    while True:
        buf += s.read(8192)
        while True:
            i = buf.find(b"\xAA\x55")
            if i < 0 or len(buf) < i + 2 + N:
                break
            f = np.frombuffer(bytes(buf[i + 2:i + 2 + N]), np.uint8).reshape(ROWS, COLS)
            del buf[:i + 2 + N]
            hot = np.argwhere(f > TH)
            for r, c in hot:
                key = int(c) if MODE == "cols" else int(r)
                other = int(r) if MODE == "cols" else int(c)
                if key not in seen:
                    seen[key] = other
                    tag = "" if other == 0 else f"  (unexpected {'row' if MODE == 'cols' else 'col'} {other})"
                    log(f"leg {key + 1:2d} -> {'c' if MODE == 'cols' else 'r'}{key}  value {f[r, c]}{tag}")
        if len(buf) > 50000:
            del buf[:-1000]
        if time.time() - last > 5:
            last = time.time()
            miss = [k + 1 for k in EXPECT if k not in seen]
            log(f"[status] ok {len(EXPECT) - len(miss)}/{len(EXPECT)}, missing legs: {miss}")
except KeyboardInterrupt:
    pass
miss = [k + 1 for k in EXPECT if k not in seen]
log(f"[final] missing legs: {miss}")
