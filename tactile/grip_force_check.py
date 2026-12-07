"""Gripper-only teleop + logging: is the follower grip force too weak to load the pad?

Only the gripper moves: the follower gripper (id 6) follows the leader gripper with the same
settings lerobot's so_follower writes (P=16, Max_Torque_Limit 500, Protection_Current 250,
Overload_Torque 25). All other follower joints stay torque-off. Phases are spoken (spd-say).
Logs follower gripper position / goal / Present_Load / Present_Current / Torque_Limit and the
tactile sum at ~30 Hz to OUT. Columns of rows: t, phase, goal, pos (0..100),\nload, current, Torque_Limit, status error byte.

Usage (lerobot env): python tactile/grip_force_check.py [OUT=grip_force_check.npz]
"""
import json
import subprocess
import sys
import threading
import time
from pathlib import Path

import numpy as np
import serial

from lerobot.motors import Motor, MotorCalibration, MotorNormMode
from lerobot.motors.feetech import FeetechMotorsBus

FOL_PORT = "/dev/serial/by-id/usb-1a86_USB_Single_Serial_5B79015576-if00"
LEAD_PORT = "/dev/serial/by-id/usb-1a86_USB_Single_Serial_5B8E112511-if00"
TAC_PORT = "/dev/serial/by-id/usb-1a86_USB_Single_Serial_5B7E007322-if00"
CAL = Path.home() / ".cache/huggingface/lerobot/calibration"
PHASES = [  # (seconds, spoken)
    (8, "gripper open, hands off"),
    (15, "close on the ball and hold"),
    (8, "open"),
    (15, "close on the ball and hold"),
    (8, "open"),
]


def say(text):
    subprocess.Popen(["spd-say", "-w", text], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def gripper_bus(port, calib_file):
    c = json.loads(calib_file.read_text())["gripper"]
    bus = FeetechMotorsBus(port=port, motors={"gripper": Motor(6, "sts3215", MotorNormMode.RANGE_0_100)},
                           calibration={"gripper": MotorCalibration(**c)})
    bus.connect()
    return bus


class Tactile(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.ser = serial.Serial(TAC_PORT, 2_000_000, timeout=0.05)
        self.latest = None
        self.stop = threading.Event()

    def run(self):
        buf = bytearray()
        while not self.stop.is_set():
            buf += self.ser.read(4096)
            while True:
                i = buf.find(b"\xAA\x55")
                if i < 0 or len(buf) < i + 514:
                    break
                self.latest = np.frombuffer(bytes(buf[i + 2:i + 514]), np.uint8).reshape(16, 32)[:12, :31].copy()
                del buf[:i + 514]
        self.ser.close()


def signed(v, bit):
    return -(v & ((1 << bit) - 1)) if v & (1 << bit) else v


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "grip_force_check.npz"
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
    # The follower gripper reports "Overload error" in every status packet while it pushes on the
    # ball, and lerobot's read/write raise on it. So the follower is accessed raw with
    # raise_on_error=False and the error byte is logged (bit 5 = overload).
    table = fol.model_ctrl_table["sts3215"]

    def fw(name, val):
        a, n = table[name]
        fol._write(a, n, 6, val, raise_on_error=False)

    def fr(name):
        a, n = table[name]
        v, _, err = fol._read(a, n, 6, raise_on_error=False)
        return v, err

    lc = json.loads((CAL / "teleoperators/so_leader/my_leader.json").read_text())["gripper"]
    fc = json.loads((CAL / "robots/so_follower/my_follower.json").read_text())["gripper"]

    def goal_raw():  # leader raw -> 0..100 -> follower raw, as RANGE_0_100 does
        r = lead.read("Present_Position", "gripper", normalize=False)
        x = min(max((r - lc["range_min"]) / (lc["range_max"] - lc["range_min"]), 0), 1)
        return x * 100, round(fc["range_min"] + x * (fc["range_max"] - fc["range_min"]))

    rows, frames = [], []
    try:
        say("get ready")
        fw("Goal_Position", goal_raw()[1])
        fw("Torque_Enable", 1)
        time.sleep(4)
        t0 = time.monotonic()
        for p, (dur, spoken) in enumerate(PHASES):
            say(spoken)
            print(f"=== phase {p}: {spoken} ({dur} s)", flush=True)
            t_end = time.monotonic() + dur
            last = 0.0
            while time.monotonic() < t_end:
                tl = time.monotonic()
                goal, g = goal_raw()
                fw("Goal_Position", g)
                pos_raw, err = fr("Present_Position")
                pos = (pos_raw - fc["range_min"]) / (fc["range_max"] - fc["range_min"]) * 100
                load = signed(fr("Present_Load")[0], 10)
                cur = signed(fr("Present_Current")[0], 15)
                tlim = fr("Torque_Limit")[0]
                f = tac.latest
                rows.append((time.monotonic() - t0, p, goal, pos, load, cur, tlim, err))
                frames.append(f if f is not None else np.zeros((12, 31), np.uint8))
                if time.monotonic() - last > 0.5:
                    last = time.monotonic()
                    print(f"  goal {goal:5.1f} pos {pos:5.1f} load {load:5d} cur {cur:4d} tlim {tlim:4d}"
                          f" err {err:3d} tactile {int(frames[-1].sum()):5d}", flush=True)
                time.sleep(max(0, 1 / 30 - (time.monotonic() - tl)))
        say("done")
    finally:
        for _ in range(3):
            fw("Torque_Enable", 0)
        np.savez(out, rows=np.array(rows, float), frames=np.array(frames, np.uint8))
        print(f"saved {len(rows)} rows to {out}; follower gripper torque_enable = {fr('Torque_Enable')[0]}",
              flush=True)
        fol.disconnect(disable_torque=False)
        lead.disconnect(disable_torque=False)
        tac.stop.set()
        tac.join(timeout=1)


if __name__ == "__main__":
    main()
