"""Label contact ground truth for M1 from the front (C270) video.

Usage:
    python tactile/label_m1.py data/m1/grasp_solder_1206_2119 [more dataset dirs ...]
    python tactile/label_m1.py --check data/m1/*/          (no window: decode every episode, compare frame counts)
Options: --out DIR (default experiments/m1/labels), --start N (episode to open first in the first dataset).

The window shows ONLY the video. Tactile and gripper signals are hidden on purpose: they are inputs
of the methods under test, so the labels must not depend on them.

Label intervals, not instants (frames inside an interval are don't-care in scoring):
    onset   t_a = last frame with clearly NO object-pad contact, t_b = first frame clearly IN contact
    release t_a = last frame clearly in contact (gripper still closed), t_b = first frame object clearly off the pad
"Contact" = the object is pressed against the pad (fixed jaw) with force: clamped by the jaw, or pushed
by the hand. Resting or brushing during placement is not contact. A trial can have several onset/release events (tap trials too).

Keys:
    d / a      next / previous frame          D / A    +10 / -10 frames
    space      play / pause                   g / G    first / last frame
    1 / 2      onset t_a / onset t_b          3 / 4    release t_a / release t_b
    u          undo the last mark             c        clear this episode's labels
    x          toggle "exclude" for this episode (bad trial)
    n / p      next / previous episode (saves) q        save and quit
    left click set zoom center                z        toggle 2x zoom
Labels are saved after every change to <out>/<dataset name>.csv:
    episode_index, event, t_a_frame, t_b_frame, note
Re-running the tool on the same dataset loads the saved labels.
"""
import argparse
import csv
import glob
import os
import sys

import av
import cv2
import numpy as np
import pandas as pd

VIDEO_KEY = "observation.images.front"
FIELDS = ["episode_index", "event", "t_a_frame", "t_b_frame", "note"]


def load_episodes(ds):
    files = sorted(glob.glob(os.path.join(ds, "meta", "episodes", "*", "*.parquet")))
    columns = ["episode_index", "length"] + [
        f"videos/{VIDEO_KEY}/{field}"
        for field in ("chunk_index", "file_index", "from_timestamp", "to_timestamp")
    ]
    eps = pd.concat([pd.read_parquet(f, columns=columns) for f in files]).sort_values("episode_index")
    out = []
    for _, r in eps.iterrows():
        chunk = int(r[f"videos/{VIDEO_KEY}/chunk_index"])
        fidx = int(r[f"videos/{VIDEO_KEY}/file_index"])
        out.append(dict(
            ep=int(r["episode_index"]), length=int(r["length"]),
            video=os.path.join(ds, "videos", VIDEO_KEY, f"chunk-{chunk:03d}", f"file-{fidx:03d}.mp4"),
            t0=float(r[f"videos/{VIDEO_KEY}/from_timestamp"]),
            t1=float(r[f"videos/{VIDEO_KEY}/to_timestamp"]),
        ))
    return out


def decode_episode(e, fps=30.0, jpeg=True):
    """Return the episode's frames (JPEG bytes, or a count when jpeg=False)."""
    frames = []
    with av.open(e["video"]) as c:
        s = c.streams.video[0]
        c.seek(int(max(e["t0"] - 1.0, 0) / s.time_base), stream=s, backward=True)
        for f in c.decode(s):
            t = float(f.pts * s.time_base)
            if t < e["t0"] - 0.5 / fps:
                continue
            if t >= e["t1"] - 0.5 / fps or len(frames) >= e["length"]:
                break
            if jpeg:
                ok, b = cv2.imencode(".jpg", f.to_ndarray(format="bgr24"), [cv2.IMWRITE_JPEG_QUALITY, 92])
                frames.append(b)
            else:
                frames.append(None)
    return frames


def load_labels(path):
    labels = {}
    if os.path.exists(path):
        with open(path, newline="", encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                ev = dict(event=r["event"], note=r["note"],
                          t_a=int(r["t_a_frame"]) if r["t_a_frame"] != "" else None,
                          t_b=int(r["t_b_frame"]) if r["t_b_frame"] != "" else None)
                labels.setdefault(int(r["episode_index"]), []).append(ev)
    return labels


def save_labels(path, labels):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(FIELDS)
        for ep in sorted(labels):
            for ev in labels[ep]:
                w.writerow([ep, ev["event"], "" if ev["t_a"] is None else ev["t_a"],
                            "" if ev["t_b"] is None else ev["t_b"], ev["note"]])
    os.replace(tmp, path)


def check(datasets):
    bad = 0
    for ds in datasets:
        for e in load_episodes(ds):
            n = len(decode_episode(e, jpeg=False))
            flag = "" if n == e["length"] else "  <-- MISMATCH"
            bad += bool(flag)
            print(f"{os.path.basename(os.path.normpath(ds))} ep {e['ep']}: video {n} / data {e['length']}{flag}")
    print("all frame counts match" if not bad else f"{bad} episode(s) mismatch")


class Labeler:
    def __init__(self, datasets, out, start):
        self.items = []  # (dataset dir, episode dict)
        for ds in datasets:
            for e in load_episodes(ds):
                self.items.append((ds, e))
        self.out = out
        self.i = next((k for k, (ds, e) in enumerate(self.items)
                       if ds == datasets[0] and e["ep"] == start), 0)
        self.labels = {}  # dataset -> {ep: [events]}
        self.zoom, self.center = False, None
        self.history = []

    def path(self, ds):
        return os.path.join(self.out, os.path.basename(os.path.normpath(ds)) + ".csv")

    def ep_labels(self):
        ds, e = self.items[self.i]
        if ds not in self.labels:
            self.labels[ds] = load_labels(self.path(ds))
        return self.labels[ds].setdefault(e["ep"], [])

    def save(self):
        ds, _ = self.items[self.i]
        lab = {k: v for k, v in self.labels.get(ds, {}).items() if v}
        save_labels(self.path(ds), lab)

    def mark(self, event, which, k):
        evs = self.ep_labels()
        if which == "t_a":
            evs.append(dict(event=event, t_a=k, t_b=None, note=""))
        else:
            open_ev = [ev for ev in evs if ev["event"] == event and ev["t_b"] is None]
            if open_ev:
                open_ev[-1]["t_b"] = k
            else:
                evs.append(dict(event=event, t_a=None, t_b=k, note=""))
        self.history.append(self.i)
        self.save()

    def undo(self):
        real = [ev for ev in self.ep_labels() if ev["event"] != "exclude"]
        if not real:
            return
        last = real[-1]
        if last["t_b"] is not None and last["t_a"] is not None:
            last["t_b"] = None
        else:
            self.ep_labels().remove(last)
        self.save()

    def toggle_exclude(self):
        evs = self.ep_labels()
        ex = [ev for ev in evs if ev["event"] == "exclude"]
        if ex:
            evs.remove(ex[0])
        else:
            evs.append(dict(event="exclude", t_a=None, t_b=None, note="bad trial"))
        self.save()

    def render(self, img, k, n):
        h, w = img.shape[:2]
        if self.zoom:
            cx, cy = self.center or (w // 2, h // 2)
            x0 = int(np.clip(cx - w // 4, 0, w // 2))
            y0 = int(np.clip(cy - h // 4, 0, h // 2))
            img = cv2.resize(img[y0:y0 + h // 2, x0:x0 + w // 2], (w, h), interpolation=cv2.INTER_NEAREST)
        ds, e = self.items[self.i]
        evs = self.ep_labels()
        txt = (f"{os.path.basename(os.path.normpath(ds))}  ep {e['ep']}  "
               f"[{self.i + 1}/{len(self.items)}]  frame {k}/{n - 1}" + ("  ZOOM" if self.zoom else ""))
        cv2.rectangle(img, (0, 0), (w, 34), (0, 0, 0), -1)
        cv2.putText(img, txt, (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        y = 60
        for ev in evs:
            s = f"{ev['event']}: t_a={ev['t_a']} t_b={ev['t_b']} {ev['note']}"
            col = (0, 200, 255) if ev["event"] == "onset" else (255, 160, 0) if ev["event"] == "release" else (0, 0, 255)
            cv2.putText(img, s, (8, y), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 4)
            cv2.putText(img, s, (8, y), cv2.FONT_HERSHEY_SIMPLEX, 0.6, col, 2)
            y += 26
        # timeline: grey bar, onset intervals orange, release intervals blue, cursor white
        bar_y = h - 18
        cv2.rectangle(img, (0, bar_y), (w, h), (60, 60, 60), -1)
        xs = lambda f: int(f / max(n - 1, 1) * (w - 1))
        for ev in evs:
            col = (0, 200, 255) if ev["event"] == "onset" else (255, 160, 0)
            a = ev["t_a"] if ev["t_a"] is not None else ev["t_b"]
            b = ev["t_b"] if ev["t_b"] is not None else ev["t_a"]
            if a is not None:
                cv2.rectangle(img, (xs(a), bar_y), (max(xs(b), xs(a) + 2), h), col, -1)
        cv2.line(img, (xs(k), bar_y - 6), (xs(k), h), (255, 255, 255), 2)
        return img

    def run(self):
        win = "label_m1"
        cv2.namedWindow(win, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(win, 1280, 720)

        def on_mouse(event, x, y, flags, param):
            if event == cv2.EVENT_LBUTTONDOWN and not self.zoom:
                self.center = (x, y)

        cv2.setMouseCallback(win, on_mouse)
        loaded = None
        frames, k, playing = [], 0, False
        while True:
            if loaded != self.i:
                ds, e = self.items[self.i]
                print(f"loading {ds} ep {e['ep']} ...", flush=True)
                frames = decode_episode(e)
                if len(frames) != e["length"]:
                    # Seen on 4 of 131 episodes (12-06 data): the encoder dropped the LAST frame;
                    # frames 0..n-1 still match data frames 0..n-1.
                    print(f"  note: video has {len(frames)} frames, data has {e['length']}", flush=True)
                loaded, k = self.i, 0
            n = len(frames)
            img = cv2.imdecode(frames[k], cv2.IMREAD_COLOR)
            cv2.imshow(win, self.render(img, k, n))
            key = cv2.waitKey(66 if playing else 0) & 0xFF
            if playing and key == 255:
                k = min(k + 1, n - 1)
                playing = k < n - 1
                continue
            ch = chr(key) if key < 128 else ""
            if ch == "q" or cv2.getWindowProperty(win, cv2.WND_PROP_VISIBLE) < 1:
                break
            elif ch == " ":
                playing = not playing
            elif ch == "d":
                k = min(k + 1, n - 1)
            elif ch == "a":
                k = max(k - 1, 0)
            elif ch == "D":
                k = min(k + 10, n - 1)
            elif ch == "A":
                k = max(k - 10, 0)
            elif ch == "g":
                k = 0
            elif ch == "G":
                k = n - 1
            elif ch == "1":
                self.mark("onset", "t_a", k)
            elif ch == "2":
                self.mark("onset", "t_b", k)
            elif ch == "3":
                self.mark("release", "t_a", k)
            elif ch == "4":
                self.mark("release", "t_b", k)
            elif ch == "u":
                self.undo()
            elif ch == "c":
                self.ep_labels().clear()
                self.save()
            elif ch == "x":
                self.toggle_exclude()
            elif ch == "z":
                self.zoom = not self.zoom
            elif ch == "n" and self.i < len(self.items) - 1:
                self.save()
                self.i += 1
                playing = False
            elif ch == "p" and self.i > 0:
                self.save()
                self.i -= 1
                playing = False
        self.save()
        cv2.destroyAllWindows()
        self.report()

    def report(self):
        for ds in dict.fromkeys(d for d, _ in self.items):
            lab = load_labels(self.path(ds))
            eps = [e["ep"] for d, e in self.items if d == ds]
            for ep in eps:
                evs = lab.get(ep, [])
                bad = [ev for ev in evs if ev["event"] in ("onset", "release")
                       and (ev["t_a"] is None or ev["t_b"] is None or ev["t_a"] > ev["t_b"])]
                if not evs:
                    print(f"{os.path.basename(os.path.normpath(ds))} ep {ep}: no labels")
                elif bad:
                    print(f"{os.path.basename(os.path.normpath(ds))} ep {ep}: incomplete or reversed interval")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("datasets", nargs="+")
    ap.add_argument("--out", default=os.path.join("experiments", "m1", "labels"))
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    ds = [d for d in a.datasets if os.path.isdir(os.path.join(d, "meta"))]
    if not ds:
        sys.exit("no LeRobot dataset dirs given")
    if a.check:
        check(ds)
    else:
        Labeler(ds, a.out, a.start).run()


if __name__ == "__main__":
    main()
