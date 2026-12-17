"""Accelerometer calibration for the SAATHI wearable (12-pose ellipsoid fit).

Hold the sensor completely still in 12 different orientations. In each one the
accelerometer should read exactly 1 g; the fit finds the per-axis offset (bias)
and gain (scale) that make that true. Calibrate with the sensor already fixed in
its final mount, and repeat the calibration if the mount or the sensor changes.

The wearable firmware must be running. Use the port of the wearable itself (USB)
or of the gateway; nothing else may have the port open.

    python3 tools/calibrate_accel.py --port /dev/ttyUSB0 --out calib/accel_calib.json

Model: a_true = (a_raw - bias) / scale   (per axis)
"""
import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import serial

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dashboard"))
from drivers import make_decoder  # noqa: E402

G = 9.80665

POSES = [
    "Flat, in the normal standing position",
    "Upside down",
    "On its LEFT side",
    "On its RIGHT side",
    "Standing on its heel end, toe end pointing up",
    "Standing on its toe end, heel end pointing up",
    "Flat, but tilted about 45 deg to the left",
    "Flat, but tilted about 45 deg to the right",
    "Toe end tilted up about 45 deg",
    "Heel end tilted up about 45 deg",
    "Any new angle, halfway between upside down and on its side",
    "Any other angle you have not used yet",
]


def read_samples(port, decoder, seconds):
    """Collect samples for `seconds`; returns (acc m/s^2, gyro rad/s) arrays."""
    port.reset_input_buffer()
    decoder.buf = b""
    acc, gyr = [], []
    end = time.time() + seconds
    while time.time() < end:
        for row in decoder.feed(port.read(max(1, port.in_waiting))):
            acc.append(row[2:5])
            gyr.append(row[5:8])
    return np.array(acc), np.array(gyr)


def fit(means):
    """Gauss-Newton fit of bias b and scale s so that |(m - b) / s| = g for every pose."""
    x = np.array([0, 0, 0, 1, 1, 1], dtype=float)
    for _ in range(50):
        b, s = x[:3], x[3:]
        u = (means - b) / s
        n = np.linalg.norm(u, axis=1)
        r = n - G
        # d n / d b_i = -u_i / (n s_i),  d n / d s_i = -u_i^2 / (n s_i)
        J = np.hstack([-u / (n[:, None] * s), -u ** 2 / (n[:, None] * s)])
        dx, *_ = np.linalg.lstsq(J, -r, rcond=None)
        x += dx
        if np.linalg.norm(dx) < 1e-9:
            break
    return x[:3], x[3:]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--port", required=True)
    ap.add_argument("--baud", type=int, default=460800)
    ap.add_argument("--out", default="calib/accel_calib.json")
    ap.add_argument("--seconds", type=float, default=3.0, help="averaging time per pose")
    args = ap.parse_args()

    port = serial.Serial(args.port, args.baud, timeout=0.05)
    decoder = make_decoder()
    time.sleep(1.0)
    means, gyro_means = [], []
    i = 0
    while i < len(POSES):
        input(f"\nPose {i + 1}/{len(POSES)}: {POSES[i]}\n  Hold it completely still, then press Enter...")
        time.sleep(0.5)  # let the hand settle after pressing Enter
        acc, gyr = read_samples(port, decoder, args.seconds)
        if decoder.fault:
            sys.exit(f"Wearable reports: {decoder.fault}")
        if len(acc) < 100:
            print("  Too few samples. Is the wearable running and is this the right port? Trying again.")
            continue
        acc_sd = acc.std(0).max()
        gyr_sd = math.degrees(gyr.std(0).max())
        if acc_sd > 0.3 or gyr_sd > 3.0:
            print(f"  Moved too much (acc sd {acc_sd:.2f}, gyro sd {gyr_sd:.1f} deg/s). Redo this pose.")
            continue
        m = acc.mean(0)
        print(f"  OK: |a| = {np.linalg.norm(m):.3f} m/s^2 from {len(acc)} samples")
        means.append(m)
        gyro_means.append(gyr.mean(0))
        i += 1

    means = np.array(means)
    b, s = fit(means)
    before = np.linalg.norm(means, axis=1) - G
    after = np.linalg.norm((means - b) / s, axis=1) - G
    gyro_bias = np.array(gyro_means).mean(0)

    print("\nResult")
    print(f"  bias  (m/s^2): {np.round(b, 4).tolist()}")
    print(f"  scale        : {np.round(s, 5).tolist()}")
    print(f"  gravity error before: mean {before.mean():+.3f}, worst {np.abs(before).max():.3f} m/s^2")
    print(f"  gravity error after : mean {after.mean():+.3f}, worst {np.abs(after).max():.3f} m/s^2")
    print(f"  gyro bias (deg/s, for information): {np.round(np.degrees(gyro_bias), 3).tolist()}")
    if np.abs(after).max() > 0.1:
        print("  WARNING: poor fit (> 0.1 m/s^2). Redo with steadier, more varied poses.")
        worst = int(np.abs(after).argmax())
        print(f"  The worst pose was number {worst + 1}.")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({
        "model": "a_true = (a_raw - bias) / scale",
        "bias_mps2": b.tolist(), "scale": s.tolist(),
        "gravity_err_before_mps2": before.tolist(), "gravity_err_after_mps2": after.tolist(),
        "gyro_bias_rad_s": gyro_bias.tolist(),
        "poses_mean_raw_mps2": means.tolist(),
        "created": time.strftime("%Y-%m-%d %H:%M:%S"),
    }, indent=1))
    print(f"\nSaved {out}")


if __name__ == "__main__":
    main()
