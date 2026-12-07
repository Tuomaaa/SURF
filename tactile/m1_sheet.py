"""Contact sheets of M1 video frames, for labeling without the interactive window (e.g. by an agent).

Usage:
    python tactile/m1_sheet.py info DS                      list episodes and frame counts
    python tactile/m1_sheet.py sheet DS EP S:E[:STEP] [--crop x0,y0,x1,y1] [--cols 6] [--tile 320] [--out PATH]
DS is a dataset dir (e.g. data/m1/grasp_solder_1206_2119). Frames S..E inclusive, every STEP (default 1).
Each tile is labeled with its frame index (same index as in the labels csv). Default output:
data/m1_sheets/<dataset>_ep<EP>_<S>-<E>_s<STEP>.jpg. Only video is shown: no tactile or gripper data.
"""
import argparse
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from label_m1 import decode_episode, load_episodes  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["info", "sheet"])
    ap.add_argument("ds")
    ap.add_argument("ep", nargs="?", type=int)
    ap.add_argument("range", nargs="?")
    ap.add_argument("--crop")
    ap.add_argument("--cols", type=int, default=6)
    ap.add_argument("--tile", type=int, default=320, help="tile width in pixels")
    ap.add_argument("--out")
    a = ap.parse_args()
    eps = load_episodes(a.ds)
    name = os.path.basename(os.path.normpath(a.ds))
    if a.cmd == "info":
        for e in eps:
            print(f"{name} ep {e['ep']}: {e['length']} frames ({e['length'] / 30:.1f} s at 30 fps)")
        return
    e = next(x for x in eps if x["ep"] == a.ep)
    frames = decode_episode(e)
    parts = [int(p) for p in a.range.split(":")]
    s, t = parts[0], min(parts[1], len(frames) - 1)
    step = parts[2] if len(parts) > 2 else 1
    idx = list(range(max(s, 0), t + 1, step))
    if not idx:
        sys.exit("empty frame range")
    tiles = []
    for k in idx:
        img = cv2.imdecode(frames[k], cv2.IMREAD_COLOR)
        if a.crop:
            x0, y0, x1, y1 = [int(v) for v in a.crop.split(",")]
            img = img[y0:y1, x0:x1]
        h = int(img.shape[0] * a.tile / img.shape[1])
        img = cv2.resize(img, (a.tile, h), interpolation=cv2.INTER_AREA)
        cv2.rectangle(img, (0, 0), (70, 22), (0, 0, 0), -1)
        cv2.putText(img, str(k), (4, 17), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        tiles.append(img)
    while len(tiles) % a.cols:
        tiles.append(np.zeros_like(tiles[0]))
    rows = [np.hstack(tiles[i:i + a.cols]) for i in range(0, len(tiles), a.cols)]
    sheet = np.vstack(rows)
    out = a.out or os.path.join("data", "m1_sheets", f"{name}_ep{a.ep}_{s}-{t}_s{step}.jpg")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    cv2.imwrite(out, sheet, [cv2.IMWRITE_JPEG_QUALITY, 90])
    print(f"{out}  ({len(idx)} frames, {e['length']} in episode)")


if __name__ == "__main__":
    main()
