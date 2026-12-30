# SAATHI

**Self-contained Alert And Tracking for Hazardous Interiors.** A wearable for
firefighters built on the MYOSA Mini kit. It tracks the wearer's path and
floor inside a building with no GPS, Wi-Fi or beacons, raises a man-down
alarm, and guides the wearer back along the path they came in by.

<p align="center">
  <img src="blog/saathi_cover.jpg" width="420" alt="SAATHI worn on the forearm and the shoe">
</p>

- **Project blog:** [blog/saathi.md](blog/saathi.md)
- **Demo video (2 min 30 s):** [blog/saathi_demo.mp4](blog/saathi_demo.mp4)

Entry for the IEEE International MYOSA Event 7.0 (IEEE Sensors Council).

Team: Kunal Yadav (navigation filter, firmware) and Janhavi Sharma (dashboard,
data collection, validation), B.Tech CSE, SRM Institute of Science and
Technology, Delhi-NCR Campus. Faculty mentor: Dr. M. Vinoth Kumar, Department
of ECE.

SAATHI is a research prototype. It is not a certified PASS device and must
not be relied on for safety.

## How it works

![The boot unit, the wrist unit and the command station](docs/diagrams/saathi_architecture.png)

- The **boot unit** is an ESP32 dev board with the kit's MPU6050 and BMP180 on
  a printed shoe mount. The foot is still for a moment at every step. A stance
  detector finds those moments and an error-state Kalman filter uses them to
  cancel the velocity error that has built up (a zero-velocity update), so the
  position error grows with the distance walked instead of with the cube of
  time. Stair steps are counted from the foot, and the barometer has to agree
  before the floor number changes. Position, floor and the way back are all
  worked out on the shoe.
- The **wrist unit** is the MYOSA motherboard with the APDS9960, the OLED and
  the kit's buzzer. It hears the boot unit ten times a second, shows the
  distance to the entry, the floor and the return arrow, and runs the man-down
  alarm. The proximity channel of the APDS9960 gives two glove gestures: a
  swipe and a three-second hold.
- The **command station** is a third ESP32 on a laptop's USB port. It receives
  both units, and a Python dashboard draws the track, floor and alarm state
  and records every run.

The three talk by ESP-NOW. No router or network is needed.

## Status

Everything below runs on the MYOSA kit. The measurements were made in
December 2026 by one wearer, on one staircase, in one home.

| Part | State |
|---|---|
| 200 Hz IMU and 10 Hz barometer sampling, navigation filter on the boot unit | working; one filter update takes 0.23 ms on average against the 5 ms available, and no sample was dropped in any recorded run |
| Floor detection | working on one staircase; see the results |
| Man-down alarm, glove controls, manual Mayday, fault screen | working |
| Return arrow on the wrist | working on one short route with a single corner |
| Command-station dashboard, recording and replay | working; it stops its track when three radio packets in a row are lost |
| Alarm loudness | below target: 66 to 70 dB(A) at 3 m against 95 dB(A) |
| Battery supply, enclosure and fixed harness for the boot unit, separate sounder | not built; both units run from USB power banks |

## Results

Measured on the kit. Every recording, including the ones that went wrong, is
in [data/kit_runs](data/kit_runs) with a line in `run_log.csv`.

| Test | Runs or duration | Result |
|:---|:---:|:---|
| One flight of 7 risers, up and back down (one run up only) | 13 | right floor at the end: command station 13 of 13, boot unit 12 of 13 |
| Man-down timing | 10 | pre-alarm 20.3 to 20.6 s, alarm 30.3 to 30.6 s after the last movement |
| Glove swipes: bare hand, leather glove, winter glove | 50 each | 50 of 50 recognised with each |
| Glove holds: bare hand, leather glove, winter glove | 20 each | 19 of 20, 20 of 20 and 20 of 20 recognised |
| False swipes or holds while worn at a desk | 30 minutes | none |
| Alarm level at 3 m, phone sound meter | 6 | 66 to 70 dB(A); our target is 95 dB(A) |
| Straight walk, about 6.8 m out and back | 5 | back within 0.22 to 0.44 m of the start |
| L-shaped walk, about 8.5 m out and back | 5 | back within 0.09 to 0.44 m of the start |
| Rectangle 2.4 m by 1.04 m, five laps (about 34 m) | 9 | ended a mean 0.33 m from the start, 1.0 % of the distance; worst 0.56 m |
| Return by arrow, L-shaped route of about 8.5 m | 5 | NEAR START in all five, toe 0.19 to 0.84 m from the entry mark |
| Boot unit against command station | 35 | final positions within 0.04 m in the first 20 and within 0.12 m in 33; worst 0.26 m; no samples dropped |

The walking routes were laid out by eye, so the route lengths are approximate.
The blog gives the detail behind each line, the earlier results from the
breakout-module prototype and the phone pilot, and what went wrong.

## Known limitations

- One wearer, one staircase, one home. Heading is relative and drifts: the kit
  has no magnetometer and there is no heading correction.
- Ten recordings ended in a sensor fault that we did not intend, six of them
  on the stairs. The boot unit's ESP32 is held by the laces with jumper wires
  to the sensor boards, and a wire that moves is the likely cause. The
  firmware shows FAULT when this happens.
- The radio lost about 0.5 % of packets overall, and 2.5 % in the worst
  counted run. The dashboard stops tracking on any gap longer than 120 ms. The
  boot unit's own navigation does not depend on the radio.
- The buzzer is 25 to 29 dB short of the level we wanted.
- Return guidance covers one floor and one return per session, and has only
  been walked on one short route. Once the wearer starts up or down stairs it
  stops and says so.
- A rise under 9 cm counts as level ground, so a very short step can be
  missed. The floor is still confirmed, because that needs the steps and the
  pressure change to agree in total.
- The boot unit has to be told the height of one flight of stairs in the
  building (`-D FLIGHT_RISE_M=...`, default 1.32 m), as the dashboard is with
  `--rise`.
- After a break in the sensor data the boot unit keeps counting distance but
  marks its position as unreliable and stops guidance.
- The false-trigger check on the glove controls was 30 minutes seated at a
  desk, and we did not have a structural firefighting glove to try.

## Getting started

```bash
git clone https://github.com/skunal3318/Saathi.git
cd Saathi
pip install -r requirements.txt
```

On Ubuntu 24.04 use the system packages instead of pip:

```bash
sudo apt install -y python3-numpy python3-matplotlib python3-pandas python3-serial python3-tk
```

The firmware needs [PlatformIO](https://platformio.org/).

### Without hardware

```bash
python3 -m unittest discover -s dashboard
python3 dashboard/saathi_dashboard.py --replay data/replay_demo/walk_combined.csv \
    --speed 1 --auto-return-m 3
make -C firmware/host_tests
make -C firmware/test_host all test
python3 firmware/test_host/compare_guide.py data/replay_demo/walk_combined.csv --return-at 32.4
```

The replay shows a recorded 4 m out-and-back walk, including the return
guidance at the far end. The two `make` commands build the laptop versions of the
firmware code and run the tests of the alarm logic and of the return guidance. The last command runs the
same walk through the boot unit's C++ code and through the dashboard, and
checks that both give the same guidance cues.

To try the live dashboard with no hardware, play a recording as if it were a
wearable and start the dashboard on the port it prints:

```bash
python3 tools/fake_wearable.py data/replay_demo/walk_combined.csv
python3 -u dashboard/saathi_dashboard.py --port /dev/pts/N --rise 1.32
```

### With the MYOSA kit

Wiring is in [docs/hardware.md](docs/hardware.md) and the step-by-step
bring-up in [docs/bringup.md](docs/bringup.md). In short:

```bash
cd firmware
pio run -e boardtest -t upload   # optional: checks every board in the kit
pio run -e boot -t upload        # ESP32 dev board on the shoe
pio run -e wrist -t upload       # MYOSA motherboard
pio run -e gateway -t upload     # ESP32 on the laptop
cd ..
python3 tools/check_link.py --port /dev/ttyUSB0
python3 -u dashboard/saathi_dashboard.py --port /dev/ttyUSB0 \
    --rise 1.32 --forward-deg -115
```

With several boards plugged in, add `--upload-port` to each upload command.
`--rise` is the height of one flight of stairs in metres. `--forward-deg` is
the angle between the sensor board and the toe of the shoe on our mount.

### Reproducing the earlier results

The prototype campaign of 16 December and the phone pilot can be re-run from
the recordings:

```bash
python3 analysis/analyse.py analysis data/phone_iphone14 results
python3 dashboard/validate.py data/campaigns/*.zip
python3 firmware/test_host/compare_nav.py data/campaigns/*.zip --calib calib/accel_calib_breakout.json
python3 firmware/test_host/compare_floors.py data/campaigns/*.zip --calib calib/accel_calib_breakout.json
```

The kit results are read from `data/kit_runs/run_log.csv` and the
`_wearable.csv` and `_health.csv` files beside each recording.
`python3 tools/plot_loop_runs.py` draws the rectangle runs.

## Using the wearable

| Action | Result |
|---|---|
| No movement for 20 s | PRE-ALARM: one beep a second |
| Swipe a hand over the sensor, or press the button | pre-alarm cancelled |
| No movement for 30 s | ALARM: latched, pulsed tone, reported to the command station |
| Hold a hand over the sensor for 3 s, or hold the button for 2 s | resets a latched alarm |
| From the normal state, hold a hand over the sensor for 3 s | MAYDAY? prompt for 5 s |
| Swipe or press during the prompt | MAYDAY: latched and reported |
| From the normal state, hold the button for 2 s | starts back-to-exit guidance |

If the IMU stops answering or the wrist unit stops hearing the boot unit, the
display shows FAULT with the reason and the alarm timer is frozen, so a
disconnected sensor does not count as a motionless wearer.

Dashboard keys: `B` return guidance, `C` cancel pre-alarm, `M` then `Y`
Mayday, `X` clear alert, `R` reset track, `Q` quit.

## Repository layout

```text
blog/         project blog, photos and demo video
firmware/     PlatformIO project: boot, wrist, gateway and bench tools
  src/          firmware sources
  lib/          saathi_nav (navigation filter, return guidance), saathi_logic (alarm and inputs)
  host_tests/   laptop tests of the alarm and input logic; draws the OLED screens
  test_host/    replay of recordings through the C++ navigation, compared with Python
dashboard/    live dashboard, replay, navigation filter in Python, tests
tools/        accelerometer calibration, link check, test runners, plots
analysis/     offline analysis of the phone and early MPU6050 recordings
calib/        accelerometer calibration: kit sensor, and the earlier breakout sensor
profiles/     decoder settings for the dashboard
data/         recordings; kit_runs/ holds the validation on the kit
results/      metrics and figures produced from the data
docs/         bring-up guide, hardware notes, data format, validation plan, diagrams
hardware/     printed shoe and wrist mounts (OpenSCAD and STL)
```

## Licence

MIT, see [LICENSE](LICENSE).
