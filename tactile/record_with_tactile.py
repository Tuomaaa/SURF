"""lerobot-record with a FlexiTac tactile stream logged next to the dataset.

Usage (Ubuntu recording machine, lerobot 0.4.4 env). Same arguments as lerobot-record,
plus --tactile.port (default /dev/ttyACM0):

    python tactile/record_with_tactile.py --tactile.port=/dev/ttyACM0 \
        --robot.type=so101_follower ... --dataset.repo_id=thomas/inbox_v1 \
        --dataset.root=$HOME/surf/data/inbox_v1 ...

What it writes, in a sibling folder <dataset.root>_tactile/ (outside the dataset, so
LeRobotDataset.create() is not blocked by an existing folder):
  raw_<session>.bin     every tactile frame: float64 host time (time.monotonic) + uint32 seq
                        + 512 bytes (16 rows x 32 cols, uint8). Written as frames arrive.
  frames_<session>.csv  one line per dataset frame: episode_index, frame_index, t_obs
                        (time.monotonic right after robot.get_observation()).
Both use the same clock, so tactile/align_tactile.py can match them after recording.
Nothing changes inside the LeRobot dataset itself. Training ignores the tactile files.

With --display_data=true the tactile pad is also shown live in the lerobot rerun window
(display only, not saved): observation.tactile (r0-r11 x c0-c30, baseline-subtracted, hot colormap)
and observation.tactile_sum. Baseline = mean of the first 0.5 s of each episode (gripper open)
and of the first 0.5 s after start. --tactile.display_full_scale (default 60) = counts above
baseline shown as full white.

--tactile.lock_arm=true: the follower arm is held where it is at connect and only the gripper
follows the leader (M1 recordings); see lock_follower_arm(). --tactile.lock_grip_tol (default 15)
= how close (0..100) the leader gripper must come to the follower's before it starts following.
--tactile.lock_pose=FILE.json: lock at that saved pose instead of the pose at connect; refuses to
start if any arm joint is more than --tactile.lock_pose_tol (default 5) degrees away.

Dropout check: the pad has a preload (idle sum ~700 on 2026-12-05). If every frame sums below
--tactile.min_sum (default 100) for > 1 s, a readout wire has probably dropped out (seen on
2026-12-05: idle sum ~13, no response to presses) and a [tactile] WARNING is printed.
"""
import csv
import os
import struct
import sys
import threading
import time
from pathlib import Path

import numpy as np
import serial

FRAME_LEN = 512
DISPLAY_EVERY = 3  # log the tactile view on every 3rd loop (~10 Hz at 30 fps)
DISPLAY_ZOOM = 10
BASELINE_S = 0.5
HEADER = b"\xAA\x55"
REC = struct.Struct("<dI")  # host time, seq


def pop_arg(prefix, default):
    for i, a in enumerate(sys.argv):
        if a.startswith(prefix + "="):
            sys.argv.pop(i)
            return a.split("=", 1)[1]
    return default


def get_arg(prefix):
    for a in sys.argv:
        if a.startswith(prefix + "="):
            return a.split("=", 1)[1]
    return None


class TactileReader(threading.Thread):
    """Reads 0xAA 0x55 + 512 byte frames and appends them to a binary file."""

    def __init__(self, port, out_path):
        super().__init__(daemon=True)
        self.ser = serial.Serial(port, 2_000_000, timeout=0.05)
        self.out = open(out_path, "wb")
        self.stop_flag = threading.Event()
        self.seq = 0
        self.last_t = None
        self.latest = None  # last 512-byte frame, for the live display only
        self.last_alive_t = None  # last frame whose sum reached min_sum (dropout check)
        self.min_sum = 100

    def run(self):
        self.ser.reset_input_buffer()
        buf = bytearray()
        while not self.stop_flag.is_set():
            buf += self.ser.read(4096)
            while True:
                i = buf.find(HEADER)
                if i < 0 or len(buf) < i + 2 + FRAME_LEN:
                    break
                t = time.monotonic()
                self.out.write(REC.pack(t, self.seq))
                frame = bytes(buf[i + 2:i + 2 + FRAME_LEN])
                self.out.write(frame)
                self.latest = frame
                if sum(frame) >= self.min_sum:
                    self.last_alive_t = t
                self.seq += 1
                self.last_t = t
                del buf[:i + 2 + FRAME_LEN]
            if len(buf) > 100_000:
                del buf[:-2000]
        self.out.flush()
        self.out.close()
        self.ser.close()


class TactileDisplay:
    """Live tactile view in the lerobot rerun window. Display only; nothing is saved."""

    def __init__(self, reader, full_scale):
        import rerun as rr

        self.rr = rr
        self.reader = reader
        self.full_scale = full_scale
        self.n = 0
        self.base = None
        self.acc = []
        self.until = time.monotonic() + BASELINE_S

    def new_episode(self):
        self.acc = []
        self.until = time.monotonic() + BASELINE_S

    def log(self):
        rr = self.rr
        f = self.reader.latest
        if f is None:
            return
        a = np.frombuffer(f, np.uint8).reshape(16, 32)[:12, :31].astype(np.float32)
        if time.monotonic() < self.until:
            self.acc.append(a)
            self.base = np.mean(self.acc, axis=0)
        self.n += 1
        if self.base is None or self.n % DISPLAY_EVERY:
            return
        d = np.clip(a - self.base, 0, None)
        v = np.clip(d / self.full_scale, 0, 1)
        rgb = np.stack([np.clip(3 * v, 0, 1), np.clip(3 * v - 1, 0, 1), np.clip(3 * v - 2, 0, 1)], axis=-1)
        img = (rgb * 255).astype(np.uint8).repeat(DISPLAY_ZOOM, 0).repeat(DISPLAY_ZOOM, 1)
        rr.log("observation.tactile", rr.Image(img))
        rr.log("observation.tactile_sum", rr.Scalars(float(d.sum())))


def patch_follower_disconnect():
    """Turn torque off without raising on status errors, then disconnect.

    A gripper still squeezing an object at the end reports "Overload error" in every status packet;
    lerobot's disable_torque raises on it and the process aborts (seen 2026-12-06). Writes ignore the
    error byte here, so torque still goes off and the cameras still close.
    """
    from lerobot.robots.so_follower.so_follower import SOFollower

    def disconnect(self):
        if self.config.disable_torque_on_disconnect:
            for m, motor in self.bus.motors.items():
                addr, n = self.bus.model_ctrl_table[motor.model]["Torque_Enable"]
                for _ in range(3):
                    self.bus._write(addr, n, motor.id, 0, raise_on_error=False)
        self.bus.disconnect(disable_torque=False)
        for cam in self.cameras.values():
            cam.disconnect()

    SOFollower.disconnect = disconnect


def lock_follower_arm(grip_tol, pose_file=None, pose_tol=5.0):
    """Hold the follower arm still; only the gripper follows the leader.

    Before lerobot enables torque, Goal_Position is set to Present_Position, so nothing moves when
    torque comes on. The arm joints of every action are replaced by the lock pose (the dataset action
    is what was actually sent). Lock pose = pose_file (json of "<joint>.pos" in degrees) if given,
    else the pose at connect. With pose_file, if any arm joint is more than pose_tol degrees away
    from it, torque is not enabled and the script stops (move the arm by hand and restart).
    The gripper follows the leader only once the leader gripper is within grip_tol (0..100 units)
    of the follower gripper, so it never jumps at start.
    """
    import json

    saved = json.loads(Path(pose_file).read_text()) if pose_file else None
    from lerobot.robots.so_follower.so_follower import SOFollower
    from lerobot.teleoperators.so_leader.so_leader import SOLeader

    lock = {}
    orig_configure = SOFollower.configure

    def configure(self):
        self.bus.disable_torque()
        if saved is not None:
            now = self.bus.sync_read("Present_Position")
            off = {m: now[m] - saved[f"{m}.pos"] for m in now if m != "gripper"}
            bad = {m: round(d, 1) for m, d in off.items() if abs(d) > pose_tol}
            if bad:
                raise SystemExit(f"[lock] follower is too far from {pose_file} (deg, now - saved): {bad}."
                                 f" Move it by hand to within {pose_tol} deg and restart. Torque was not enabled.")
        raw = self.bus.sync_read("Present_Position", normalize=False)
        self.bus.sync_write("Goal_Position", raw, normalize=False)
        orig_configure(self)
        pos = self.bus.sync_read("Present_Position")
        lock.update({f"{m}.pos": v for m, v in pos.items()})
        if saved is not None:
            lock.update({k: v for k, v in saved.items() if k != "gripper.pos"})
        print("[lock] follower arm held at " + ", ".join(f"{k[:-4]} {v:.1f}" for k, v in lock.items()), flush=True)

    SOFollower.configure = configure
    orig_get_action = SOLeader.get_action
    state = {"follow": False, "last_print": 0.0}

    def get_action(self):
        action = orig_get_action(self)
        if not lock:
            return action
        grip = action["gripper.pos"]
        if not state["follow"]:
            if abs(grip - lock["gripper.pos"]) <= grip_tol:
                state["follow"] = True
                print("[lock] gripper now follows the leader", flush=True)
            elif time.monotonic() - state["last_print"] > 2:
                state["last_print"] = time.monotonic()
                print(f"[lock] move the leader gripper to {lock['gripper.pos']:.0f} (now {grip:.0f}),"
                      f" the follower gripper waits until they are within {grip_tol:.0f}", flush=True)
        out = dict(lock)
        if state["follow"]:
            out["gripper.pos"] = grip
        return out

    SOLeader.get_action = get_action


def main():
    port = pop_arg("--tactile.port", "/dev/ttyACM0")
    full_scale = float(pop_arg("--tactile.display_full_scale", "60"))
    min_sum = int(pop_arg("--tactile.min_sum", "100"))
    lock_arm = pop_arg("--tactile.lock_arm", "false").lower() in ("true", "1")
    grip_tol = float(pop_arg("--tactile.lock_grip_tol", "15"))
    lock_pose = pop_arg("--tactile.lock_pose", None)
    lock_pose_tol = float(pop_arg("--tactile.lock_pose_tol", "5"))
    display = (get_arg("--display_data") or "").lower() in ("true", "1")
    root = get_arg("--dataset.root")
    repo = get_arg("--dataset.repo_id")
    if root is None:
        if repo is None:
            sys.exit("need --dataset.root or --dataset.repo_id")
        root = str(Path.home() / ".cache/huggingface/lerobot" / repo)
    side = Path(os.path.expanduser(root.rstrip("/")) + "_tactile")
    side.mkdir(parents=True, exist_ok=True)
    session = time.strftime("%Y%m%d_%H%M%S")

    reader = TactileReader(port, side / f"raw_{session}.bin")
    reader.min_sum = min_sum
    reader.start()
    time.sleep(0.5)
    if reader.seq == 0:
        print(f"[tactile] WARNING: no frames from {port} after 0.5 s", flush=True)
    elif reader.last_alive_t is None:
        print(f"[tactile] WARNING: pad reads ~0 (sum < {min_sum}) at start: readout wire dropout?", flush=True)
    else:
        print(f"[tactile] {port} ok, {reader.seq} frames in 0.5 s -> {side}", flush=True)

    import lerobot.scripts.lerobot_record as rec
    from lerobot.datasets.lerobot_dataset import LeRobotDataset
    from lerobot.utils.constants import OBS_STR

    state = {"t_obs": None}
    log_f = open(side / f"frames_{session}.csv", "w", newline="")
    log = csv.writer(log_f)
    log.writerow(["episode_index", "frame_index", "t_obs", "tactile_seq"])

    orig_build = rec.build_dataset_frame

    def build_dataset_frame(features, values, prefix):
        if prefix == OBS_STR:
            state["t_obs"] = time.monotonic()
        return orig_build(features, values, prefix)

    rec.build_dataset_frame = build_dataset_frame

    patch_follower_disconnect()
    if lock_arm:
        lock_follower_arm(grip_tol, lock_pose, lock_pose_tol)

    orig_add = LeRobotDataset.add_frame

    viz = TactileDisplay(reader, full_scale) if display else None
    if viz is not None:
        # log_rerun_data runs every loop (episodes and resets) after lerobot has initialised rerun
        orig_log = rec.log_rerun_data

        def log_rerun_data(*args, **kwargs):
            orig_log(*args, **kwargs)
            viz.log()

        rec.log_rerun_data = log_rerun_data

    def add_frame(self, frame):
        ep = self.episode_buffer["episode_index"] if self.episode_buffer is not None else -1
        idx = self.episode_buffer["size"] if self.episode_buffer is not None else -1
        if idx == 0 and viz is not None:
            viz.new_episode()
        orig_add(self, frame)
        log.writerow([ep, idx, f"{state['t_obs']:.6f}", reader.seq])
        if idx % 30 == 0:
            log_f.flush()
            age = None if reader.last_t is None else time.monotonic() - reader.last_t
            if age is None or age > 0.2:
                print(f"[tactile] WARNING: last tactile frame is {age} s old", flush=True)
            dead = None if reader.last_alive_t is None else time.monotonic() - reader.last_alive_t
            if dead is None or dead > 1.0:
                print(f"[tactile] WARNING: pad reads ~0 (sum < {reader.min_sum}) for {dead} s:"
                      " readout wire dropout? re-record this episode", flush=True)

    LeRobotDataset.add_frame = add_frame

    try:
        rec.main()
    finally:
        reader.stop_flag.set()
        reader.join(timeout=2)
        log_f.close()
        print(f"[tactile] wrote {reader.seq} tactile frames and the frame log to {side}", flush=True)


if __name__ == "__main__":
    main()
