# First walks with the MYOSA kit

19 December 2026. Two-part wearable: the boot unit (ESP32 dev board with the
MYOSA MPU6050 and BMP180 boards on the printed shoe mount, `boot` firmware)
and the wrist unit (MYOSA motherboard with the OLED, APDS9960 and buzzer,
`wrist` firmware), received through the gateway. Accelerometer calibration of
the kit's sensor from `calib/accel_calib.json`.

Both are 4 m out-and-back walks on a flat floor. `live_..._wearable.csv`
holds the position computed on the boot unit (`x`, `y`) next to the position
the laptop computed from the same samples (`laptop_x`, `laptop_y`).

| | `live_20261219_191407` | `live_20261219_193012` |
|---|---|---|
| Forward setting | -90 (old shoe rig) | -115 |
| Return started by | the dashboard, 3 m from the start | a 2 s press on the wrist unit |
| Steps, path (laptop) | 15, 8.75 m | 16, 8.66 m |
| Distance from start at the end, wearable | 0.20 m | 0.30 m |
| Distance from start at the end, laptop | 0.20 m | 0.28 m |
| Cues on the straight walk back | RIGHT 23° to 40° | STRAIGHT 3° to 17°, one RIGHT 21° |
| End of the return | NEAR START | NEAR START on wearable and laptop |
| Filter time per sample | about 240 µs | 240 to 295 µs |
| Samples dropped by the filter | 0 | 0 |
| Packets lost on the radio | 0 | 3 of 2520 |

The first walk was used to find the forward direction of the new mount.
Replayed through the wearable's filter (`firmware/test_host/replay_guide`)
the straight return reads -24°, -23°, -40°, -23°, -17° with -90 and +1°, +2°,
-15°, +2°, +8° with -115, so -115 was set for the second walk.

In the first walk the two units were aligned at the same place and the final
positions agree to about 1 cm. In the second the boot unit had been running
before the dashboard was started, so the two position frames differ and only
the distance from the start can be compared.

The walker did not stop exactly on the start mark in either walk and the
offset was not measured, so the end distances are not accuracy figures.

The second recording ends with an IMU fault. That is the sensor boards being
unplugged after the walk, not a fault during it.
