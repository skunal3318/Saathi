# First walk with navigation on the wearable

17 December 2026, breakout-module prototype (ESP32 dev board, MPU6050 and
BMP180 modules on the left shoe), `wearable` firmware with the breakout
sensor's accelerometer calibration (now `calib/accel_calib_breakout.json`), received through the gateway.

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

## Stair runs with the floor confirmed on the wearable

Same day and hardware, barometer on the shoe, one flight of seven risers up
and down with a pause on the landing. The wearable was not restarted between
the two runs. `floor` is the wearable's confirmed floor and `laptop_floor` the
dashboard's.

| Run | Climbing | Floor on the landing | Floor back at the bottom | Stairs counted by the dashboard |
|---|---|---|---|---|
| `live_20261217_233537` | instrumented foot on every step | +1 on both | 0 on both | 7 up, 6 down |
| `live_20261217_233724` | alternating feet | +1 on both | 0 on both | 7 up, 7 down (3 inferred each way) |

The wearable and the dashboard changed floor within half a second of each
other, which is the interval between the wearable's reports. Filter time was
at most 0.2 ms per sample and no samples were dropped. In the first run the
dashboard counted six steps on the way down instead of seven; the floor was
still confirmed. The top step of this staircase is about half the height of
the others (it was booked as 0.14 m on the way up against 0.23 m for the
rest), which puts it close to the 9 cm limit below which a rise counts as
level ground. The stair height summed from the foot sensor alone had
drifted to 0.28 m after the first run and 0.44 m after the second, which is
the reason the floor is taken from the stairs and the pressure together.
