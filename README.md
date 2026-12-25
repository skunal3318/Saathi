# SAATHI

**Self-contained Alert And Tracking for Hazardous Interiors.** A wearable for
firefighters built on the MYOSA Mini kit: it tracks the wearer's path and floor
inside a building with no GPS, Wi-Fi or beacons, raises a man-down alarm, and
guides the wearer back along the path they came in by.

Entry for the IEEE International MYOSA Event 7.0 (IEEE Sensors Council), to be
demonstrated at IEEE APSCON 2027.

Team: Kunal Yadav (lead) and Janhavi Sharma, B.Tech CSE, SRM Institute of
Science and Technology, Delhi-NCR Campus. Faculty mentor: Dr. M. Vinoth Kumar,
Department of ECE.

SAATHI is a research prototype. It is not a certified PASS device and must not
be relied on for safety.

![Architecture](docs/diagrams/saathi_architecture.png)

## How it works

- A **boot pod** carries the MPU6050. The foot is still for a moment at every
  step. A stance detector finds those moments and an error-state Kalman filter
  uses them to cancel velocity error (zero-velocity updates), so position error
  grows with distance walked instead of with time.
- The **wrist unit** is the MYOSA motherboard with the BMP180, APDS9960 and
  OLED. The barometer confirms floor changes counted from stair steps. The
  proximity channel of the APDS9960 gives two glove gestures: a swipe and a
  three-second hold. The on-board buzzer and LED are the alarm outputs.
- The **command station** is a second ESP32 on a laptop. It receives the
  wearable's ESP-NOW packets and a Python dashboard draws the track, floor and
  alarm state.

## Status

| Part | State |
|---|---|
| 200 Hz IMU and 10 Hz barometer acquisition, ESP-NOW link, gateway | working on the MYOSA kit: 200 samples per second, largest gap about 6 ms, no packets lost on the bench |
| Navigation filter, stair and floor logic, breadcrumb return guidance | working in Python on the laptop, live and in replay |
| Navigation filter in C++ for the ESP32 | checked against the Python filter on 29 recordings; on an ESP32 it takes about 0.14 ms per sample inside the full firmware, against 5 ms available |
| Position computed on the wearable | working on the kit: on a recorded walk it agrees with the laptop to about 1 cm (`data/kit_walks`); earlier breakout prototype in `data/onboard_nav` |
| Distance, floor and return arrow on the wearable's own OLED | written; the code gives the same guidance cues as the dashboard on a recorded walk, and every screen is drawn and checked on the laptop; not yet run on the kit |
| Man-down alarm on the wearable (OLED, gestures, buzzer) | working on the kit on the bench: pre-alarm at 20 s, alarm at 30 s, cancelled by motion, gesture or button |
| Two-part wearable: boot unit (MPU6050, BMP180) and wrist unit (motherboard, OLED, APDS9960, buzzer) linked by ESP-NOW | working with the kit's boards on a printed shoe mount: on a 4 m out-and-back walk the return was started from the wrist and ended at NEAR START on both the wearable and the laptop (`data/kit_walks`) |
| Battery supply, vibration motor, louder alarm | designed, not built |

## Repository layout

```
blog/         project blog for the MYOSA submission
firmware/     PlatformIO project: scan, boardtest, wearable, boot, wrist, gateway, navbench
  src/          firmware sources
  lib/          saathi_nav (navigation filter, return guidance), saathi_logic (alarm and inputs)
  host_tests/   laptop tests of the alarm and input logic; draws the OLED screens
  test_host/    replay of recordings through the C++ navigation, compared with Python
dashboard/    live dashboard, replay, navigation filter in Python, tests
tools/        accelerometer calibration, link check, recording player
analysis/     offline analysis of the phone and early MPU6050 recordings
calib/        accelerometer calibration in use
profiles/     decoder settings for the dashboard
data/         recordings: phone pilot, MPU6050 runs, 16 December campaigns, on-board navigation walks, first kit walks
results/      metrics and figures produced from the data
docs/         bring-up guide, hardware notes, data format, diagrams
hardware/     printed shoe mount for the boot unit (OpenSCAD model and STL)
```

## Getting started

Ubuntu 24.04. Python packages come from apt because pip is locked on this
release:

```bash
sudo apt install -y python3-numpy python3-matplotlib python3-pandas python3-serial python3-tk
git clone https://github.com/skunal3318/Saathi.git
cd Saathi
```

On other systems: `pip install -r requirements.txt`. The firmware needs
[PlatformIO](https://platformio.org/).

### Without hardware

```bash
python3 -m unittest discover -s dashboard
python3 dashboard/saathi_dashboard.py --replay data/replay_demo/walk_combined.csv --speed 1 --auto-return-m 3
make -C firmware/host_tests
make -C firmware/test_host test
python3 firmware/test_host/compare_guide.py data/replay_demo/walk_combined.csv --return-at 32.4
```

The replay shows a recorded 4 m out-and-back walk, including the automatic
return guidance at the far end. The last command runs the same walk through
the C++ that runs on the wearable and checks that it gives the same cues.

To try the live dashboard with no hardware, play a recording as if it were a
wearable and start the dashboard on the port it prints:

```bash
python3 tools/fake_wearable.py data/replay_demo/walk_combined.csv
python3 -u dashboard/saathi_dashboard.py --port /dev/pts/N --rise 1.32
```

After one firmware build (`pio run -e wearable`, which downloads the graphics
library), the OLED screens can be drawn on the laptop from the firmware's own
drawing code:

```bash
make -C firmware/host_tests screens
python3 tools/screens_sheet.py firmware/host_tests/screens docs/diagrams/saathi_oled_screens.png
```

![OLED screens](docs/diagrams/saathi_oled_screens.png)

### With the MYOSA kit

Follow [docs/bringup.md](docs/bringup.md) step by step. In short:

```bash
cd firmware
pio run -e scan -t upload         # all four boards answer on I2C?
pio run -e boardtest -t upload    # every sensor, the buzzer, the button
pio run -e wearable -t upload     # wearable firmware on the MYOSA motherboard
pio run -e gateway -t upload      # on the second ESP32
cd ..
python3 tools/check_link.py --port /dev/ttyUSB0
python3 -u dashboard/saathi_dashboard.py --port /dev/ttyUSB0 --rise 1.32
```

Wiring and pins are in [docs/hardware.md](docs/hardware.md), the packet format
in [docs/protocol.md](docs/protocol.md).

## Using the wearable

| Action | Result |
|---|---|
| No movement for 20 s | PRE-ALARM: one beep a second |
| Swipe a hand over the sensor, or press the button | pre-alarm cancelled |
| No movement for 30 s | ALARM: latched, continuous tone, reported to the command station |
| Hold a hand over the sensor for 3 s, or hold the button for 2 s | resets a latched alarm |
| From normal state, hold a hand over the sensor for 3 s | MAYDAY? prompt for 5 s |
| Swipe or press during the prompt | MAYDAY: latched and reported |
| From normal state, hold the button for 2 s | starts back-to-exit guidance on the OLED and tells the command station |

In normal state the OLED shows the straight-line distance to the entrance,
the floor, the path walked and the number of breadcrumbs. During the return
it shows an arrow to the next breadcrumb with the turn in degrees, the
distance to that breadcrumb and the distance to the exit. The floor number
changes only after a pause of about four seconds on a landing, when the stair
steps counted by the foot sensor and the pressure change agree. A return
request that cannot be met says why at the bottom of the screen. The arrow is
relative to the instrumented foot and is updated each time that foot is on
the ground. Guidance works on the entry floor; once a floor change is
counted it stops and says so.

A sensor or cable fault shows FAULT with the reason and freezes the alarm
timer. A disconnected sensor never counts as a motionless wearer.

Dashboard keys: `B` return guidance, `C` cancel pre-alarm, `M` then `Y` Mayday,
`X` clear alert, `R` reset track, `Q` quit.

## Results so far

All numbers below are from the breakout-module prototype (ESP32 dev board,
MPU6050 and BMP180 modules on the left shoe). They are development results on
routes we know, not a validation.

**Phone pilot** (iPhone 14 on the instep, two runs, ground to first floor and
back):

| Run | Path | Return to start, 3-D | Floor height, foot INS | Floor height, barometer |
|---|---|---|---|---|
| C1 | 16.0 m | 0.73 m (4.6%) | 3.05 m | 2.77 m |
| C2 | 16.2 m | 0.24 m (1.5%) | 3.25 m | 2.84 m |

Nominal floor height 2.64 m.

**16 December campaign** (29 recordings, replayed with the current software;
`results/campaign_replay_v2_5.csv`):

- Ten flat out-and-back walks of about 4 m each way ended a mean 0.33 m from
  the start mark.
- All eleven stair recordings (one flight of seven risers, up and down) were
  counted as seven up and seven down and ended on the starting floor. Four of
  them were climbed with alternating feet, where the single instrumented shoe
  lands on every second step and the missing steps are inferred.
- The worst stair run ended 1.30 m from its start horizontally although its
  step count was right.
- Man-down timing in replay: pre-alarm 20.0 s and alarm 30.0 s after the timer
  was armed, with the shoe left still.

**C++ filter against Python** (`firmware/test_host`): step, stair and floor
counts identical on every recording; position within 0.02 mm in single
precision. The return guidance in C++ gives the same 19 cue changes as the
dashboard on the recorded demo walk, at the same times and angles. The floor
logic in C++ (`compare_floors.py`) confirms the same 22 floor changes as the
dashboard over the 29 campaign recordings, with the same stair counts.

Reproduce:

```bash
python3 analysis/analyse.py analysis data/phone_iphone14 results
python3 dashboard/validate.py data/campaigns/*.zip > results/campaign_replay_v2_5.csv
make -C firmware/test_host
python3 firmware/test_host/compare_nav.py data/campaigns/*.zip
python3 firmware/test_host/compare_floors.py data/campaigns/*.zip
```

## Known limitations

- Heading is relative and drifts. There is no magnetometer in the kit and no
  heading correction yet.
- The radio link has shown gaps and one failed start. The dashboard stops
  tracking on any gap longer than 120 ms (three packets lost in a row)
  instead of guessing. The wearable's own navigation does not depend on the
  radio and is not affected.
- The stair logic has only been tried on one staircase.
- A step much shorter than the others can be missed: a rise under 9 cm counts
  as level ground. The floor is still confirmed, because that needs the steps
  and the pressure change to agree in total, not every step to be counted.
- The barometer has been tested on the shoe, not yet on the wrist with arm
  movement.
- The on-board navigation has run on the breakout prototype for one short
  walk. It has not yet run on the MYOSA motherboard or with the OLED attached.
- The floor check on the wearable gives the same result as the laptop on all
  our stair recordings, but those have the barometer on the shoe. On the kit
  it sits on the wrist, where arm movement will add pressure noise.
- The wearable has to be told the height of one flight of stairs in the
  building (`-D FLIGHT_RISE_M=...`, default 1.32 m), as the dashboard is with
  `--rise`.
- Return guidance covers one floor and one return per session.
- After a break in the sensor data the wearable keeps counting distance but
  marks its position as unreliable and stops guidance. Within the first metre
  of a walk it lines up again instead.

## Licence

MIT, see [LICENSE](LICENSE).
