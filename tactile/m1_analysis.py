"""M1 offline contact-detection benchmark.

Methods. All are causal and run over the continuous tactile stream of each dataset (one recording):
  A      TacVLA-style count rule: contact if the number of taxels with raw value > tau is more than m.
         No baseline, no hysteresis.
  B      Improved threshold: S = pad sum, slow baseline b (EMA, frozen while on), Schmitt trigger on
         S - b, OR gripper position error e = state - action > e_thr.
         Stuck recovery (each fitted, can be off): while on, gripper open and S stable for stable_s seconds
         -> re-baseline, off; and gripper opening through O_OPEN -> re-baseline, off.
  C_tac  2-state Bayes filter (HMM forward pass), p_t = P(contact | observations up to t).
         Observation: S - b only. Baseline frozen while p_t >= 0.5.
  C      Same filter with tactile AND gripper: likelihood = h(S - b) * h(e).
  C_eo   Like C with h(e, o), o = gripper opening. o mostly encodes object width, so it does not
         transfer to an unseen object (solder, the widest, fails under leave-one-object-out).
         Histogram likelihoods (naive Bayes over the two groups), fitted on the training folds.
         Transition rates from the training labels.
Main result: no per-episode reset. Ablation "reset": B, C_tac and C set the baseline to the mean of the
first 1 s of every episode (this uses 1 s of future data, so it is an oracle).

Ground truth: interval labels from the video (tactile/label_m1.py or the labeling agent). Times are
frame t_obs + offset (camera to tactile clock). The offset comes from the tap datasets, or --offset_ms.
Split: leave one object out (7 folds). Negative episodes (empty, jawblock) are split round-robin over
the folds. All parameters are fitted on the training folds only. Tap datasets give the offset only.

Usage:
  python tactile/m1_analysis.py                    labels from experiments/m1/labels
  python tactile/m1_analysis.py --fake-labels      smoke test: labels made from the tactile signal
  python tactile/m1_analysis.py --plot grasp_solder_1206_2119:0 [--plot ...]
Outputs (--out, default experiments/m1/results): summary.csv, per_object.csv, releases.csv,
params.json, plots.
"""
import argparse
import csv
import glob
import json
import os
import sys

import numpy as np
import pandas as pd
from numba import njit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from label_m1 import load_labels  # noqa: E402

REC = np.dtype([("t", "<f8"), ("seq", "<u4"), ("f", "u1", 512)])
OBJECTS = ["solder", "sauce", "paper", "mcu", "chess_up", "dice", "chess_flat"]
NEG = ("empty", "jawblock")
EXCLUDE = ("grasp_test_", "grasp_solder_1206_2117", "grasp_mcu_1206_2139")
NFOLD = len(OBJECTS)

TAUS = [10, 15, 20, 30, 40, 60, 80, 100, 130, 160]
MS = [0, 1, 2, 3, 5, 8, 12, 20, 30, 50]
B_TB = [2.0, 5.0, 15.0, 60.0, np.inf]
B_HON = [20, 40, 60, 100, 150, 250, 400]
B_RATIO = [0.3, 0.6, 1.0]
B_ETHR = [5.0, 10.0, 15.0, np.inf]
B_STABLE = [1.0, 2.0, 4.0, np.inf]  # re-baseline after S is stable this long with the gripper open (inf = off)
B_STAB_TOL = [30.0]
B_OPENREL = [False, True]  # gripper opening through O_OPEN -> re-baseline and off           # "stable" = S within this many counts of where it settled
O_OPEN = 40.0                       # gripper state above this = open (closed on an object: about 16-27)
MIN_SEG_S = 0.1                     # FP segments shorter than this are not counted (debounce)
C_TB = [5.0, 15.0, 60.0]
C_RATE = [1.0, 5.0, 25.0, 50.0, 100.0]
C_W = [0.1, 0.2, 0.3, 0.6, 1.0]
C_STRICT_P = 0.1  # *_strict variants: baseline updates only if p < this AND the gripper is open
P0 = 0.01


# ---------------------------------------------------------------- data

def load_dataset(path):
    name = os.path.basename(os.path.normpath(path))
    task = pd.read_parquet(os.path.join(path, "meta", "tasks.parquet")).index[0]
    kv = dict(x.split("=", 1) for x in task.split()[1:])
    side = os.path.normpath(path) + "_tactile"
    raw = np.concatenate([np.fromfile(f, REC) for f in sorted(glob.glob(os.path.join(side, "raw_*.bin")))])
    raw = raw[np.argsort(raw["t"], kind="stable")]
    fr = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(os.path.join(side, "frames_*.csv")))])
    dat = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(os.path.join(path, "data", "*", "*.parquet")))])
    dat["gs"] = dat["observation.state"].map(lambda v: float(v[-1]))
    dat["ga"] = dat["action"].map(lambda v: float(v[-1]))
    fr = fr.merge(dat[["episode_index", "frame_index", "gs", "ga"]], on=["episode_index", "frame_index"])
    fr = fr.sort_values("t_obs").reset_index(drop=True)
    t = raw["t"].copy()
    X = raw["f"].reshape(-1, 16, 32)[:, :12, :31]
    S = X.sum((1, 2), dtype=np.int64).astype(float)
    k = np.clip(np.searchsorted(fr.t_obs.values, t, "right") - 1, 0, len(fr) - 1)
    gs, ga = fr.gs.values[k], fr.ga.values[k]
    eps = {}
    for ep, g in fr.groupby("episode_index"):
        g = g.sort_values("frame_index")
        ft = np.full(int(g.frame_index.max()) + 1, np.nan)
        ft[g.frame_index.values] = g.t_obs.values
        ft = pd.Series(ft).ffill().bfill().values  # a missing frame takes its neighbour's time
        eps[int(ep)] = ft
    b0 = float(np.median(S[t < t[0] + 1.0]))
    return dict(name=name, typ=kv["type"], obj=kv["object"], t=t, X=X, S=S, e=gs - ga, o=gs, eps=eps, b0=b0)


def episode_truth(rows, ft, d, tt):
    """GT (1, 0, nan = don't care) at tactile times tt for one episode, plus the event list."""
    T0, T1 = ft[0] + d, ft[-1] + d

    def tf(fi):
        return ft[min(int(fi), len(ft) - 1)] + d

    gt = np.zeros(len(tt))
    evs = sorted(rows, key=lambda r: r["t_a"] if r["t_a"] is not None else (r["t_b"] or 0))
    onsets, releases, spans = [], [], []
    on_since = None
    for r in evs:
        a = tf(r["t_a"]) if r["t_a"] is not None else T0 - 1
        b = tf(r["t_b"]) if r["t_b"] is not None else T1 + 1
        if r["event"] == "onset":
            gt[(tt > a) & (tt < b)] = np.nan
            onsets.append([a, b, T1])  # [t_a, t_b, end of this contact]
            on_since = b
        elif r["event"] == "release":
            start = on_since if on_since is not None else T0 - 1
            gt[(tt >= start) & (tt <= a)] = 1
            gt[(tt > a) & (tt < b)] = np.nan
            releases.append((a, b if r["t_b"] is not None else None))
            spans.append((start, a))
            if on_since is not None:
                onsets[-1][2] = a
            on_since = None
    if on_since is not None:
        gt[tt >= on_since] = 1
        spans.append((on_since, T1))
    return gt, onsets, releases, spans


def estimate_offset(dsets, labels):
    """Camera -> tactile clock offset d (s) from tap onsets: tactile rise time minus video interval."""
    lo, hi = [], []
    for D in dsets:
        lab = labels.get(D["name"], {})
        t, S = D["t"], D["S"]
        for ep, rows in lab.items():
            if ep not in D["eps"]:
                continue
            ft = D["eps"][ep]
            for r in rows:
                if r["event"] != "onset" or r["t_a"] is None or r["t_b"] is None:
                    continue
                ta, tb = ft[min(r["t_a"], len(ft) - 1)], ft[min(r["t_b"], len(ft) - 1)]
                pre = S[(t > ta - 1.0) & (t < ta - 0.2)]
                win = (t > ta - 0.5) & (t < tb + 1.0)
                if len(pre) < 3 or not win.any():
                    continue
                base, peak = np.median(pre), S[win].max()
                if peak - base < 30:
                    continue
                idx = np.where(win & (S > base + 0.3 * (peak - base)))[0]
                rise = t[idx[0]]
                lo.append(rise - tb)
                hi.append(rise - ta)
    if not lo:
        return None, 0, 0
    lo, hi = np.array(lo), np.array(hi)
    grid = np.arange(-1.0, 1.0, 0.005)
    cover = np.array([np.sum((lo <= g) & (g <= hi)) for g in grid])
    best = grid[cover == cover.max()]
    return float(np.median(best)), int(cover.max()), len(lo)


def build_episodes(dsets, labels, d):
    """Labeled episodes of the non-tap datasets, with fold, GT slice and events."""
    out, neg_k = [], 0
    for di, D in enumerate(dsets):
        if D["typ"] == "tap":
            continue
        lab = labels.get(D["name"])
        if lab is None:
            print(f"  skip {D['name']}: no label file")
            continue
        for ep in sorted(D["eps"]):
            ft = D["eps"][ep]
            rows = lab.get(ep, [])
            if any(r["event"] == "exclude" for r in rows):
                continue
            if not rows and D["typ"] not in NEG:
                print(f"  {D['name']} ep {ep}: no labels, skipped")
                continue
            i0, i1 = np.searchsorted(D["t"], [ft[0] + d, ft[-1] + d])
            tt = D["t"][i0:i1]
            gt, onsets, releases, spans = episode_truth(rows, ft, d, tt)
            if D["typ"] in NEG:
                fold = neg_k % NFOLD
                neg_k += 1
            else:
                fold = OBJECTS.index(D["obj"])
            out.append(dict(di=di, ds=D["name"], ep=ep, typ=D["typ"], obj=D["obj"], i0=i0, i1=i1, gt=gt,
                            onsets=onsets, releases=releases, spans=spans, fold=fold))
    return out


def reset_array(D, d):
    """Per-episode reset values (mean S over the first 1 s of the episode), nan elsewhere."""
    r = np.full(len(D["t"]), np.nan)
    for ft in D["eps"].values():
        i0 = np.searchsorted(D["t"], ft[0] + d)
        m = (D["t"] >= ft[0] + d) & (D["t"] < ft[0] + d + 1.0)
        if i0 < len(r) and m.any():
            r[i0] = D["S"][m].mean()
    return r


def gate_array(D, E):
    """GT over the whole stream (nan outside labeled episodes), for the teacher-forced baseline."""
    g = np.full(len(D["t"]), np.nan)
    for x in E:
        g[x["i0"]:x["i1"]] = x["gt"]
    return g


# ---------------------------------------------------------------- detectors

@njit(cache=True)
def run_b(t, S, e, o, rst, b0, Tb, h_on, h_off, e_thr, stable_s, stab_tol, open_rel):
    """Re-baseline rule: while on, if the gripper is open and S has stayed within stab_tol of one level
    for stable_s seconds, take that level as the new baseline and switch off (stuck pad recovery).
    open_rel: when the gripper opens (o rises through O_OPEN) while on, re-baseline and switch off."""
    n = len(S)
    out = np.zeros(n)
    b, on = b0, False
    s_ref, t_stable = S[0], 0.0
    for i in range(n):
        if not np.isnan(rst[i]):
            b, on = rst[i], False
        if abs(S[i] - s_ref) < stab_tol:
            if i > 0:
                t_stable += t[i] - t[i - 1]
        else:
            s_ref, t_stable = S[i], 0.0
        if on and o[i] > O_OPEN and t_stable >= stable_s:
            b, on = S[i], False
        if open_rel and on and i > 0 and o[i - 1] <= O_OPEN < o[i]:
            b, on = S[i], False
        dlt = S[i] - b
        if on:
            if dlt < h_off:
                on = False
        elif dlt > h_on:
            on = True
        pe = e[i] > e_thr
        if on or pe:
            out[i] = 1.0
        elif i > 0:
            a = min((t[i] - t[i - 1]) / Tb, 1.0)
            b += a * (S[i] - b)
    return out


@njit(cache=True)
def delta_tf(t, S, gate, rst, b0, Tb):
    """S - b with the baseline updated only where the ground truth says no contact."""
    n = len(S)
    out = np.empty(n)
    b = b0
    for i in range(n):
        if not np.isnan(rst[i]):
            b = rst[i]
        out[i] = S[i] - b
        if gate[i] == 0 and i > 0:
            b += min((t[i] - t[i - 1]) / Tb, 1.0) * (S[i] - b)
    return out


@njit(cache=True)
def run_c(t, S, o, g_idx, rst, b0, Tb, ed, L1d, L0d, L1g, L0g, use_g, r01, r10, w, upd_p, need_open):
    """Returns p_t and the baseline b_t. The baseline updates when p < upd_p (and, if need_open,
    the gripper is open)."""
    n = len(S)
    out = np.empty(n)
    bl = np.empty(n)
    b, p = b0, P0
    for i in range(n):
        if not np.isnan(rst[i]):
            b, p = rst[i], P0
        dt = t[i] - t[i - 1] if i > 0 else 0.0
        q01 = 1.0 - np.exp(-r01 * dt)
        q10 = 1.0 - np.exp(-r10 * dt)
        pp = p * (1.0 - q10) + (1.0 - p) * q01
        k = np.searchsorted(ed, S[i] - b)
        l1 = L1d[k] ** w
        l0 = L0d[k] ** w
        if use_g:
            l1 *= L1g[g_idx[i]] ** w
            l0 *= L0g[g_idx[i]] ** w
        p = pp * l1 / (pp * l1 + (1.0 - pp) * l0)
        p = min(max(p, 1e-4), 1.0 - 1e-4)
        out[i] = p
        bl[i] = b
        if p < upd_p and (not need_open or o[i] > O_OPEN) and i > 0:
            b += min(dt / Tb, 1.0) * (S[i] - b)
    return out, bl


def ep_stats(outs, E):
    """Per episode: tp, fp, tn, fn, sum of squared error, n. outs = list of full-stream outputs."""
    st = np.zeros((len(E), 6))
    for j, x in enumerate(E):
        g = x["gt"]
        v = ~np.isnan(g)
        p = outs[x["di"]][x["i0"]:x["i1"]][v]
        g = g[v]
        dec = p > 0.5
        st[j] = [np.sum(dec & (g == 1)), np.sum(dec & (g == 0)), np.sum(~dec & (g == 0)),
                 np.sum(~dec & (g == 1)), np.sum((p - g) ** 2), len(g)]
    return st


def bal_acc(st):
    tp, fp, tn, fn = st[0], st[1], st[2], st[3]
    tpr = tp / (tp + fn) if tp + fn else 0.5
    tnr = tn / (tn + fp) if tn + fp else 0.5
    return 0.5 * (tpr + tnr)


# ---------------------------------------------------------------- fitting

def fit_grid(configs, outs_fn, E, folds):
    """For grid methods (A, B): per fold, the config with the best training balanced accuracy."""
    stats = [ep_stats(outs_fn(c), E) for c in configs]
    fold_of = np.array([x["fold"] for x in E])
    best = {}
    for f in folds:
        tr = fold_of != f
        scores = [bal_acc(s[tr].sum(0)) for s in stats]
        best[f] = int(np.argmax(scores))
    return best


def edges(x, n):
    q = np.unique(np.quantile(x, np.linspace(0, 1, n + 1)[1:-1]))
    return q.astype(float)


def hist(idx, y, nb):
    h1 = np.bincount(idx[y == 1], minlength=nb) + 1.0
    h0 = np.bincount(idx[y == 0], minlength=nb) + 1.0
    return h1 / h1.sum(), h0 / h0.sum()


def fit_c(dsets, E, folds, rst_all, grip, dtf, strict=False):
    """grip: 'none' (tactile only), 'e' (position error), 'eo' (position error x opening, 2-D)."""
    use_g = grip != "none"
    """Per fold: histograms + rates from training episodes, then the best (Tb, rate, w) by train Brier.
    Returns per-fold full-stream outputs for every dataset and the chosen parameters."""
    fold_of = np.array([x["fold"] for x in E])
    res, chosen, bls = {}, {}, {}
    upd_p = C_STRICT_P if strict else 0.5
    for f in folds:
        trE = [x for x in E if x["fold"] != f]
        g = np.concatenate([x["gt"] for x in trE])
        v = ~np.isnan(g)
        y = g[v].astype(int)
        e_all = np.concatenate([dsets[x["di"]]["e"][x["i0"]:x["i1"]] for x in trE])[v]
        o_all = np.concatenate([dsets[x["di"]]["o"][x["i0"]:x["i1"]] for x in trE])[v]
        ee = edges(e_all, 10)
        oe = edges(o_all, 10) if grip == "eo" else np.zeros(0)
        ng = (len(ee) + 1) * (len(oe) + 1)
        gi = np.searchsorted(ee, e_all) * (len(oe) + 1) + np.searchsorted(oe, o_all)
        L1g, L0g = hist(gi, y, ng)
        g_idx = [np.searchsorted(ee, D["e"]) * (len(oe) + 1) + np.searchsorted(oe, D["o"]) for D in dsets]
        # transition rates (per second) from the training labels
        t0 = t1 = n01 = n10 = 0.0
        for x in trE:
            tt = dsets[x["di"]]["t"][x["i0"]:x["i1"]]
            dt = np.diff(tt, prepend=tt[0] if len(tt) else 0)
            t0 += dt[x["gt"] == 0].sum()
            t1 += dt[x["gt"] == 1].sum()
            n01 += len(x["onsets"])
            n10 += len(x["releases"])
        r01, r10 = (n01 + 1) / (t0 + 1), (n10 + 1) / (t1 + 1)
        best = None
        for Tb in C_TB:
            dl = np.concatenate([dtf[Tb][x["di"]][x["i0"]:x["i1"]] for x in trE])[v]
            ed = edges(dl, 30)
            L1d, L0d = hist(np.searchsorted(ed, dl), y, len(ed) + 1)
            for rm in C_RATE:
                for w in C_W:
                    ob = [run_c(D["t"], D["S"], D["o"], g_idx[k], rst_all[k], D["b0"], Tb, ed, L1d, L0d, L1g, L0g,
                                use_g, r01 * rm, r10 * rm, w, upd_p, strict) for k, D in enumerate(dsets)]
                    outs = [x[0] for x in ob]
                    st = ep_stats(outs, E)[fold_of != f].sum(0)
                    brier = st[4] / st[5]
                    if best is None or brier < best[0]:
                        best = (brier, outs, dict(Tb=Tb, rate_mult=rm, w=w, r01=r01, r10=r10), [x[1] for x in ob])
        res[f], chosen[f], bls[f] = best[1], best[2], best[3]
    return res, chosen, bls


# ---------------------------------------------------------------- metrics

def first_time(tt, cond, t_from, t_to=np.inf):
    m = (tt >= t_from) & (tt <= t_to) & cond
    i = np.where(m)[0]
    return tt[i[0]] if len(i) else None


def evaluate(name, preds, dsets, E, stuck_thr):
    """preds[j] = output slice of episode j (test fold). Returns summary rows, per-object rows, releases."""
    rows, rel, per_obj = [], [], []
    groups = {"grasp": [], "touch": [], "neg": []}
    for j, x in enumerate(E):
        groups["neg" if x["typ"] in NEG else x["typ"]].append(j)
    groups["all"] = list(range(len(E)))
    for j, x in enumerate(E):
        D = dsets[x["di"]]
        tt, S = D["t"][x["i0"]:x["i1"]], D["S"]
        p = preds[j]
        dec = p > 0.5
        T1 = tt[-1] if len(tt) else 0
        pre_t = x["onsets"][0][0] if x["onsets"] else (tt[0] if len(tt) else 0)
        pre = S[(D["t"] > pre_t - 1.0) & (D["t"] <= pre_t)]
        for a, b in x["releases"]:
            if b is None:
                continue
            post = S[(D["t"] > b + 0.5) & (D["t"] < b + 1.5)]
            stuck = bool(len(pre) and len(post) and post.mean() - pre.mean() > stuck_thr)
            off = first_time(tt, ~dec, a)
            lat = np.inf if off is None else max(0.0, off - b)
            rel.append(dict(method=name, ds=x["ds"], ep=x["ep"], typ=x["typ"], obj=x["obj"], stuck=stuck,
                            latency=lat, miss=lat > 1.0))
        x["_missed_onsets"] = sum(1 for s0, s1 in x["spans"] if first_time(tt, dec, s0, s1) is None)
        x["_onset_lat"] = []
        for a, b, s1 in x["onsets"]:
            on = first_time(tt, dec, a, s1)
            x["_onset_lat"].append(np.inf if on is None else max(0.0, on - b))
        # FP segment = a run of "contact" decisions that never overlaps GT contact or a don't-care interval
        g = x["gt"]
        edge = np.diff(np.concatenate([[0], dec.astype(int), [0]]))
        starts, ends = np.where(edge == 1)[0], np.where(edge == -1)[0]
        x["_fp_segments"] = int(sum(np.all(g[s0:s1] == 0) and tt[s1 - 1] - tt[s0] >= MIN_SEG_S
                                    for s0, s1 in zip(starts, ends)))
        dtt = np.diff(tt, append=tt[-1]) if len(tt) else tt
        x["_minutes"] = dtt[g == 0].sum() / 60
    R = pd.DataFrame(rel)
    for gname, idx in groups.items():
        if not idx:
            continue
        g = np.concatenate([E[j]["gt"] for j in idx])
        p = np.concatenate([preds[j] for j in idx])
        v = ~np.isnan(g)
        g, p = g[v], p[v]
        dec = p > 0.5
        row = dict(method=name, group=gname, n_ep=len(idx), brier=np.mean((p - g) ** 2),
                   fpr=np.mean(dec[g == 0]) if (g == 0).any() else np.nan,
                   fnr=np.mean(~dec[g == 1]) if (g == 1).any() else np.nan)
        mins = sum(E[j]["_minutes"] for j in idx)
        row["fp_seg_per_min"] = sum(E[j]["_fp_segments"] for j in idx) / mins if mins else np.nan
        n_on = sum(len(E[j]["spans"]) for j in idx)
        if n_on:
            ol = np.concatenate([E[j]["_onset_lat"] for j in idx if E[j]["_onset_lat"]] or [[]])
            row.update(n_contacts=n_on, missed_onsets=sum(E[j]["_missed_onsets"] for j in idx),
                       onset_lat_med=np.median(ol) if len(ol) else np.nan)
        if len(R):
            sub = R[R.typ.isin(NEG if gname == "neg" else [gname]) | (gname == "all")]
            for tag, s in (("", sub), ("_stuck", sub[sub.stuck]), ("_nonstuck", sub[~sub.stuck])):
                if len(s):
                    row[f"n_rel{tag}"] = len(s)
                    row[f"rel_lat_med{tag}"] = np.percentile(s.latency, 50, method="nearest")
                    row[f"rel_lat_p90{tag}"] = np.percentile(s.latency, 90, method="nearest")
                    row[f"rel_miss{tag}"] = s.miss.mean()
        rows.append(row)
    for obj in OBJECTS:
        idx = [j for j, x in enumerate(E) if x["obj"] == obj]
        if not idx:
            continue
        g = np.concatenate([E[j]["gt"] for j in idx])
        p = np.concatenate([preds[j] for j in idx])
        v = ~np.isnan(g)
        s = R[R.obj == obj] if len(R) else R
        per_obj.append(dict(method=name, obj=obj, brier=np.mean((p[v] - g[v]) ** 2),
                            rel_lat_med=np.percentile(s.latency, 50, method="nearest") if len(s) else np.nan,
                            rel_miss=s.miss.mean() if len(s) else np.nan))
    return rows, per_obj, rel


# ---------------------------------------------------------------- fake labels (smoke test only)

def make_fake_labels(dsets, out_dir):
    """Labels made from S itself, only to exercise the pipeline. Never use for results."""
    os.makedirs(out_dir, exist_ok=True)
    for D in dsets:
        path = os.path.join(out_dir, D["name"] + ".csv")
        with open(path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["episode_index", "event", "t_a_frame", "t_b_frame", "note"])
            if D["typ"] in NEG:
                continue
            thr = 80 if D["typ"] == "tap" else 150
            for ep, ft in sorted(D["eps"].items()):
                k = np.clip(np.searchsorted(D["t"], ft), 0, len(D["t"]) - 1)
                s = D["S"][k]
                on = s - np.median(s[:15]) > thr
                runs, i = [], 0
                while i < len(on):
                    if on[i]:
                        j = i
                        while j < len(on) and on[j]:
                            j += 1
                        if j - i >= 3:
                            if runs and i - runs[-1][1] < 10:
                                runs[-1][1] = j
                            else:
                                runs.append([i, j])
                        i = j
                    else:
                        i += 1
                n = len(ft)
                for a, b in runs:
                    w.writerow([ep, "onset", max(a - 3, 0), a + 1, "fake"])
                    w.writerow([ep, "release", b - 2, min(b + 2, n - 1) if b + 2 < n else "", "fake"])


# ---------------------------------------------------------------- plot

def plot_episode(key, dsets, E, preds_by_method, d, out_dir):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ds, ep = key.split(":")
    j = next((k for k, x in enumerate(E) if x["ds"] == ds and x["ep"] == int(ep)), None)
    if j is None:
        print(f"  plot {key}: episode not in the evaluation set")
        return
    x = E[j]
    D = dsets[x["di"]]
    tt = D["t"][x["i0"]:x["i1"]]
    t0 = tt[0]
    fig, ax = plt.subplots(3, 1, figsize=(12, 8), sharex=True)
    ax[0].plot(tt - t0, D["S"][x["i0"]:x["i1"]], lw=0.8)
    ax[0].set_ylabel("pad sum S")
    ax[1].plot(tt - t0, D["o"][x["i0"]:x["i1"]], lw=0.8, label="o = gripper state")
    ax[1].plot(tt - t0, D["e"][x["i0"]:x["i1"]], lw=0.8, label="e = state - action")
    ax[1].legend(loc="upper right")
    for k, (m, P) in enumerate(preds_by_method.items()):
        ax[2].plot(tt - t0, P[j] + 0.02 * k, lw=1, label=m)
    ax[2].plot(tt - t0, x["gt"], "k", lw=3, alpha=0.3, label="GT")
    ax[2].set_ylabel("p / decision")
    ax[2].legend(loc="upper right")
    for a in ax:
        for s0, s1, _ in x["onsets"]:
            a.axvspan(s0 - t0, s1 - t0, color="g", alpha=0.15)
        for s0, s1 in x["releases"]:
            a.axvspan(s0 - t0, (s1 if s1 is not None else tt[-1]) - t0, color="r", alpha=0.15)
    ax[2].set_xlabel(f"s (tactile clock, offset {d * 1000:.0f} ms)")
    fig.suptitle(f"{ds} ep {ep} ({x['typ']}, {x['obj']})")
    os.makedirs(out_dir, exist_ok=True)
    p = os.path.join(out_dir, f"{ds}_ep{ep}.png")
    fig.savefig(p, dpi=110)
    plt.close(fig)
    print(f"  wrote {p}")


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/m1")
    ap.add_argument("--labels", default="experiments/m1/labels")
    ap.add_argument("--out", default="experiments/m1/results")
    ap.add_argument("--offset_ms", type=float, help="camera to tactile offset; default: from tap labels")
    ap.add_argument("--stuck_thr", type=float, default=100, help="S above pre-contact level 0.5-1.5 s after release")
    ap.add_argument("--fake-labels", action="store_true", help="smoke test with labels made from S")
    ap.add_argument("--skip-reset", action="store_true", help="skip the per-episode reset ablation (faster)")
    ap.add_argument("--plot", action="append", default=[], help="DATASET:EPISODE")
    a = ap.parse_args()

    paths = sorted(p for p in glob.glob(os.path.join(a.data, "*"))
                   if os.path.isdir(p) and not p.endswith("_tactile")
                   and not any(os.path.basename(p).startswith(x) for x in EXCLUDE))
    print(f"loading {len(paths)} datasets")
    dsets = [load_dataset(p) for p in paths]
    if a.fake_labels:
        a.labels = os.path.join("data", "m1_fake_labels")
        a.out = os.path.join("data", "m1_fake_results")
        make_fake_labels(dsets, a.labels)
        print(f"FAKE labels in {a.labels} (smoke test only)")
    labels = {}
    for D in dsets:
        p = os.path.join(a.labels, D["name"] + ".csv")
        if os.path.exists(p):
            labels[D["name"]] = load_labels(p)

    taps = [D for D in dsets if D["typ"] == "tap"]
    d, cov, n = estimate_offset(taps, labels)
    if d is not None:
        print(f"offset from {n} tap onsets: {d * 1000:+.0f} ms (consistent with {cov}/{n})")
    if a.offset_ms is not None:
        d = a.offset_ms / 1000
        print(f"offset set by --offset_ms: {a.offset_ms:+.0f} ms")
    if d is None:
        sys.exit("no offset: label the tap datasets or pass --offset_ms")

    E = build_episodes(dsets, labels, d)
    folds = sorted({x["fold"] for x in E})
    print(f"{len(E)} labeled episodes, folds {folds}; "
          + ", ".join(f"{k}={sum(1 for x in E if (x['typ'] in NEG) == (k == 'neg') and (k == 'neg' or x['typ'] == k))}"
                      for k in ("grasp", "touch", "neg")))
    fold_of = [x["fold"] for x in E]

    def test_preds(outs_per_fold):
        return [outs_per_fold[fold_of[j]][x["di"]][x["i0"]:x["i1"]] for j, x in enumerate(E)]

    no_rst = [np.full(len(D["t"]), np.nan) for D in dsets]
    rst = [reset_array(D, d) for D in dsets]
    params, results = {}, {}

    # A: count rule, no state
    counts = {tau: [(D["X"] > tau).sum((1, 2)) for D in dsets] for tau in TAUS}
    cfgA = [(tau, m) for tau in TAUS for m in MS]
    outsA = lambda c: [(cnt > c[1]).astype(float) for cnt in counts[c[0]]]  # noqa: E731
    bestA = fit_grid(cfgA, outsA, E, folds)
    results["A"] = test_preds({f: outsA(cfgA[bestA[f]]) for f in folds})
    params["A"] = {f: dict(tau=cfgA[bestA[f]][0], m=cfgA[bestA[f]][1]) for f in folds}

    cfgB = [(tb, h, r, et, st, tol, orl) for tb in B_TB for h in B_HON for r in B_RATIO for et in B_ETHR
            for st in B_STABLE for tol in B_STAB_TOL for orl in B_OPENREL]
    baselines = {}
    for variant, R in (("", no_rst), ("+reset", rst))[:1 if a.skip_reset else 2]:
        def outsB(c, R=R):
            return [run_b(D["t"], D["S"], D["e"], D["o"], R[k], D["b0"], c[0], c[1], c[1] * c[2], c[3], c[4], c[5], c[6])
                    for k, D in enumerate(dsets)]
        bestB = fit_grid(cfgB, outsB, E, folds)
        results["B" + variant] = test_preds({f: outsB(cfgB[bestB[f]]) for f in folds})
        params["B" + variant] = {f: dict(Tb=cfgB[bestB[f]][0], h_on=cfgB[bestB[f]][1],
                                         h_off_ratio=cfgB[bestB[f]][2], e_thr=cfgB[bestB[f]][3],
                                         stable_s=cfgB[bestB[f]][4], stab_tol=cfgB[bestB[f]][5],
                                         open_rel=cfgB[bestB[f]][6]) for f in folds}
        gates = [gate_array(D, [x for x in E if x["di"] == k]) for k, D in enumerate(dsets)]
        dtf = {Tb: [delta_tf(D["t"], D["S"], gates[k], R[k], D["b0"], Tb) for k, D in enumerate(dsets)]
               for Tb in C_TB}
        for m, grip, strict in (("C_tac", "none", False), ("C", "e", False), ("C_eo", "eo", False)):
            outs, ch, bl = fit_c(dsets, E, folds, R, grip, dtf, strict)
            results[m + variant] = test_preds(outs)
            baselines[m + variant] = test_preds(bl)
            params[m + variant] = ch
        print(f"  fitted variant '{variant or 'continuous'}'")

    os.makedirs(a.out, exist_ok=True)
    import pickle
    with open(os.path.join(a.out, "preds.pkl"), "wb") as f:  # per-episode test outputs, for later breakdowns
        pickle.dump(dict(offset=d, results=results, baselines=baselines, episodes=[
            dict(ds=x["ds"], ep=x["ep"], typ=x["typ"], obj=x["obj"], fold=x["fold"], gt=x["gt"],
                 t=dsets[x["di"]]["t"][x["i0"]:x["i1"]], S=dsets[x["di"]]["S"][x["i0"]:x["i1"]],
                 o=dsets[x["di"]]["o"][x["i0"]:x["i1"]], e=dsets[x["di"]]["e"][x["i0"]:x["i1"]],
                 onsets=x["onsets"], releases=x["releases"]) for x in E]), f)
    summ, objs, rels = [], [], []
    for name, P in results.items():
        r, o, rl = evaluate(name, P, dsets, E, a.stuck_thr)
        summ += r
        objs += o
        rels += rl
    os.makedirs(a.out, exist_ok=True)
    S = pd.DataFrame(summ)
    O = pd.DataFrame(objs)
    pd.DataFrame(rels).to_csv(os.path.join(a.out, "releases.csv"), index=False)
    S.to_csv(os.path.join(a.out, "summary.csv"), index=False)
    O.to_csv(os.path.join(a.out, "per_object.csv"), index=False)
    with open(os.path.join(a.out, "params.json"), "w") as f:
        json.dump(dict(offset_ms=d * 1000, params={m: {str(k): v for k, v in p.items()} for m, p in params.items()}),
                  f, indent=1, default=float)
    pd.set_option("display.width", 200)
    pd.set_option("display.max_columns", 30)
    for g in ("all", "grasp", "touch", "neg"):
        sub = S[S.group == g].dropna(axis=1, how="all")
        if len(sub):
            print(f"\n== {g} ==")
            print(sub.drop(columns="group").round(3).to_string(index=False))
    print("\n== per object (Brier / release latency median) ==")
    print(O.pivot(index="obj", columns="method", values="brier").round(3).to_string())
    print(f"\nwrote {a.out}")
    for key in a.plot:
        plot_episode(key, dsets, E, {m: results[m] for m in ("A", "B", "C_tac", "C")}, d,
                     os.path.join(a.out, "plots"))


if __name__ == "__main__":
    main()
