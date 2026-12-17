// Accelerometer calibration used by the navigation filter on the wearable.
//
// Model, per axis: a_true = (a_raw - bias) / scale, bias in m/s^2.
//
// These are the neutral values: no correction.
// To change it, calibrate the sensor in its final mount
// (tools/calibrate_accel.py) and run
//
//     python3 tools/make_calibration_header.py
//
// then upload the wearable firmware again.
#pragma once

constexpr bool ACCEL_CALIBRATED = false;
constexpr float ACCEL_BIAS_MPS2[3] = {0.000000f, 0.000000f, 0.000000f};
constexpr float ACCEL_SCALE[3] = {1.000000f, 1.000000f, 1.000000f};
