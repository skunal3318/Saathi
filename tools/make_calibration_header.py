"""Write the accelerometer calibration into the wearable firmware.

The navigation filter on the wearable needs the same calibration as the one
on the laptop. This copies the result of tools/calibrate_accel.py into
firmware/src/calibration.h. Upload the wearable firmware again afterwards.

    python3 tools/make_calibration_header.py
    python3 tools/make_calibration_header.py --calib calib/accel_calib.json
    python3 tools/make_calibration_header.py --clear      (back to no correction)
"""
import argparse
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

TEMPLATE = """// Accelerometer calibration used by the navigation filter on the wearable.
//
// Model, per axis: a_true = (a_raw - bias) / scale, bias in m/s^2.
//
// {origin}
// To change it, calibrate the sensor in its final mount
// (tools/calibrate_accel.py) and run
//
//     python3 tools/make_calibration_header.py
//
// then upload the wearable firmware again.
#pragma once

constexpr bool ACCEL_CALIBRATED = {used};
constexpr float ACCEL_BIAS_MPS2[3] = {{{bias}}};
constexpr float ACCEL_SCALE[3] = {{{scale}}};
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--calib", type=Path, default=ROOT / "calib" / "accel_calib.json")
    ap.add_argument("--out", type=Path, default=ROOT / "firmware" / "src" / "calibration.h")
    ap.add_argument("--clear", action="store_true", help="write the neutral values")
    args = ap.parse_args()

    if args.clear:
        bias, scale = [0.0] * 3, [1.0] * 3
        origin = "These are the neutral values: no correction."
    else:
        data = json.loads(args.calib.read_text())
        bias, scale = data["bias_mps2"], data["scale"]
        if len(bias) != 3 or len(scale) != 3 or not all(map(math.isfinite, bias + scale)):
            raise SystemExit("calibration file needs three finite bias and scale values")
        if any(abs(b) > 2.0 for b in bias) or any(not 0.9 < s < 1.1 for s in scale):
            raise SystemExit("calibration looks wrong (bias over 2 m/s^2 or scale off by "
                             "more than 10 %); repeat tools/calibrate_accel.py")
        origin = f"Values from {args.calib.name}."

    def numbers(values):
        return ", ".join(f"{v:.6f}f" for v in values)

    args.out.write_text(TEMPLATE.format(origin=origin, used="false" if args.clear else "true",
                                        bias=numbers(bias), scale=numbers(scale)))
    print("wrote", args.out)
    print("bias  m/s^2:", numbers(bias))
    print("scale      :", numbers(scale))


if __name__ == "__main__":
    main()
