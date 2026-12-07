"""Static tactile check: does squeezing an object between the jaws load the pad?

Tactile only, the arm is not touched (follower torque off, squeeze the gripper by hand).
Speaks each phase (spd-say, so no need to watch the screen), prints it and the live sum (baseline-subtracted), saves frames to OUT.

Usage (lerobot env): python tactile/static_check.py [OUT=static_check.npz]
"""
import subprocess
import sys
import time

import numpy as np
import serial

PORT = "/dev/serial/by-id/usb-1a86_USB_Single_Serial_5B7E007322-if00"
PHASES = [  # (seconds, prompt, spoken)
    (10, "IDLE: gripper open, touch nothing", "hands off"),
    (15, "SQUEEZE THE BALL between the jaws by hand, firm", "squeeze the ball"),
    (8, "RELEASE, gripper open, touch nothing", "release"),
    (15, "PRESS THE PAD directly with a finger, firm", "press the pad"),
    (8, "RELEASE, touch nothing", "release"),
]


def say(text):
    subprocess.Popen(["spd-say", "-w", text], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "static_check.npz"
    ser = serial.Serial(PORT, 2_000_000, timeout=0.05)
    ser.reset_input_buffer()
    buf = bytearray()
    ts, frames, phase_of = [], [], []
    say("get ready")
    time.sleep(5)
    ser.reset_input_buffer()
    base = None
    for p, (dur, prompt, spoken) in enumerate(PHASES):
        say(spoken)
        print(f"\n=== phase {p}: {prompt} ({dur} s) ===", flush=True)
        t_end = time.monotonic() + dur
        last = 0.0
        while time.monotonic() < t_end:
            buf += ser.read(4096)
            while True:
                i = buf.find(b"\xAA\x55")
                if i < 0 or len(buf) < i + 514:
                    break
                a = np.frombuffer(bytes(buf[i + 2:i + 514]), np.uint8).reshape(16, 32)[:12, :31].astype(int)
                del buf[:i + 514]
                ts.append(time.monotonic())
                frames.append(a)
                phase_of.append(p)
            if frames and base is None and p == 0 and time.monotonic() > t_end - dur + 2:
                base = np.mean(frames, axis=0)
            if frames and time.monotonic() - last > 0.5:
                last = time.monotonic()
                s = frames[-1].sum()
                d = 0 if base is None else np.clip(frames[-1] - base, 0, None).sum()
                print(f"  {t_end - time.monotonic():4.1f}s left  raw sum {s:5d}  above baseline {d:6.0f}", flush=True)
    ser.close()
    say("done")
    np.savez(out, t=np.array(ts), frames=np.array(frames, np.uint8), phase=np.array(phase_of))
    print(f"\nsaved {len(frames)} frames to {out}", flush=True)


if __name__ == "__main__":
    main()
