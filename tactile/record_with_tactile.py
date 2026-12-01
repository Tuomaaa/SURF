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
"""
import csv
import os
import struct
import sys
import threading
import time
from pathlib import Path

import serial

FRAME_LEN = 512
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
                self.out.write(buf[i + 2:i + 2 + FRAME_LEN])
                self.seq += 1
                self.last_t = t
                del buf[:i + 2 + FRAME_LEN]
            if len(buf) > 100_000:
                del buf[:-2000]
        self.out.flush()
        self.out.close()
        self.ser.close()


def main():
    port = pop_arg("--tactile.port", "/dev/ttyACM0")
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
    reader.start()
    time.sleep(0.5)
    if reader.seq == 0:
        print(f"[tactile] WARNING: no frames from {port} after 0.5 s", flush=True)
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

    orig_add = LeRobotDataset.add_frame

    def add_frame(self, frame):
        ep = self.episode_buffer["episode_index"] if self.episode_buffer is not None else -1
        idx = self.episode_buffer["size"] if self.episode_buffer is not None else -1
        orig_add(self, frame)
        log.writerow([ep, idx, f"{state['t_obs']:.6f}", reader.seq])
        if idx % 30 == 0:
            log_f.flush()
            age = None if reader.last_t is None else time.monotonic() - reader.last_t
            if age is None or age > 0.2:
                print(f"[tactile] WARNING: last tactile frame is {age} s old", flush=True)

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
