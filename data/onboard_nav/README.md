# First walk with navigation on the wearable

17 December 2026, breakout-module prototype (ESP32 dev board, MPU6050 and
BMP180 modules on the left shoe), `wearable` firmware with the accelerometer
calibration in `calib/accel_calib.json`, received through the gateway.

A 4 m out-and-back walk on a flat floor. `live_..._wearable.csv` holds the
position computed on the wearable (columns `x`, `y`) next to the position the
laptop computed from the same samples (`laptop_x`, `laptop_y`).

| Quantity | Value |
|---|---|
| Steps, path (wearable) | 12, 8.62 m |
| Final position, wearable | -0.36, 0.22 m |
| Final position, laptop | -0.34, 0.24 m |
| Difference at rest | about 0.02 m |
| Filter time per sample | 139 to 143 µs (budget 5000 µs) |
| Samples dropped by the filter | 0 |
| Packets lost on the radio | 0 in 61 s |

The two positions differ by up to 0.22 m in the middle of a stride. The
wearable reports twice a second, so its last report can be half a second
older than the laptop's estimate at the moment the row is written.

The walk ended 0.42 m from the start mark. The foot did not stop exactly on
the mark and the offset was not measured, so this is not an accuracy figure.

Filter timing alone, measured with the `navbench` firmware on the same board:
37.7 µs mean and 76 µs worst per update.
