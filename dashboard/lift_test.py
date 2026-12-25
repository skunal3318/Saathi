"""Guided relative-height trial using the v2 gateway. Stationary endpoints, no stair classification."""

import argparse
import csv
import statistics
import time
from contextlib import ExitStack
from telemetry import Decoder, Track
from saathi_dashboard import ROOT, loggers, load_calib


def cue(t):
    if t < 5:
        return "Keep on floor"
    if t < 10:
        return "Lift onto table"
    if t < 25:
        return "Leave on table"
    if t < 30:
        return "Return to floor"
    if t < 45:
        return "Leave on floor"
    return "Done"


def report(windows, ref):
    if min(map(len, windows)) < 30:
        raise SystemExit("Too few fresh BMP readings. Repeat trial.")
    a, b, c = map(statistics.median, windows)
    print(f"Median heights (m)   floor {a:+.3f}   table {b:+.3f}   return {c:+.3f}")
    print(f"Rise {b-a:.3f} m   drop {b-c:.3f} m   return offset {c-a:+.3f} m")
    print(
        f"Reference {ref:.3f} m   mean absolute error {(abs(b-a-ref)+abs(b-c-ref))/2:.3f} m"
    )
    if any(statistics.pstdev(w) > 0.2 for w in windows):
        print("High variation. Check for movement and drafts.")


def main():
    import serial

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--port", default="/dev/ttyUSB0")
    ap.add_argument("--height", type=float, default=0.77)
    args = ap.parse_args()
    d = Decoder()
    k = Track(load_calib(ROOT / "calib/accel_calib.json"), 1.42)
    windows = [[], [], []]
    with ExitStack() as stack:
        port = stack.enter_context(
            serial.Serial(args.port, 460800, timeout=0.05, exclusive=True)
        )
        files = loggers(stack, ROOT / "data")
        imu, combined, health = map(csv.writer, files)
        started = last = time.monotonic()
        origin = None
        shown = -1
        print("Keep still on floor until prompted. Wait for pressure baseline.")
        while True:
            now = time.monotonic()
            for row in d.feed(port.read(max(1, min(port.in_waiting, 16384)))):
                last = now
                imu.writerow(row[:8])
                combined.writerow(row)
                k.update(row)
                if k.gap:
                    raise SystemExit("Gap over 120 ms. Repeat trial.")
                if k.b.base is not None and origin is None:
                    origin = k.t
                if origin is not None and row[8] is not None:
                    elapsed = k.t - origin
                    for window, (lo, hi) in zip(windows, [(0, 5), (15, 25), (35, 45)]):
                        if lo <= elapsed < hi:
                            window.append(k.b.h)
            if d.fault:
                raise SystemExit(d.fault)
            if now - last > 6:
                raise SystemExit("No incoming v2 samples. Check gateway and wearable.")
            if origin is None and now - started > 80:
                raise SystemExit("Baseline timeout. Check stillness and pressure.")
            if k.t is None:
                continue
            if k.t - k.b.last > 0.5 and k.t > 1:
                raise SystemExit("Stale pressure. Repeat trial.")
            elapsed = k.t - origin if origin is not None else -1
            if int(k.t) != shown:
                shown = int(k.t)
                msg = "Hold still" if origin is None else cue(elapsed)
                print(
                    f"{shown:3d}s   {msg:20s}   BMP {len(k.b.window)}/100   packet gaps {d.lost}   duplicates {d.duplicate}   invalid {d.invalid}",
                    flush=True,
                )
                health.writerow(
                    [
                        round(now - started, 3),
                        k.n,
                        d.lost,
                        d.duplicate,
                        d.invalid,
                        d.tx,
                        *(d.gw or [""] * 4),
                        msg,
                    ]
                )
                for f in files:
                    f.flush()
            if elapsed >= 45:
                break
        report(windows, args.height)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Stopped. Partial CSVs closed.")
