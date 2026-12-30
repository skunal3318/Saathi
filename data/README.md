# Recordings

Oldest first.

| Folder | What it holds |
|---|---|
| `phone_iphone14/` | pilot with a phone strapped to the instep, before any hardware arrived |
| `mpu6050_runs/` | first walks with a breakout MPU6050 |
| `campaigns/` | 29 recordings of 16 December with the breakout prototype, as ZIP files |
| `onboard_nav/` | first walks with the navigation running on the wearable (breakout prototype) |
| `kit_walks/` | first walks with the MYOSA kit |
| `kit_runs/` | the validation on the kit, indexed by `run_log.csv` |
| `replay_demo/` | one short walk for trying the dashboard without hardware |
| `calibration/` | the two fits of the breakout sensor's accelerometer |

`calib/` at the top of the repository holds the calibrations the code reads:
`accel_calib.json` for the kit's sensor and `accel_calib_breakout.json` for the
breakout sensor. The breakout file is a copy of
`calibration/accel_calib_refit_USED.json`.

The campaign ZIP files and a few other files keep the names they were recorded
under.
