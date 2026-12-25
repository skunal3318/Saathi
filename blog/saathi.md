---
publishDate: 2027-01-08
title: "SAATHI: Indoor Tracking and Man-Down Alarm for Firefighters on MYOSA"
excerpt: "A foot-mounted inertial navigation wearable on the MYOSA Mini kit that tracks a firefighter's path and floor inside a smoke-filled building, raises a man-down alarm, and guides them back to the exit without GPS or any building infrastructure."
image: saathi_cover.jpg
tags:
  - firefighter-safety
  - indoor-navigation
  - inertial-sensing
  - sensor-fusion
  - myosa
---

<!-- TODO before submission: set publishDate to the actual submission date. -->

> A firefighter-worn MYOSA system that knows where you are, which floor you are on, whether you have stopped moving, and how to get you back out.

---

## Acknowledgements

We thank the IEEE Sensors Council and the MYOSA team for the MYOSA platform and for selecting SAATHI for MYOSA 7.0. We are grateful to our faculty mentor, Dr. M. Vinoth Kumar (Department of ECE, SRM Institute of Science and Technology, Delhi-NCR Campus), whose two rounds of review changed the design in several places: the gateway at the command station, the way the barometer is used, and the fault handling. We also thank SRMIST Delhi-NCR Campus for the use of its buildings for testing.

**Team:** Kunal Yadav (navigation filter, firmware) and Janhavi Sharma (dashboard, data collection, validation), B.Tech CSE, SRMIST Delhi-NCR Campus.

---

## Overview

### The problem

India recorded 5,971 fire accidents and 5,888 fire deaths in 2024, about 16 a day (NCRB, *Accidental Deaths & Suicides in India 2024*). Inside a burning building, smoke cuts visibility to zero within minutes. GPS does not work indoors, and buildings have no positioning beacons. NIOSH firefighter fatality investigations repeatedly describe firefighters who lost the hoseline, became disoriented and could not find the exit. At the 2025 Gulzar Houz fire in Hyderabad, where 17 people died, fire services had to break a wall on the first floor before firefighting could begin.

A fire commander outside the building usually has only radio check-ins to know where each crew member is. If a firefighter collapses, the first question a rescue team asks is "where?", and often nobody knows.

### What SAATHI does

SAATHI (Self-contained Alert And Tracking for Hazardous Interiors) is a wearable built on the MYOSA Mini kit, in three parts:

- A **boot pod** on the instep carries the MPU6050. At every step the foot is still on the ground for a moment. SAATHI uses that moment to cancel the velocity error of its inertial navigation, so it can follow the wearer's path with no external reference.
- A **wrist unit** carries the MYOSA motherboard, the BMP180 barometer (to confirm floor changes), the APDS9960 (glove-operated controls) and the OLED display. It works out the wearer's position on its own ESP32, shows the distance to the exit and the floor on the OLED, runs the man-down alarm and sounds the motherboard's buzzer.
- A **command station**, a second ESP32 on a laptop's USB port, receives the wearable's data over ESP-NOW and draws the path, floor and alarm state on a live dashboard.

It needs no Wi-Fi network, no router and no power in the building, which is the normal state of a building on fire.

### Who it is for

Fire and rescue services, and anyone who has to work inside large buildings without visibility or infrastructure: mine rescue teams, disaster-response crews and industrial safety teams. SAATHI is a research prototype, not a certified PASS device. Its electronics and battery are not rated for fire temperatures.

<p align="center">
  <img src="saathi_architecture.png" width="800"><br/>
  <i>SAATHI architecture: boot pod, wrist unit and command station</i>
</p>

---

## Demo / Examples

### Images

<!-- TODO: real photos, each in a block like the ones below. File names lowercase, no spaces, in this folder:
     saathi_cover.jpg (the worn system; also the cover image, REQUIRED),
     saathi_boot_pod.jpg, saathi_wrist_unit.jpg, saathi_oled_alarm.jpg -->

<p align="center">
  <img src="saathi_bench_wiring.png" width="800"><br/>
  <i>The MYOSA Mini kit as SAATHI uses it: four boards on the JST chain</i>
</p>

<p align="center">
  <img src="saathi_test_setup.jpg" width="800"><br/>
  <i>The wrist unit on the bench during the tests: MYOSA motherboard with the buzzer, the APDS9960 gesture board and the OLED, read by the laptop over USB</i>
</p>

<p align="center">
  <img src="saathi_oled_screens.png" width="800"><br/>
  <i>The wrist display, drawn on a laptop by the firmware's own drawing code: alignment, walking in, three return arrows, arrival at the entrance, pre-alarm and alarm</i>
</p>

<!-- TODO: replace or follow this with a photo of the real OLED once the kit is running. -->

<p align="center">
  <img src="saathi_dashboard.png" width="800"><br/>
  <i>Command-station dashboard replaying a recorded walk: breadcrumbs along the outward path and the turn-back cue at the far end</i>
</p>

<p align="center">
  <img src="saathi_stair_run_c2.png" width="800"><br/>
  <i>Pilot stair run with a phone IMU: (a) foot trajectory, top view; (b) foot-INS height and barometer height against the nominal first-floor height</i>
</p>

### Videos

<!-- TODO: saathi_demo.mp4 in this folder (local file, not a YouTube link), under three minutes:
     walk and return on the dashboard, man-down pre-alarm and glove cancel, full alarm, Mayday, floor change. -->

<p align="center">
  <video width="400" controls>
    <source src="saathi_glove_swipes.mp4" type="video/mp4">
  </video><br/>
  <i>Glove trial: swipes over the gesture sensor with a leather glove, each one counted on the laptop</i>
</p>

<p align="center">
  <video width="400" controls>
    <source src="saathi_glove_holds.mp4" type="video/mp4">
  </video><br/>
  <i>Glove trial: three-second holds with the same glove</i>
</p>

<p align="center">
  <video width="800" controls>
    <source src="saathi_demo.mp4" type="video/mp4">
  </video><br/>
  <i>SAATHI demo: live tracking, man-down alarm with glove cancel, and back-to-exit guidance</i>
</p>

---

## Features (Detailed)

### 1. Foot-mounted inertial navigation

**Zero-velocity updates.** The MPU6050 is sampled at 200 Hz with its widest ranges (±16 g, ±2000 °/s), because a foot strike saturates the default settings. A stance detector (a generalised likelihood ratio test over a ten-sample window of acceleration and angular rate) marks the instants when the foot is flat on the ground. At each one an error-state extended Kalman filter is told that the velocity is zero. This is what keeps a low-cost IMU usable: position error grows with distance walked instead of with the cube of time.

**Heading without a magnetometer.** The kit has no magnetometer, and magnetometers are unreliable near building steel anyway. Heading is relative to the direction the wearer faces during the three-second alignment at the entry. Gyro bias is re-estimated whenever the foot rests for more than a second.

**The same filter on the wearable.** The filter was developed in Python on the laptop and then ported to C++ for the ESP32. Both versions were run over all our recordings: step, stair and floor counts are identical, and positions agree to within 0.02 mm in single precision. On the wearable the sampling loop never waits for the filter: each IMU sample goes into a queue, and a separate task on the ESP32's second core runs the filter and hands the result to the display. The wearable therefore knows its own position even when the radio link to the command station is lost.

On our breakout prototype (an ESP32 dev board with the same processor) one filter update takes about 0.14 ms inside the full firmware with the radio running, against the 5 ms available between samples. On a recorded 4 m out-and-back walk the position computed on the shoe and the position computed on the laptop from the same samples agreed to about 2 cm, with no samples dropped.

<!-- TODO: repeat both measurements on the MYOSA motherboard and replace these numbers. -->

### 2. Floor detection

**Counting stairs, not integrating height.** Inertial height drifts by a few centimetres per step, so SAATHI treats any rise under 9 cm as level ground and counts stair steps instead. With one instrumented shoe, a person climbing normally lands that shoe on every second step; the software recognises this gait from the size of the rises and fills in the steps in between.

**Barometer confirmation.** The BMP180 is not fused into the position. After the wearer pauses on a landing, the pressure change has to agree with the counted stairs in direction and size before the floor number changes. A pressure change with no stairs does not count, so a door slam or a gust cannot move the wearer to another floor.

**Decided on the wearable.** This check runs on the wrist unit itself, so the floor on the OLED is the confirmed one, with or without the radio. We ran the wearable's code and the command-station code over all 29 of our recordings: both confirmed the same 22 floor changes with the same stair counts.

<!-- TODO: floor results on the kit, with the barometer on the wrist (docs/validation_plan.md, T3). -->

### 3. Man-down alarm

**PASS timing, on the wearable.** If the IMU sees no motion for 20 s the wrist unit pre-alarms with one beep a second. At 30 s the full alarm sounds and is reported to the command station. The timing follows the PASS convention in NFPA 1970 (2024 edition). The full alarm is latched: movement does not silence it, only a deliberate reset does.

**Glove controls.** We use the proximity channel of the APDS9960, not its direction-sensing gestures. A gloved hand passing over the sensor produces one short reflection pulse whichever way it moves, which is all a cancel needs, and reading one register every 20 ms leaves the shared I2C bus free for the IMU. A swipe cancels a pre-alarm. Holding a hand over the sensor for three seconds asks for a Mayday, which must then be confirmed with a swipe or the button within five seconds, so a glove resting on the sensor cannot send one. The button is a backup for gloves that reflect infrared poorly.

**A fault is not a man-down.** If the IMU stops answering (a pulled cable, a power glitch), the display shows FAULT and the reason, the alarm timer is frozen, and the firmware keeps trying to bring the sensor back. A disconnected sensor is never read as a motionless firefighter.

<!-- TODO: glove trial counts (leather, Nomex), and the measured buzzer level at 3 m. -->

### 4. Back-to-exit guidance

**Breadcrumbs.** On the way in, the wearable drops a breadcrumb every metre and at every bend of more than about 35 degrees. When the wearer asks for it (button held for two seconds), the breadcrumbs are followed in reverse.

**An arrow on the wrist.** The OLED shows an arrow to the next breadcrumb, the turn in degrees, the distance to that breadcrumb and the straight-line distance to the exit. The arrow is relative to the instrumented foot and is refreshed each time that foot is flat on the ground, because that is the only moment the heading can be trusted; between steps the last arrow stays on screen. More than 2 m from the route the display says OFF ROUTE instead of pointing somewhere it cannot justify.

**The same answer in two places.** The command station runs the same guidance on the data it receives. We replayed a recorded walk through the wearable's C++ code and through the dashboard: both gave the same 19 cue changes, at the same times and angles.

**Limits.** Guidance covers the entry floor. Once a floor change is counted it stops and says so, since a breadcrumb trail drawn in two dimensions cannot lead someone down a staircase safely.

<!-- TODO: add the result of the return trials on the kit (distance from the start mark at NEAR START, over the runs in docs/validation_plan.md). -->

### 5. Command station

**Live dashboard.** A gateway ESP32 forwards every packet to a Python dashboard that shows the track, floor, stair counts, barometer height, alarm state and the health of the radio link. The wearable's own position estimate arrives twice a second and is shown and logged next to the laptop's. Everything is recorded, and any recording can be replayed through the same software later.

**Honest about gaps.** If more than 120 ms of data is missing (three radio packets in a row), the dashboard stops the track and says so instead of drawing a path it cannot support.

### 6. Results so far

These results are from the prototype we built on breakout modules of the same chips while waiting for the kit: an ESP32 dev board with an MPU6050 and a BMP180 on the left shoe. They are development results on routes we know, not a validation.

<!-- TODO: add the same tables from the MYOSA kit once the runs are recorded, and keep these labelled as breakout-module results. -->

| Test | Runs | Result |
|---|---|---|
| Flat walk, 4 m out and back | 10 | ended a mean 0.33 m from the start mark |
| One flight of 7 risers, up and down | 11 | 7 up and 7 down counted in every run; all ended on the starting floor |
| Worst horizontal error on a stair run | 1 | 1.30 m from the start, with the step count still correct |
| Man-down timing | 1 | pre-alarm 20.0 s and alarm 30.0 s after arming |

Before any hardware arrived we tested the method with an iPhone 14 strapped to the instep, on two runs from the ground floor to the first floor and back:

| Run | Path (m) | Return to start, 3-D | Floor height, foot INS | Floor height, barometer |
|---|---|---|---|---|
| C1 | 16.0 | 0.73 m (4.6%) | 3.05 m | 2.77 m |
| C2 | 16.2 | 0.24 m (1.5%) | 3.25 m | 2.84 m |

The nominal floor height is 2.64 m. The inertial height depends strongly on the stance-detector threshold, which is the reason SAATHI confirms floors with the barometer.

What does not work well yet: heading drifts with no correction, the radio link has shown gaps, the stair logic has only seen one staircase, and the floor check has only been tried with the barometer on the shoe, not on a moving wrist.

---

## Usage Instructions

1. **Connect** the MPU6050, BMP180, APDS9960 and OLED boards to the MYOSA motherboard with the JST cables.
2. **Flash** the wearable firmware to the motherboard and the gateway firmware to the second ESP32 (see Installation).
3. **Wear** the boot pod flat on the instep, strapped so it cannot move, and the wrist unit on the forearm.
4. **Plug in** the gateway to the laptop and start the dashboard.
5. **Power on** the wrist unit and stand still at the entry, facing into the building. The OLED shows HOLD STILL for about three seconds, then 0.0m and F+0. The dashboard shows ALIGN, then counts barometer readings, then READY.
6. **Walk.** The OLED shows the distance to the entry point and the floor. The dashboard draws the track.
7. **Man-down:** stop moving and the unit pre-alarms at 20 s. Swipe a hand over the wrist sensor to cancel. At 30 s the full alarm sounds and the command station is told. Hold a hand over the sensor for 3 s to reset it.
8. **Manual Mayday:** hold a hand over the wrist sensor for 3 s, then swipe or press the button to confirm.
9. **Return to exit:** stand still, hold the button for 2 s and follow the arrow on the OLED. It ends with NEAR START at the entry point.

<!-- TODO: check steps 5 to 9 against the final firmware on the kit (screen texts, timings). -->

---

## Tech Stack

| Layer | Technology |
|---|---|
| Hardware | MYOSA Mini kit: motherboard (ESP32-WROOM-32E), MPU6050, BMP180, APDS9960, SSD1306 OLED |
| Add-on hardware | ESP32 dev board as USB gateway; vibration motor with 2N2222 driver; Li-ion cell with TP4056 charger and MT3608 boost converter |
| Firmware | C++ (Arduino framework) on PlatformIO; register-level sensor drivers; Adafruit SSD1306 and GFX for drawing |
| Navigation | Error-state EKF with zero-velocity updates, GLRT stance detector, stair and floor logic |
| Radio | ESP-NOW broadcast with CRC-32, no router |
| Dashboard | Python, NumPy, Matplotlib, pyserial |
| Offline analysis | Python, NumPy, pandas, Matplotlib |

---

## Requirements / Installation

### Hardware

- MYOSA Mini kit (motherboard, MPU6050, BMP180, APDS9960, SSD1306)
- A second ESP32 board for the command-station gateway
- USB-C data cable, and a USB power bank for the wearable
- Laptop with a USB port

### Software

- [PlatformIO](https://platformio.org/) (VS Code extension or CLI)
- Python 3.10 or newer with NumPy, Matplotlib, pandas and pyserial

### Clone and install

```bash
git clone https://github.com/skunal3318/Saathi.git
cd Saathi
pip install -r requirements.txt
```

On Ubuntu 24.04 use the system packages instead of pip:

```bash
sudo apt install -y python3-numpy python3-matplotlib python3-pandas python3-serial python3-tk
```

### Try it without hardware

```bash
python3 -m unittest discover -s dashboard
python3 dashboard/saathi_dashboard.py --replay data/replay_demo/walk_combined.csv --speed 1 --auto-return-m 3
make -C firmware/host_tests
make -C firmware/test_host test
```

### Flash the wearable and the gateway

```bash
cd firmware
pio run -e scan -t upload        # optional: check that all four boards answer
pio run -e wearable -t upload    # MYOSA motherboard
pio run -e gateway -t upload     # second ESP32
cd ..
```

### Run the dashboard

```bash
python3 tools/check_link.py --port /dev/ttyUSB0
python3 -u dashboard/saathi_dashboard.py --port /dev/ttyUSB0 --rise 1.32
```

`--rise` is the height of one flight of stairs in metres in the building being used.

### Reproduce the results

```bash
python3 analysis/analyse.py analysis data/phone_iphone14 results
python3 dashboard/validate.py data/campaigns/*.zip
```

---

## File Structure

```
Saathi/
├── blog/                 this blog and its images
├── firmware/
│   ├── platformio.ini    environments: scan, boardtest, wearable, gateway, navbench
│   ├── src/              firmware sources
│   ├── lib/              navigation filter, return guidance and alarm logic
│   ├── host_tests/       laptop tests of the alarm logic, OLED screens drawn on a laptop
│   └── test_host/        C++ navigation replay, compared with Python
├── dashboard/            live dashboard, replay, Python filter, tests
├── tools/                accelerometer calibration, link check, recording player
├── analysis/             offline analysis of the pilot recordings
├── calib/                accelerometer calibration
├── data/                 recorded runs
├── results/              metrics and figures
├── docs/                 bring-up guide, validation plan, hardware notes, data format, diagrams
├── requirements.txt
└── LICENSE
```

---

## License

This project is released under the MIT License. See `LICENSE` in the repository.

---

## Contribution Notes

Issues and pull requests are welcome at [github.com/skunal3318/Saathi](https://github.com/skunal3318/Saathi). Recorded walking and stair data from other buildings would help most, since our stair logic has only seen one staircase. Please do not use SAATHI in place of certified safety equipment.
