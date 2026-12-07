"""Long grasp + tap: does the pad stay stuck after a long rigid-object grasp, and does a tap free it?

Same follower gripper setup as grip_force_check.py (lerobot so_follower gripper settings, only the
gripper moves, it follows the leader gripper). Spoken phases (spd-say):
  1. "open, ball between the jaws, not touching"  8 s   baseline = last 5 s
  2. "close on the ball and hold"                 HOLD_S (default 40)
  3. "open and take the ball away"                6 s   follower torque off at the end
  -> release clock starts ("hands off")
  4. "tap now" at 10 s, "tap harder" at 60 s (tap the jaw next to the pad, not the pad)
  5. "done" at WAIT_S (default 120)
Prints the offset from baseline (touched taxels and whole pad) at several times after release.

Usage (lerobot env): python tactile/hold_recovery_test.py [OUT=hold_recovery.npz] [HOLD_S=40] [WAIT_S=120]
"""
import json
import sys
import time

import numpy as np

from grip_force_check import CAL, FOL_PORT, LEAD_PORT, Tactile, gripper_bus, say

TAPS = [(10, "tap now"), (60, "tap harder")]


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "hold_recovery.npz"
    hold = float(sys.argv[2]) if len(sys.argv) > 2 else 40.0
    wait = float(sys.argv[3]) if len(sys.argv) > 3 else 120.0
    tac = Tactile()
    tac.start()
    lead = gripper_bus(LEAD_PORT, CAL / "teleoperators/so_leader/my_leader.json")
    fol = gripper_bus(FOL_PORT, CAL / "robots/so_follower/my_follower.json")
    with fol.torque_disabled():
        fol.write("P_Coefficient", "gripper", 16)
        fol.write("I_Coefficient", "gripper", 0)
        fol.write("D_Coefficient", "gripper", 32)
        fol.write("Max_Torque_Limit", "gripper", 500)
        fol.write("Protection_Current", "gripper", 250)
        fol.write("Overload_Torque", "gripper", 25)
    a, n = fol.model_ctrl_table["sts3215"]["Goal_Position"]
    a_te, n_te = fol.model_ctrl_table["sts3215"]["Torque_Enable"]
    lc = json.loads((CAL / "teleoperators/so_leader/my_leader.json").read_text())["gripper"]
    fc = json.loads((CAL / "robots/so_follower/my_follower.json").read_text())["gripper"]

    def follow():  # raw access: the follower reports Overload while it squeezes the ball
        r = lead.read("Present_Position", "gripper", normalize=False)
        x = min(max((r - lc["range_min"]) / (lc["range_max"] - lc["range_min"]), 0), 1)
        fol._write(a, n, 6, round(fc["range_min"] + x * (fc["range_max"] - fc["range_min"])), raise_on_error=False)

    ts, frames = [], []

    def run(seconds, move):
        t_end = time.monotonic() + seconds
        while time.monotonic() < t_end:
            tl = time.monotonic()
            if move:
                follow()
            if tac.latest is not None:
                ts.append(time.monotonic())
                frames.append(tac.latest)
            time.sleep(max(0, 1 / 30 - (time.monotonic() - tl)))

    marks = {}
    try:
        say("get ready")
        follow()
        fol._write(a_te, n_te, 6, 1, raise_on_error=False)
        time.sleep(4)
        for name, secs, spoken in [("open", 8, "open, ball between the jaws, not touching"),
                                   ("hold", hold, "close on the ball and hold"),
                                   ("remove", 6, "open and take the ball away")]:
            say(spoken)
            print(f"=== {spoken} ({secs:.0f} s)", flush=True)
            marks[name] = time.monotonic()
            run(secs, True)
        for _ in range(3):
            fol._write(a_te, n_te, 6, 0, raise_on_error=False)
        t_rel = time.monotonic()
        marks["release"] = t_rel
        say("hands off")
        print("=== hands off, release clock starts", flush=True)
        done = 0.0
        for at, spoken in TAPS:
            run(at - done, False)
            say(spoken)
            print(f"=== {spoken} ({at} s after release)", flush=True)
            done = at
        run(wait - done, False)
        say("done")
    finally:
        for _ in range(3):
            fol._write(a_te, n_te, 6, 0, raise_on_error=False)
        fol.disconnect(disable_torque=False)
        lead.disconnect(disable_torque=False)
        tac.stop.set()
        tac.join(timeout=1)
        t = np.array(ts)
        f = np.array(frames, np.uint8)
        np.savez(out, t=t, frames=f, **{k: v for k, v in marks.items()})
        print(f"saved {len(t)} frames to {out}", flush=True)
    if "release" not in marks:
        return
    f = f.astype(float)
    base = f[(t >= marks["hold"] - 5) & (t < marks["hold"])].mean(0)
    hold_m = (t >= marks["hold"]) & (t < marks["remove"])
    peak = f[hold_m].max(0) - base
    touched = peak > 20
    print(f"\nBaseline sum {base.sum():.0f}. Hold: peak sum above baseline {(f[hold_m] - base).sum((1, 2)).max():.0f},"
          f" end of hold {(f[hold_m][-15:] - base).sum((1, 2)).mean():.0f}. Touched taxels {touched.sum()},"
          f" peak on touched (mean) {peak[touched].mean() if touched.any() else 0:.1f}")
    print("Offset from baseline after release (0.5 s window):")
    print("  t after release   touched mean / max   whole pad sum")
    for dt in [0.5, 1, 2, 5, 9.5, 12, 15, 30, 59.5, 62, 65, 90, wait - 0.5]:
        m = (t >= t_rel + dt - 0.25) & (t < t_rel + dt + 0.25)
        if not m.any():
            continue
        d = f[m].mean(0) - base
        tm = f"{d[touched].mean():6.1f} / {d[touched].max():6.1f}" if touched.any() else "   n/a"
        print(f"  {dt:6.1f} s          {tm}        {d.sum():+8.0f}")


if __name__ == "__main__":
    main()
