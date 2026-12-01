"""Match logged tactile frames to LeRobot dataset frames.

Usage: python tactile/align_tactile.py <dataset_root> [--offset_ms X]
  Reads <dataset_root>_tactile/raw_*.bin and frames_*.csv (from record_with_tactile.py).
  For each dataset frame, takes the latest tactile frame with t <= t_obs + offset
  (causal: the same frame an online filter would have seen).
  --offset_ms: shift the tactile clock against the camera. Measure it once with a tap test
  (see HANDOFF) and pass it here. Default 0.
Writes <dataset_root>_tactile/episode_XXXXXX.npz with:
  tactile   (T, 16, 32) uint8, aligned to dataset frame_index 0..T-1
  t_obs     (T,) host time of each dataset frame
  t_tactile (T,) host time of the tactile frame used
  raw_t, raw  every tactile frame of that episode (full rate), for M1 and slip clips
If an episode was re-recorded, only the last run of that episode index is kept.
Prints the tactile rate and the alignment lag per episode.
"""
import argparse
import csv
import glob
import os
from collections import defaultdict

import numpy as np

REC_DT = np.dtype([("t", "<f8"), ("seq", "<u4"), ("frame", "u1", (512,))])


def load_raw(side):
    parts = [np.fromfile(p, dtype=REC_DT) for p in sorted(glob.glob(os.path.join(side, "raw_*.bin")))]
    parts = [p for p in parts if len(p)]
    if not parts:
        raise SystemExit(f"no raw_*.bin in {side}")
    raw = np.concatenate(parts)
    raw = raw[np.argsort(raw["t"], kind="stable")]
    return raw["t"], raw["frame"].reshape(-1, 16, 32)


def load_frames(side):
    runs = defaultdict(list)  # episode -> list of runs, each a list of (frame, t)
    for p in sorted(glob.glob(os.path.join(side, "frames_*.csv"))):
        with open(p) as f:
            for row in csv.DictReader(f):
                ep, idx, t = int(row["episode_index"]), int(row["frame_index"]), float(row["t_obs"])
                if idx == 0 or not runs[ep]:
                    runs[ep].append([])
                runs[ep][-1].append((idx, t))
    return {ep: r[-1] for ep, r in runs.items()}  # keep the last run (re-record)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("--offset_ms", type=float, default=0.0)
    a = ap.parse_args()
    side = a.root.rstrip("/\\") + "_tactile"
    rt, rf = load_raw(side)
    eps = load_frames(side)
    dt = np.diff(rt)
    print(f"tactile: {len(rt)} frames, {1 / np.median(dt):.1f} Hz median, max gap {dt.max() * 1000:.0f} ms")
    for ep in sorted(eps):
        run = eps[ep]
        idx = np.array([r[0] for r in run])
        t_obs = np.array([r[1] for r in run])
        if not np.array_equal(idx, np.arange(len(idx))):
            print(f"episode {ep}: frame_index not 0..T-1, skipped")
            continue
        q = t_obs + a.offset_ms / 1000
        j = np.searchsorted(rt, q, side="right") - 1
        bad = j < 0
        j = np.clip(j, 0, len(rt) - 1)
        lag = (q - rt[j]) * 1000
        lo = np.searchsorted(rt, t_obs[0] - 1.0)
        hi = np.searchsorted(rt, t_obs[-1] + 1.0)
        np.savez_compressed(
            os.path.join(side, f"episode_{ep:06d}.npz"),
            tactile=rf[j], t_obs=t_obs, t_tactile=rt[j], raw_t=rt[lo:hi], raw=rf[lo:hi],
            offset_ms=a.offset_ms,
        )
        print(f"episode {ep}: {len(idx)} frames, lag median {np.median(lag):.1f} ms, "
              f"max {lag.max():.1f} ms, no tactile yet: {int(bad.sum())}")


if __name__ == "__main__":
    main()
