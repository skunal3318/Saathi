#!/usr/bin/env python3
"""Compare the C++ navigation filter with dashboard/saathi_rt.py on recordings.

Usage: compare_nav.py [options] recording.csv|campaign.zip ...
A ZIP is searched for members named *_combined.csv.
"""
import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "dashboard"))

import saathi_rt  # noqa: E402
from saathi_rt import SaathiFilter, load_calib  # noqa: E402

# The laptop filter carries on across two lost radio packets (120 ms); the
# wearable's limit is 100 ms. The comparison uses the wearable's limit.
saathi_rt.MAX_GAP_S = 0.100

DISCRETE = ("steps", "stair_up", "stair_down", "floor", "alarm")
POS_TOL_M = 1e-3


def read_rows(path):
    """Same row rule as replay_nav.cpp: skip rows with a blank IMU field."""
    rows = []
    with open(path) as stream:
        next(stream)
        for line in stream:
            parts = line.rstrip("\n").split(",")
            try:
                vals = [float(x) for x in parts[:8]]
            except ValueError:
                continue
            if len(vals) < 8:
                continue
            rows.append(vals[1:])
    return rows


def run_python(rows, calib, every):
    """Drive SaathiFilter like telemetry.py does in IMU-only mode."""
    filt = SaathiFilter(calib)
    armed = False
    trace = []
    start = time.perf_counter()
    for i, r in enumerate(rows):
        t = r[0]
        filt.update(t, np.array(r[1:4]), np.array(r[4:7]))
        if not armed and filt.state == "NAV":
            filt.arm(t)
            armed = True
        if i % every == 0:
            trace.append((filt.p[0], filt.p[1], filt.p[2], filt.level_h))
    elapsed = time.perf_counter() - start
    status = filt.status()
    status["z"] = float(filt.p[2])
    status["updates_per_s"] = len(rows) / elapsed if elapsed > 0 else 0.0
    return status, np.array(trace, dtype=float).reshape(-1, 4)


def run_cpp(binary, csv_path, calib_path, every, workdir):
    trace_path = os.path.join(workdir, "trace.csv")
    cmd = [binary, csv_path, "--trace", str(every), trace_path]
    if calib_path:
        cmd += ["--calib", calib_path]
    out = subprocess.run(cmd, check=True, capture_output=True, text=True).stdout
    status = json.loads(out)
    trace = np.loadtxt(trace_path, delimiter=",", skiprows=1, ndmin=2)
    return status, trace[:, 1:5]


def speed_cpp(binary, csv_path, calib_path, repeat):
    cmd = [binary, csv_path, "--repeat", str(repeat)]
    if calib_path:
        cmd += ["--calib", calib_path]
    out = subprocess.run(cmd, check=True, capture_output=True, text=True).stdout
    return json.loads(out)["updates_per_s"]


def deviation(py_status, py_trace, c_status, c_trace):
    n = min(len(py_trace), len(c_trace))
    if n:
        d = np.linalg.norm(py_trace[:n, :3] - c_trace[:n, :3], axis=1)
        max_dev = float(d.max())
    else:
        max_dev = 0.0
    final_dev = math.sqrt(sum((py_status[k] - c_status[k]) ** 2 for k in ("x", "y", "z")))
    height_dev = abs(py_status["height"] - c_status["height"])
    diff = [k for k in DISCRETE if py_status[k] != c_status[k]]
    same_len = len(py_trace) == len(c_trace)
    return max_dev, final_dev, height_dev, diff, same_len


def collect(inputs, tmpdir):
    """Returns (label, csv path) pairs; ZIP members are extracted to tmpdir."""
    items = []
    for path in inputs:
        if path.lower().endswith(".zip"):
            with zipfile.ZipFile(path) as zf:
                for name in sorted(zf.namelist()):
                    if not name.endswith("_combined.csv"):
                        continue
                    sub = tempfile.mkdtemp(dir=tmpdir)
                    dest = os.path.join(sub, os.path.basename(name))
                    with zf.open(name) as src, open(dest, "wb") as dst:
                        shutil.copyfileobj(src, dst)
                    items.append((os.path.basename(path) + ":" + os.path.basename(name), dest))
        else:
            items.append((os.path.basename(path), path))
    return items


def fmt_status(tag, s):
    return ("  %-7s x=%9.4f y=%9.4f h=%7.4f steps=%4d dist=%8.3f up=%3d down=%3d floor=%2d alarm=%s"
            % (tag, s["x"], s["y"], s["height"], s["steps"], s["distance"],
               s["stair_up"], s["stair_down"], s["floor"], s["alarm"]))


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("inputs", nargs="+", help="recording CSV files or ZIPs")
    ap.add_argument("--calib", default=os.path.join(REPO, "calib", "accel_calib.json"),
                    help="accelerometer calibration JSON, empty string for none")
    ap.add_argument("--double-bin", default=os.path.join(HERE, "replay_nav_double"))
    ap.add_argument("--float-bin", default=os.path.join(HERE, "replay_nav_float"))
    ap.add_argument("--every", type=int, default=10, help="trace every N samples")
    ap.add_argument("--speed", action="store_true", help="also time the C++ builds")
    args = ap.parse_args()

    calib_path = args.calib or None
    calib = load_calib(calib_path)
    builds = [("double", args.double_bin), ("float", args.float_bin)]
    for _, binary in builds:
        if not os.path.exists(binary):
            sys.exit("missing %s, run make first" % binary)

    tmpdir = tempfile.mkdtemp(prefix="saathi_compare_")
    summary = []
    failed = 0
    try:
        for label, csv_path in collect(args.inputs, tmpdir):
            rows = read_rows(csv_path)
            py_status, py_trace = run_python(rows, calib, args.every)
            print("%s  (%d samples, %.1f s)" % (label, len(rows), rows[-1][0] - rows[0][0] if rows else 0))
            print(fmt_status("python", py_status))
            entry = {"label": label, "n": len(rows), "py_rate": py_status["updates_per_s"]}
            for tag, binary in builds:
                c_status, c_trace = run_cpp(binary, csv_path, calib_path, args.every, tmpdir)
                max_dev, final_dev, height_dev, diff, same_len = deviation(
                    py_status, py_trace, c_status, c_trace)
                print(fmt_status(tag, c_status))
                ok = (not diff and same_len and c_status["samples"] == len(rows)
                      and final_dev <= POS_TOL_M and height_dev <= POS_TOL_M)
                # Only the double build has a pass criterion. Float is reported as measured.
                verdict = ("PASS" if ok else "FAIL") if tag == "double" else "info"
                if tag == "double" and not ok:
                    failed += 1
                print("          max dev %.3e m, final dev %.3e m, height dev %.3e m, discrete %s  [%s]"
                      % (max_dev, final_dev, height_dev,
                         "same" if not diff else "DIFFER: " + ", ".join(
                             "%s %s/%s" % (k, py_status[k], c_status[k]) for k in diff),
                         verdict))
                entry[tag] = (max_dev, final_dev, height_dev, diff, verdict)
                if args.speed:
                    entry[tag + "_rate"] = speed_cpp(binary, csv_path, calib_path, 20)
            summary.append(entry)
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)

    print()
    print("%-58s %7s | %-4s %9s %9s | %9s %9s %9s %s"
          % ("recording", "samples", "dbl", "max[m]", "final[m]", "flt max", "flt final", "flt dh", "flt discrete"))
    for e in summary:
        d, f = e["double"], e["float"]
        print("%-58s %7d | %-4s %9.2e %9.2e | %9.2e %9.2e %9.2e %s"
              % (e["label"][-58:], e["n"], d[4], d[0], d[1], f[0], f[1], f[2],
                 "same" if not f[3] else ",".join(f[3])))
    print()
    print("double build: %d of %d recordings PASS (discrete outputs equal, final position within %.0f mm)"
          % (len(summary) - failed, len(summary), POS_TOL_M * 1e3))
    n_float_diff = sum(1 for e in summary if e["float"][3])
    print("float build: %d of %d recordings with a discrete output that differs from Python"
          % (n_float_diff, len(summary)))
    total = sum(e["n"] for e in summary)
    if total:
        py_rate = total / sum(e["n"] / e["py_rate"] for e in summary if e["py_rate"] > 0)
        print("python: %.0f updates/s" % py_rate)
        if args.speed:
            for tag in ("double", "float"):
                rate = total / sum(e["n"] / e[tag + "_rate"] for e in summary)
                print("c++ %s: %.0f updates/s" % (tag, rate))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
