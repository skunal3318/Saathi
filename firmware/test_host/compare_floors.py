#!/usr/bin/env python3
"""Check the wearable's floor logic against the dashboard on recordings.

Usage: compare_floors.py recording.csv|campaign.zip ... [--rise 1.32]

Each recording is turned back into raw MPU6050 counts and microsecond
timestamps, with its barometer readings, and run through replay_guide (the
C++ that runs on the wearable) and through dashboard/telemetry.py. Both have
to confirm the same floor changes, in the same order, within 50 ms, and end
with the same floor and the same stair counts. A ZIP is searched for members
named *_combined.csv.
"""
import argparse
import math
import os
import subprocess
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "dashboard"))

from saathi_rt import load_calib  # noqa: E402
from telemetry import Track  # noqa: E402


def rows(path):
    """(t_us, accel counts, gyro counts, barometer or None) per usable row."""
    with open(path) as stream:
        next(stream)
        for line in stream:
            parts = line.rstrip("\n").split(",")
            try:
                v = [float(x) for x in parts[1:8]]
            except ValueError:
                continue
            baro = None
            if len(parts) >= 12 and parts[9] and parts[10]:
                baro = (round(float(parts[9]) * 1e6), round(float(parts[10])),
                        float(parts[11]) if parts[11] else 20.0)
            yield (round(v[0] * 1e6), [round(x * 2048 / 9.80665) for x in v[1:4]],
                   [round(math.degrees(x) * 16.4) for x in v[4:7]], baro)


def dashboard(path, cal, rise):
    k = Track(cal, rise)
    events, floor, first = [], 0, None
    for n, (us, a, g, baro) in enumerate(rows(path)):
        first = us if first is None else first
        bar = (None,) * 4
        if baro and (us - baro[0]) < 500000 and 30000 <= baro[1] <= 110000:
            bar = (n, (baro[0] - first) / 1e6, baro[1], baro[2])
        k.update((n, (us - first) / 1e6, *(x * 9.80665 / 2048 for x in a),
                  *(math.radians(x / 16.4) for x in g), *bar))
        if k.gap:
            break
        if k.b.floor != floor:
            floor = k.b.floor
            events.append((us / 1e6, floor))
    return events, (k.b.floor, k.est.up, k.est.down), k.gap


def wearable(binary, path, cal, rise):
    cmd = [binary, path, "--rise", str(rise)]
    if cal is not None:
        cmd += ["--calib", *(repr(float(x)) for x in cal["bias"]), *(repr(float(x)) for x in cal["scale"])]
    events, final, gap = [], None, False
    for line in subprocess.run(cmd, check=True, capture_output=True, text=True).stdout.splitlines():
        words = line.split()
        if words[0] == "END":
            final = (int(words[words.index("floor") + 1]), int(words[words.index("up") + 1]),
                     int(words[words.index("down") + 1]))
        elif len(words) > 2 and words[1] == "FLOOR" and not gap:
            events.append((float(words[0]), int(words[2])))
            last = (int(words[2]), int(words[4]), int(words[6]))
        elif "DATA GAP" in line:
            gap = True      # the dashboard stops here; compare up to this point
            final_at_gap = (events[-1][1], *last[1:]) if events else (0, 0, 0)
    return events, (final_at_gap if gap else final), gap


def same(a, b):
    return len(a) == len(b) and all(fa == fb and abs(ta - tb) <= 0.05
                                    for (ta, fa), (tb, fb) in zip(a, b))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--rise", type=float, default=1.32)
    ap.add_argument("--calib", default=os.path.join(REPO, "calib", "accel_calib.json"))
    args = ap.parse_args()
    cal = load_calib(args.calib) if args.calib else None

    work = tempfile.mkdtemp(prefix="saathi_floors_")
    recordings = []
    for item in args.inputs:
        if item.endswith(".zip"):
            with zipfile.ZipFile(item) as archive:
                for name in sorted(archive.namelist()):
                    if name.endswith("_combined.csv"):
                        recordings.append(archive.extract(name, work))
        else:
            recordings.append(item)

    failed = flights = 0
    for path in recordings:
        ref_events, ref_final, ref_gap = dashboard(path, cal, args.rise)
        line = f"{os.path.basename(path)}: floors {[f for _, f in ref_events]} final {ref_final}"
        for build in ("double", "float"):
            binary = os.path.join(HERE, f"replay_guide_{build}")
            got_events, got_final, _ = wearable(binary, path, cal, args.rise)
            if ref_gap:
                got_events = got_events[:len(ref_events)]
            ok = same(ref_events, got_events) and (ref_gap or got_final == ref_final)
            if not ok:
                failed += 1
                line += f"  | {build} DIFFERENT: {[f for _, f in got_events]} {got_final}"
        flights += len(ref_events)
        print(line + ("" if "DIFFERENT" in line else "  | wearable code: same"))
    print(f"\n{len(recordings)} recordings, {flights} confirmed floor changes, "
          f"{failed} differences")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
