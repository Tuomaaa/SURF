"""Does the tactile reading change with arm pose / cable flex when nothing touches the pad?

Tactile only. The follower is torque-off; move it by hand. Spoken phases (spd-say), raw frames
saved to OUT, per-phase sum summary printed.

Usage (lerobot env): python tactile/arm_motion_check.py [OUT=arm_motion.npz] [SET=sweep]
SET: sweep (whole arm / wrist / cable), wires (arm still, shake each wire group: electrical, C1),
     pose (wires held still, wrist roll / flex poses: layers shifting with gravity, C2).
"""
import sys
import time

import numpy as np

from grip_force_check import Tactile, say

PHASE_SETS = {}
PHASE_SETS["sweep"] = [  # (seconds, spoken); never touch the pad
    (10, "hands off"),
    (25, "move the whole arm slowly, like reaching into the box and out"),
    (10, "stop, hands off"),
    (20, "bend and twist the wrist slowly"),
    (10, "stop, hands off"),
    (15, "wiggle the cable near the gripper"),
    (10, "stop, hands off"),
]
PHASE_SETS["wires"] = [
    (8, "hands off"),
    (6, "shake the jumper wires"), (6, "stop"),
    (6, "shake the blue pill board"), (6, "stop"),
    (6, "shake the C H 3 4 3 adapter"), (6, "stop"),
    (6, "shake the U S B cable"), (6, "stop"),
    (6, "shake the flat cable at the gripper"), (8, "stop"),
]
PHASE_SETS["pose"] = [  # hold the wire bundle still with one hand the whole time
    (8, "hold the wires still, hands off the arm"),
    (8, "wrist roll to zero, then stop"), (6, "hold"),
    (8, "wrist roll to ninety degrees, then stop"), (6, "hold"),
    (8, "wrist roll to one eighty, then stop"), (6, "hold"),
    (8, "wrist roll back to zero, then stop"), (6, "hold"),
    (8, "flex the wrist, pad facing up, then stop"), (6, "hold"),
    (8, "flex the wrist, pad facing down, then stop"), (6, "hold"),
    (8, "back to the start pose, then stop"), (6, "hold"),
]


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "arm_motion.npz"
    PHASES = PHASE_SETS[sys.argv[2] if len(sys.argv) > 2 else "sweep"]
    tac = Tactile()
    tac.start()
    say("get ready, do not touch the pad")
    time.sleep(5)
    ts, frames, phase = [], [], []
    for p, (secs, spoken) in enumerate(PHASES):
        say(spoken)
        print(f"=== phase {p}: {spoken} ({secs} s)", flush=True)
        t_end = time.monotonic() + secs
        while time.monotonic() < t_end:
            if tac.latest is not None:
                ts.append(time.monotonic())
                frames.append(tac.latest)
                phase.append(p)
            time.sleep(1 / 30)
    say("done")
    tac.stop.set()
    tac.join(timeout=1)
    t, f, ph = np.array(ts), np.array(frames, np.uint8), np.array(phase)
    np.savez(out, t=t, frames=f, phase=ph)
    s = f.astype(int).sum((1, 2))
    base = f[ph == 0].astype(float).mean(0)
    on = base > 3
    print("per phase: sum median / min / max, last 2 s; at the min and max frame: scale vs the phase-0 pattern"
          " and taxels lit (>5) where the phase-0 pattern is 0 (scale ~ with 0 new = electrical, new taxels = layers)")
    for p, (_, spoken) in enumerate(PHASES):
        m = ph == p
        ext = []
        for i in (np.where(m)[0][np.argmin(s[m])], np.where(m)[0][np.argmax(s[m])]):
            x = f[i].astype(float)
            ext.append(f"{(x[on] @ base[on]) / (base[on] @ base[on]):.2f}/{int((x[~on] > 5).sum())}")
        print(f"{p:2d} {spoken[:40]:40s} sum med {np.median(s[m]):6.0f} min {s[m].min():5d} max {s[m].max():5d}"
              f" last 2 s {np.median(s[m][-60:]):6.0f}  min {ext[0]} max {ext[1]}")


if __name__ == "__main__":
    main()
