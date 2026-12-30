#!/usr/bin/env python3
"""Check the wearable's navigation and guidance against the dashboard code.

Usage: compare_guide.py recording.csv [--return-at seconds]

The recording is turned back into raw MPU6050 counts and microsecond
timestamps. Those go through replay_guide (the C++ that runs on the wearable)
and through dashboard/telemetry.py, with the return request at the same
sample. The two lists of guidance cues have to agree: same cues in the same
order, times within 10 ms, angles within 1 degree, ranges within 2 cm.
"""
import argparse
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "dashboard"))

import saathi_rt  # noqa: E402
import telemetry  # noqa: E402
from telemetry import Track  # noqa: E402

# The dashboard carries on across two lost radio packets (120 ms). The wearable
# reads its own sensor and treats any break over 100 ms as a gap. A recording
# made over the radio can hold a break between the two, so the dashboard code
# is run here with the wearable's limit.
saathi_rt.MAX_GAP_S = telemetry.MAX_GAP_S = 0.100


def counts(path):
    """Rows as the wearable would have sampled them: (t_us, six counts)."""
    with open(path) as stream:
        next(stream)
        for line in stream:
            parts = line.split(",")
            try:
                v = [float(x) for x in parts[1:8]]
            except ValueError:
                continue
            yield (round(v[0] * 1e6),
                   [round(x * 2048 / 9.80665) for x in v[1:4]],
                   [round(math.degrees(x) * 16.4) for x in v[4:7]])


def dashboard(path, return_at, forward):
    k = Track(None, 1.32, imu_only=True, forward=forward)
    out, shown, asked = [], "OUTBOUND", return_at is None
    first = None
    for n, (us, a, g) in enumerate(counts(path)):
        first = us if first is None else first
        t = (us - first) / 1e6
        row = (n, t, *(x * 9.80665 / 2048 for x in a), *(math.radians(x / 16.4) for x in g),
               None, None, None, None)
        k.update(row)
        stamp = us / 1e6
        if not asked and stamp >= return_at:
            asked = True
            out.append((stamp, k.control("b"), None, None))
        g_ = k.guide
        if g_.cue != shown:
            shown = g_.cue
            out.append((stamp, g_.cue, g_.angle, g_.range if g_.angle is not None else None))
    return out


def wearable(binary, path, return_at, forward):
    cmd = [binary, path, "--forward-deg", str(forward)]
    if return_at is not None:
        cmd += ["--return-at", str(return_at)]
    out = []
    for line in subprocess.run(cmd, check=True, capture_output=True, text=True).stdout.splitlines():
        if line.startswith("END") or " FLOOR " in line:
            continue
        stamp, rest = line.split(" ", 1)
        words = rest.split(" ")
        try:
            angle, rng = float(words[-2]), float(words[-1])
            cue = " ".join(words[:-2])
        except (ValueError, IndexError):
            angle = rng = None
            cue = rest
        out.append((float(stamp), cue, angle, rng))
    return out


def same(a, b):
    if len(a) != len(b):
        return False
    for (ta, ca, aa, ra), (tb, cb, ab, rb) in zip(a, b):
        if ca != cb or abs(ta - tb) > 0.010 or (aa is None) != (ab is None):
            return False
        if aa is not None and (abs(aa - ab) > 1.0 or abs(ra - rb) > 0.02):
            return False
    return True


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("recording")
    ap.add_argument("--return-at", type=float)
    ap.add_argument("--forward-deg", type=float, default=-90)
    args = ap.parse_args()

    reference = dashboard(args.recording, args.return_at, args.forward_deg)
    print(f"dashboard: {len(reference)} cue changes")
    for stamp, cue, angle, rng in reference:
        print(f"  {stamp:8.3f}  {cue}" + ("" if angle is None else f"  {angle:.1f} deg  {rng:.2f} m"))
    failed = False
    for build in ("double", "float"):
        binary = os.path.join(HERE, f"replay_guide_{build}")
        if not os.path.exists(binary):
            sys.exit(f"{binary} not built; run make first")
        got = wearable(binary, args.recording, args.return_at, args.forward_deg)
        ok = same(reference, got)
        failed |= not ok
        print(f"wearable code, {build}: {'same cues' if ok else 'DIFFERENT'}")
        if not ok:
            for item in got:
                print("  ", item)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
