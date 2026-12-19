// Accelerometer calibration used by the navigation filter on the wearable.
//
// Model, per axis: a_true = (a_raw - bias) / scale, bias in m/s^2.
//
// Values from accel_calib.json.
// To change it, calibrate the sensor in its final mount
// (tools/calibrate_accel.py) and run
//
//     python3 tools/make_calibration_header.py
//
// then upload the wearable firmware again.
#pragma once

constexpr bool ACCEL_CALIBRATED = true;
constexpr float ACCEL_BIAS_MPS2[3] = {0.188651f, 0.011998f, 0.063018f};
constexpr float ACCEL_SCALE[3] = {1.000602f, 1.000121f, 1.010950f};
