# Host tests of the navigation code

`../lib/saathi_nav` is the C++ port of `dashboard/saathi_rt.py`. The tools here
replay recorded IMU data through it on a PC and compare the result with the
Python filter.

## Build

    make

or by hand:

    g++ -O2 -std=c++17 -Wall -Wextra -DSAATHI_NAV_DOUBLE -I../lib/saathi_nav \
        replay_nav.cpp ../lib/saathi_nav/saathi_nav.cpp -o replay_nav_double
    g++ -O2 -std=c++17 -Wall -Wextra -I../lib/saathi_nav \
        replay_nav.cpp ../lib/saathi_nav/saathi_nav.cpp -o replay_nav_float

`replay_nav_double` is the reference build. `replay_nav_float` uses the scalar
type that runs on the ESP32.

## Replay one recording

    ./replay_nav_float ../../data/replay_demo/walk_combined.csv \
        --calib ../../calib/accel_calib.json --trace 10 /tmp/trace.csv

Input: CSV with header `seq,t_s,ax,ay,az,gx,gy,gz`, SI units, optionally
followed by the barometer columns, which are ignored. Rows with a blank IMU
field are skipped. Output: one JSON object with the final status. `--trace N
file` also writes `t_s,x,y,z,height` every N samples. `--repeat K` runs the
filter K times over the file to get a steadier `updates_per_s`.

The man-down timer is armed right after the first update that leaves
alignment, as `dashboard/telemetry.py` does in IMU-only mode.

## Compare with Python

    python3 compare_nav.py ../../data/replay_demo/walk_combined.csv
    python3 compare_nav.py --speed ../../data/replay_demo/walk_combined.csv ../../data/campaigns/*.zip --calib ../../calib/accel_calib_breakout.json

A ZIP is searched for `*_combined.csv`; members are extracted to a temporary
directory. For each recording the script prints the final status of the Python
filter and of both C++ builds, the largest and the final position difference
(x, y, z, sampled every `--every` samples) and the difference in level height.

The double build has to give the same steps, stair_up, stair_down, floor and
alarm as Python and a final position within 1 mm, otherwise the recording is
marked FAIL and the exit code is 1. The float build is only reported.

## Return guidance and the on-board wrapper

`guide.h` is the C++ port of the breadcrumb guide in `dashboard/guidance.py`
and `nav_core.h` joins it to the filter the way `dashboard/telemetry.py` does.
`NavCore` is the class the wearable firmware runs: raw MPU6050 counts and
microsecond timestamps in, position and guidance cue out.

    make test
    python3 compare_guide.py ../../data/replay_demo/walk_combined.csv --return-at 32.4

`make test` runs the checks that need no recording (`test_guide.cpp`).
`compare_guide.py` turns a recording back into raw counts, runs it through
`replay_guide` and through the dashboard code with the return requested at the
same sample, and fails unless both give the same cues in the same order, with
times within 10 ms, angles within 1 degree and ranges within 2 cm.

`floors.h` is the port of the barometer and landing logic
(`dashboard/telemetry.py`, `dashboard/landings.py`).

    python3 compare_floors.py ../../data/campaigns/*.zip --calib ../../calib/accel_calib_breakout.json

runs every recording through both and fails unless they confirm the same
floor changes, within 50 ms, and end with the same floor and stair counts.

Three deliberate differences from the dashboard: the wearable treats a break of
more than 100 ms in its samples as a gap, where the dashboard carries on up to
120 ms (two lost radio packets), so the comparisons run the dashboard code with
the wearable's limit; the route is limited to 600
breadcrumbs (guidance then stops with ROUTE FULL), and after a gap in the data
the filter keeps running with guidance stopped, where the dashboard stops the
track altogether.

## Differences from the Python code

- Timestamps stay double in both builds. A float cannot resolve 5 ms steps
  after a few minutes.
- `1 - cos(th)` in the rotation update is written as `2 sin^2(th/2)`.
- The rotation matrix is pulled back to orthonormal after every strapdown
  step. Without this the float build gains about 3e-4 of scale in 20 minutes.
- The alignment means use running sums, and the stance position sum stops once
  the stance has been booked (it is not read after that).
- The breadcrumb trail holds the last 512 stance positions; older ones are
  dropped.

In double these change the trajectory by less than 1e-9 m on the test data.
