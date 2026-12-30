"""SAATHI - analysis of MPU6050 walking and stair runs.

Pipeline: accelerometer calibration -> start-up alignment -> ZUPT error-state EKF
-> per-step height increments -> step-level rule (rise < 15 cm = level ground in this early analysis; the live filter uses 9 cm)
-> stair-stride and floor counting.

Usage:
    python saathi_mpu_analysis.py <calib.json> <out_dir> <run.csv> [<run.csv> ...]
"""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from saathi_zupt import G, find_start, glrt_detector, run_ins  # noqa: E402

STAIR_RISE_M = 0.15     # a stance-to-stance rise larger than this is a stair stride
RISER_M = 6.5 * 0.0254  # measured riser height of the test staircase


def load_mpu(path, calib=None):
    d = pd.read_csv(path).drop_duplicates("seq")
    t = d.t_s.to_numpy()
    f = d[["ax", "ay", "az"]].to_numpy()
    w = d[["gx", "gy", "gz"]].to_numpy()
    if calib is not None:
        f = (f - np.array(calib["bias_mps2"])) / np.array(calib["scale"])
    return t, f, w


def segments(mask, t, min_s):
    out, k = [], 0
    while k < len(mask):
        if mask[k]:
            j = k
            while j < len(mask) and mask[j]:
                j += 1
            if t[j - 1] - t[k] >= min_s:
                out.append((k, j))
            k = j
        else:
            k += 1
    return out


def analyse(path, calib, gamma=3e4):
    t, f, w = load_mpu(path, calib)
    ka, ks = find_start(t, w, f, thr_w=0.15, thr_f=0.5)
    t, f, w = t[ka:], f[ka:], w[ka:]
    z, _ = glrt_detector(f, w, gamma=gamma)
    pos, _ = run_ins(t, f, w, z)

    long_ = segments(z, t, 3.0)
    start, end = long_[0], long_[-1]
    stances = [s for s in segments(z, t, 0.15) if start[0] <= s[0] <= end[0]]
    xyz = np.array([pos[a:b].mean(0) for a, b in stances])
    dz = np.diff(xyz[:, 2])
    stair = np.abs(dz) > STAIR_RISE_M
    level_h = np.concatenate([[0.0], np.cumsum(np.where(stair, dz, 0.0))])
    path_h = float(np.sum(np.linalg.norm(np.diff(xyz[:, :2], axis=0), axis=1)))
    p0, p1 = pos[start[0]:start[1]].mean(0), pos[end[0]:end[1]].mean(0)
    e = p1 - p0
    return dict(
        name=os.path.splitext(os.path.basename(path))[0],
        path_m=path_h,
        stances=len(stances),
        closing_horiz_m=float(np.linalg.norm(e[:2])),
        closing_horiz_pct=float(100 * np.linalg.norm(e[:2]) / max(path_h, 1e-9)),
        raw_height_end_m=float(e[2]),
        stair_up=int(np.sum(dz > STAIR_RISE_M)),
        stair_down=int(np.sum(dz < -STAIR_RISE_M)),
        level_rule_max_m=float(level_h.max()),
        level_rule_end_m=float(level_h[-1]),
        max_flat_step_m=float(np.abs(dz[~stair]).max()) if (~stair).any() else 0.0,
        stair_rise_mean_m=float(np.abs(dz[stair]).mean()) if stair.any() else 0.0,
        _t=t, _pos=pos, _start=start, _end=end, _stances=stances, _level=level_h,
        _xyz=xyz,
    )


def main():
    calib = json.load(open(sys.argv[1]))
    out = sys.argv[2]
    os.makedirs(out, exist_ok=True)
    res = [analyse(p, calib) for p in sys.argv[3:]]
    rows = [{k: v for k, v in r.items() if not k.startswith("_")} for r in res]
    json.dump(rows, open(os.path.join(out, "mpu_metrics.json"), "w"), indent=1)
    print(pd.DataFrame(rows).round(3).to_string(index=False))
    return res


if __name__ == "__main__":
    main()
