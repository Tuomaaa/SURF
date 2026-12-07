"""Measure how the idle baseline recovers after one press (Velostat hysteresis / creep).

Usage: python tactile/recovery_test.py [PORT] [WAIT_S=30] [TAP_S]
With TAP_S: at TAP_S seconds after release it says "tap now" (tap the jaw next to the pad a few
times); the table then also shows the offset right before and after the tap.
Follow the prompts (also spoken with spd-say if available): hands off, press for 2 s, release, hands off until the end.
Uses rows r0-r11 and cols c0-c30 (r12-r15 unused, c31 dead).
Prints, for the taxels that the press touched, the offset from the pre-press baseline
at several times after release, and the same for the whole pad.
"""
import shutil
import subprocess
import sys
import time

import numpy as np
import serial

PORT = sys.argv[1] if len(sys.argv) > 1 else "COM13"
WAIT = float(sys.argv[2]) if len(sys.argv) > 2 else 30.0
TAP = float(sys.argv[3]) if len(sys.argv) > 3 else None

s = serial.Serial(PORT, 2_000_000, timeout=0.05)
s.reset_input_buffer()
buf = bytearray()
ts, fr = [], []


def say(text):
    if shutil.which("spd-say"):
        subprocess.Popen(["spd-say", text], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def grab(seconds):
    global buf
    t_end = time.monotonic() + seconds
    while time.monotonic() < t_end:
        buf += s.read(8192)
        while True:
            i = buf.find(b"\xAA\x55")
            if i < 0 or len(buf) < i + 514:
                break
            ts.append(time.monotonic())
            fr.append(np.frombuffer(bytes(buf[i + 2:i + 514]), np.uint8).reshape(16, 32)[:12, :31])
            del buf[:i + 514]


say("hands off")
print("Hands off. Recording baseline (5 s)...", flush=True)
grab(5)
n_base = len(fr)
say("press now")
print(">>> PRESS NOW, hold firmly (3 s)", flush=True)
grab(3)
t_rel = time.monotonic()
say("release")
print(f">>> RELEASE. Hands off for {WAIT:.0f} s...", flush=True)
if TAP is None:
    grab(WAIT)
else:
    grab(TAP)
    say("tap now")
    print(f">>> TAP the jaw next to the pad a few times (at {TAP:.0f} s after release)", flush=True)
    grab(WAIT - TAP)
s.close()
say("done")

t = np.array(ts)
a = np.array(fr).astype(float)
base = a[:n_base].mean(0)
press = a[n_base:][(t[n_base:] < t_rel)]
peak = press.max(0) - base
touched = peak > 20
print(f"\n{len(a)} frames. Baseline sum {base.sum():.0f}. Press peak sum above baseline {(press - base).sum((1, 2)).max():.0f}")
print(f"Touched taxels (peak > baseline + 20): {touched.sum()}")
if not touched.any():
    sys.exit("No press detected.")
print("Offset from baseline after release (mean over 0.5 s window):")
print("  t after release   touched taxels (mean / max)   whole pad sum")
times = [0.5, 1, 2, 5, 10, 20, WAIT - 0.5]
if TAP is not None:
    times = sorted(set(times + [TAP - 0.5, TAP + 2, TAP + 5]))
for dt in times:
    m = (t >= t_rel + dt - 0.25) & (t < t_rel + dt + 0.25)
    if not m.any():
        continue
    d = a[m].mean(0) - base
    print(f"  {dt:6.1f} s          {d[touched].mean():6.1f} / {d[touched].max():6.1f}"
          f"              {d.sum():+8.0f}")
print(f"Press peak on touched taxels (mean): {peak[touched].mean():.1f}")
