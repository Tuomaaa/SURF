"""Re-calibrate only wrist_roll (id 5) or gripper (id 6) on the SO-101 follower.

The LeFlexiTac wrist has no mechanical stop; past some angle the cables get pulled.
lerobot-calibrate fixes wrist_roll to 0..4095 (no limits) and redoes every joint; this script
touches one motor only (--motor=wrist_roll, the default, or --motor=gripper).

Usage (lerobot env):
  python policy/recalib_follower.py record [SECONDS=30] [--motor=gripper]   torque off, log travel (no writes)
  python policy/recalib_follower.py apply [--dry] [--motor=gripper]         compute + write (json backup first)
  python policy/recalib_follower.py leader [--dry]        align leader wrist_roll zero to the follower (same pose)
  python policy/recalib_follower.py restore [--motor=gripper]   write the backup json back (follower)

record: turn wrist_roll from one cable limit to the other within SECONDS. Hold the gripper.
  With --motor=gripper: open the gripper fully and close it until the jaws touch.

apply (gripper): Homing_Offset puts the middle of the travel at 2047, range = recorded min/max
(RANGE_0_100 maps leader 0..100 onto it), as lerobot-calibrate does.

apply (wrist_roll):
- Positions are converted to the actual encoder angle (Present + Homing_Offset) and unwrapped,
  so a travel that crosses the 0/4095 seam is handled.
- New Homing_Offset puts the middle of the travel at 2047 (as lerobot-calibrate does with the
  "middle of range" pose), so the range never crosses the seam.
- Range is symmetric around 2047 minus MARGIN ticks per side. lerobot DEGREES mode uses the range
  midpoint as 0 deg, so 0 deg = middle of the cable travel. Min/Max go into the servo's position
  limit registers, so the servo stops there even if the leader turns further.
"""
import json
import shutil
import sys
import time
from pathlib import Path

from lerobot.motors import Motor, MotorCalibration, MotorNormMode
from lerobot.motors.feetech import FeetechMotorsBus

PORT = "/dev/serial/by-id/usb-1a86_USB_Single_Serial_5B79015576-if00"
CALIB = Path.home() / ".cache/huggingface/lerobot/calibration/robots/so_follower/my_follower.json"
BACKUP = CALIB.with_name("my_follower.before_recalib.json")
LEADER_PORT = "/dev/serial/by-id/usb-1a86_USB_Single_Serial_5B8E112511-if00"
LEADER_CALIB = CALIB.parents[2] / "teleoperators/so_leader/my_leader.json"
LEADER_BACKUP = LEADER_CALIB.with_name("my_leader.before_recalib.json")
MOTOR = "wrist_roll"
for _a in sys.argv[2:]:
    if _a.startswith("--motor="):
        MOTOR = _a.split("=", 1)[1]
MOTOR_ID = {"wrist_roll": 5, "gripper": 6}[MOTOR]
SAMPLES = Path(__file__).with_name("recalib_samples.json" if MOTOR == "wrist_roll" else f"recalib_samples_{MOTOR}.json")
RES = 4096
MID = 2047
MARGIN = 57  # ~5 deg per side


def make_bus():
    bus = FeetechMotorsBus(port=PORT, motors={MOTOR: Motor(MOTOR_ID, "sts3215", MotorNormMode.RANGE_M100_100)})
    bus.connect()
    return bus


def unwrap(vals):
    out = [vals[0]]
    for v in vals[1:]:
        d = (v - out[-1]) % RES
        if d > RES // 2:
            d -= RES
        out.append(out[-1] + d)
    return out


def record(seconds):
    bus = make_bus()
    homing = bus.read("Homing_Offset", MOTOR, normalize=False)
    bus.disable_torque(MOTOR)
    print(f"torque OFF on follower {MOTOR}. Recording {seconds:.0f} s...")
    log = []
    t_end = time.monotonic() + seconds
    last_print = 0.0
    while time.monotonic() < t_end:
        log.append((bus.read("Present_Position", MOTOR, normalize=False) + homing) % RES)
        if time.monotonic() - last_print > 0.5:
            last_print = time.monotonic()
            print(f"  {MOTOR}={log[-1]:4d}", flush=True)
        time.sleep(0.01)
    bus.disconnect(disable_torque=False)
    SAMPLES.write_text(json.dumps({"actual": log}))
    u = unwrap(log)
    print(f"{MOTOR}: {len(u)} samples, actual span {min(u)}..{max(u)} = {max(u) - min(u)} ticks"
          f" ({(max(u) - min(u)) * 360 / RES:.0f} deg)")


def apply(dry=False):
    u = unwrap(json.loads(SAMPLES.read_text())["actual"])
    lo, hi = min(u), max(u)
    if hi - lo >= 2 * RES:
        sys.exit(f"span {hi - lo} is two turns or more, single-turn encoder cannot hold it")
    homing = (round((lo + hi) / 2) - MID) % RES
    if homing > RES // 2:
        homing -= RES  # Homing_Offset is sign-magnitude, |value| <= 2047
    # A cable travel of about one turn or more: the 0/4095 seam sits at the cable limit and the
    # servo never crosses it in position mode, so the range is capped at a full turn minus MARGIN.
    calib = json.loads(CALIB.read_text())
    if MOTOR == "gripper":
        center = round((lo + hi) / 2)
        new = MotorCalibration(id=MOTOR_ID, drive_mode=0, homing_offset=homing,
                               range_min=lo - center + MID, range_max=hi - center + MID)
        print(f"old {calib[MOTOR]}  ->  homing {new.homing_offset}, range {new.range_min}..{new.range_max}"
              f" ({(hi - lo) * 360 / RES:.0f} deg of travel)")
    else:
        half = min((hi - lo) // 2, MID) - MARGIN
        new = MotorCalibration(id=MOTOR_ID, drive_mode=0, homing_offset=homing,
                               range_min=MID - half, range_max=MID + half)
        print(f"old {calib[MOTOR]}  ->  homing {new.homing_offset}, range {new.range_min}..{new.range_max}"
              f" (+-{half * 360 / RES:.0f} deg, cable limits at +-{(hi - lo) / 2 * 360 / RES:.1f} deg)")
    if dry:
        return
    if not BACKUP.exists():
        shutil.copy(CALIB, BACKUP)
        print("backup", BACKUP)
    bus = make_bus()
    bus.disable_torque(MOTOR)
    bus.write_calibration({MOTOR: new})
    check = {k: bus.read(k, MOTOR, normalize=False)
             for k in ("Homing_Offset", "Min_Position_Limit", "Max_Position_Limit", "Present_Position")}
    bus.disconnect(disable_torque=False)
    calib[MOTOR] = {"id": MOTOR_ID, "drive_mode": 0, "homing_offset": new.homing_offset,
                    "range_min": new.range_min, "range_max": new.range_max}
    CALIB.write_text(json.dumps(calib, indent=4))
    print("written", CALIB)
    print("read back:", check)


def leader(dry=False):
    """Set the leader wrist_roll Homing_Offset so its Present equals the follower's at the same pose.

    Both ranges then have midpoint ~2047, so DEGREES mode reads the same angle on both arms and the
    leader's 0/4095 seam sits at the follower's cable limit. Leader range stays 0..4095.
    """
    if MOTOR != "wrist_roll":
        sys.exit("leader alignment is for wrist_roll only")
    fol = make_bus()
    fol_present = fol.read("Present_Position", MOTOR, normalize=False)
    fol.disconnect(disable_torque=False)
    lead = FeetechMotorsBus(port=LEADER_PORT, motors={MOTOR: Motor(5, "sts3215", MotorNormMode.RANGE_M100_100)})
    lead.connect()
    lead_actual = (lead.read("Present_Position", MOTOR, normalize=False)
                   + lead.read("Homing_Offset", MOTOR, normalize=False)) % RES
    calib = json.loads(LEADER_CALIB.read_text())
    homing = (lead_actual - fol_present) % RES
    if homing > RES // 2:
        homing -= RES
    print(f"follower present {fol_present} ({(fol_present - MID) * 360 / RES:+.0f} deg), leader actual {lead_actual}")
    print(f"leader old {calib[MOTOR]}  ->  homing {homing}")
    if dry:
        lead.disconnect(disable_torque=False)
        return
    if not LEADER_BACKUP.exists():
        shutil.copy(LEADER_CALIB, LEADER_BACKUP)
        print("backup", LEADER_BACKUP)
    lead.disable_torque(MOTOR)
    lead.write("Homing_Offset", MOTOR, homing, normalize=False)
    print("read back leader present", lead.read("Present_Position", MOTOR, normalize=False))
    lead.disconnect(disable_torque=False)
    calib[MOTOR]["homing_offset"] = homing
    LEADER_CALIB.write_text(json.dumps(calib, indent=4))
    print("written", LEADER_CALIB)


def restore():
    old = json.loads(BACKUP.read_text())
    bus = make_bus()
    bus.disable_torque(MOTOR)
    bus.write_calibration({MOTOR: MotorCalibration(**old[MOTOR])})
    bus.disconnect(disable_torque=False)
    shutil.copy(BACKUP, CALIB)
    print("restored", CALIB, "from", BACKUP)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "record":
        secs = [a for a in sys.argv[2:] if not a.startswith("--")]
        record(float(secs[0]) if secs else 30.0)
    elif cmd == "apply":
        apply(dry="--dry" in sys.argv)
    elif cmd == "leader":
        leader(dry="--dry" in sys.argv)
    elif cmd == "restore":
        restore()
    else:
        sys.exit(__doc__)
