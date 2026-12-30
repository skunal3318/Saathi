# Runs on the MYOSA kit

The measurements reported in the blog, December 2026. There is one folder per
test and one line per recording in `run_log.csv`. Recordings that went wrong
are here too, with "not counted" and the reason in the notes. A recording
marked "no data" is an empty file, kept so that the log is complete.

| Folder | Test |
|---|---|
| `t1_loop` | rectangle 2.4 m by 1.04 m, five laps |
| `t2_line` | straight walk of about 6.8 m, out and back |
| `t2_L` | L-shaped walk of about 8.5 m, out and back |
| `t3_stairs` | one flight of seven risers, up and back down |
| `t4_mandown` | man-down timing and alarm behaviour |
| `t5_gestures` | glove swipes and holds, one file per condition |
| `t5_false_triggers` | wrist unit worn for 30 minutes at a desk |
| `t6_loudness` | alarm level at 3 m, with the phone sound meter's own log |
| `t7_return` | return by arrow on the L-shaped route |

The test numbers are those of `docs/validation_plan.md`. The two `t5` folders
are the two halves of test T5.

`run_log.csv` columns: `date`, `test`, `run`, `wearer`, `route`,
`true_length_m` (route length, approximate), `end_offset_m` (distance from the
start mark to the toe at the end, measured with a tape where given),
`floor_true` (the floor the run really ended on), `recording` (file name stem)
and `notes`.

Each walk is four files written by the dashboard:

- `live_<time>.csv`: the IMU samples (`seq, t_s, ax, ay, az, gx, gy, gz`, SI units)
- `live_<time>_combined.csv`: the same with the barometer columns; this is the file to replay
- `live_<time>_health.csv`: radio link counters and status once a second
- `live_<time>_wearable.csv`: the position computed on the boot unit next to the laptop's

Replay any walk with

    python3 dashboard/saathi_dashboard.py --replay data/kit_runs/t2_L/<file>_combined.csv --forward-deg -115

`python3 tools/plot_loop_runs.py` draws the nine counted rectangle runs.

The first five `t7_return` runs used the guidance before the change of
27 December and the last five the guidance after it. The notes say which.
