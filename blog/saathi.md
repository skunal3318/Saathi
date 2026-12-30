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

> A firefighter-worn MYOSA system that knows where you are, which floor you are on, whether you have stopped moving, and how to get you back out.

---

## Acknowledgements

We thank the IEEE Sensors Council and the MYOSA team for the MYOSA platform and for selecting SAATHI for MYOSA 7.0. We are grateful to our faculty mentor, Dr. M. Vinoth Kumar (Department of ECE, SRM Institute of Science and Technology, Delhi-NCR Campus), whose two rounds of review changed the design in several places: the gateway at the command station, the way the barometer is used, and the fault handling.

**Team:** Kunal Yadav (navigation filter, firmware) and Janhavi Sharma (dashboard, data collection, validation), B.Tech CSE, SRMIST Delhi-NCR Campus.

---

## Overview

### The problem

India recorded 5,971 fire accidents and 5,888 fire deaths in 2024, about 16 a day (NCRB, *Accidental Deaths & Suicides in India 2024*). Inside a burning building, smoke cuts visibility to zero within minutes. GPS does not work indoors, and buildings have no positioning beacons. NIOSH firefighter fatality investigations repeatedly describe firefighters who lost the hoseline, became disoriented and could not find the exit. At the 2025 Gulzar Houz fire in Hyderabad, where 17 people died, fire services had to break a wall on the first floor before firefighting could begin.

A fire commander outside the building usually has only radio check-ins to know where each crew member is. If a firefighter collapses, the first question a rescue team asks is "where?", and often nobody knows.

### What SAATHI does

SAATHI (Self-contained Alert And Tracking for Hazardous Interiors) is a wearable built on the MYOSA Mini kit, in three parts:

- A **boot unit** on the shoe carries the kit's MPU6050 and BMP180 on a printed mount, wired to a small ESP32 board. At every step the foot is still on the ground for a moment. SAATHI uses that moment to cancel the velocity error of its inertial navigation, so it can follow the wearer's path with no external reference. The barometer confirms floor changes. Position, floor and the way back are all worked out on the shoe.
- A **wrist unit** carries the MYOSA motherboard, the APDS9960 (glove-operated controls) and the OLED display. It receives the boot unit's status by radio ten times a second, shows the distance to the entry, the floor and the return arrow, runs the man-down alarm and sounds the motherboard's buzzer.
- A **command station**, another ESP32 on a laptop's USB port, hears both units over ESP-NOW and draws the path, floor and alarm state on a live dashboard.

The proposal had the boot sensor on a cable to the wrist. The MYOSA organisers allowed an additional ESP32 as long as the MYOSA boards stay at the centre of the system, so the boot and the wrist are now joined by radio and nothing runs along the leg.

It needs no Wi-Fi network, no router and no power in the building, which is the normal state of a building on fire.

### Who it is for

Fire and rescue services, and anyone who has to work inside large buildings without visibility or infrastructure: mine rescue teams, disaster-response crews and industrial safety teams. SAATHI is a research prototype, not a certified PASS device. Its electronics and battery are not rated for fire temperatures.

<p align="center">
  <img src="saathi_architecture.png" width="800"><br/>
  <i>SAATHI architecture: wrist unit, boot unit and command station</i>
</p>

---

## Demo / Examples

### Images

<p align="center">
  <img src="saathi_cover.jpg" width="500"><br/>
  <i>SAATHI as worn: the wrist unit on the forearm, the boot unit over the toe, and the command station laptop with its radio gateway</i>
</p>

<p align="center">
  <img src="saathi_wrist_unit.jpg" width="800"><br/>
  <i>The wrist unit on its printed mount: OLED, APDS9960 gesture board and the MYOSA motherboard with its buzzer</i>
</p>

<p align="center">
  <img src="saathi_wrist_worn.jpg" width="380"><br/>
  <i>The wrist unit worn on the forearm: OLED nearest the elbow, the APDS9960 in the middle and the motherboard with its buzzer towards the hand</i>
</p>

<p align="center">
  <img src="saathi_boot_unit.jpg" width="500"><br/>
  <i>The boot unit: the MPU6050 and BMP180 boards on the printed mount over the toe, wired to the ESP32 board tied into the laces</i>
</p>

<p align="center">
  <img src="saathi_test_setup.jpg" width="800"><br/>
  <i>The wrist unit on the bench during the tests: MYOSA motherboard with the buzzer, the APDS9960 gesture board and the OLED, read by the laptop over USB</i>
</p>

<p align="center">
  <img src="saathi_oled_screens.png" width="800"><br/>
  <i>The wrist display, drawn on a laptop by the firmware's own drawing code: alignment, walking in, three return arrows, arrival at the entrance, pre-alarm and alarm</i>
</p>

<p align="center">
  <img src="saathi_oled_status.jpg" width="500"><br/>
  <i>The real display on the wrist unit before a walk: distance to the entry, floor, path length, breadcrumbs, height and temperature</i>
</p>

<p align="center">
  <img src="saathi_dashboard.png" width="800"><br/>
  <i>Command-station dashboard replaying a recorded walk: breadcrumbs along the outward path and the turn-back cue at the far end</i>
</p>

<p align="center">
  <img src="saathi_stair_run_c2.png" width="800"><br/>
  <i>Pilot stair run with a phone IMU: (a) foot trajectory, top view; (b) foot-INS height and barometer height against the nominal first-floor height</i>
</p>

### Videos

<p align="center">
  <video width="800" controls preload="metadata" playsinline>
    <source src="saathi_demo.mp4" type="video/mp4">
  </video><br/>
  <i>SAATHI demo (2 min 30 s, best viewed full screen): the two units, a walk and the guided return with the command station screen alongside, the floor count, pre-alarm with a gloved cancel, full alarm and reset, the fault screen, manual Mayday, and the measured results. The floor count is a replay of a stair run recorded on 25 December. The reset is a second alarm later in the same recording. The command station panel beside the Mayday is from an earlier Mayday on the same day. The sound is the wrist buzzer, filtered to its own band and amplified</i>
</p>

<p align="center">If the player does not load, open the file directly: <a href="saathi_demo.mp4">demo video</a>.</p>

<p align="center">
  <video width="400" controls>
    <source src="saathi_glove_swipes.mp4" type="video/mp4">
  </video><br/>
  <i>Glove trial: swipes over the gesture sensor with a leather glove, each one counted on the laptop</i>
</p>

<p align="center">If the player does not load, open the file directly: <a href="saathi_glove_swipes.mp4">swipe trial video</a>.</p>

<p align="center">
  <video width="400" controls>
    <source src="saathi_glove_holds.mp4" type="video/mp4">
  </video><br/>
  <i>Glove trial: three-second holds with the same glove</i>
</p>

<p align="center">If the player does not load, open the file directly: <a href="saathi_glove_holds.mp4">hold trial video</a>.</p>

---

## Features (Detailed)

### 1. Foot-mounted inertial navigation

**Zero-velocity updates.** The MPU6050 is sampled at 200 Hz with its widest ranges (±16 g, ±2000 °/s), because a foot strike saturates the default settings. A stance detector (a generalised likelihood ratio test over a ten-sample window of acceleration and angular rate) marks the instants when the foot is flat on the ground. The accelerometer was calibrated once from twelve resting poses, which brought the error in measured gravity down from 0.24 to 0.02 m/s². At each one an error-state extended Kalman filter is told that the velocity is zero. This is what keeps a low-cost IMU usable: position error grows with distance walked instead of with the cube of time.

**Heading without a magnetometer.** The kit has no magnetometer, and magnetometers are unreliable near building steel anyway. Heading is relative to the direction the wearer faces during the three-second alignment at the entry. Gyro bias is re-estimated whenever the foot rests for more than a second.

**A clean gyro from the kit.** On the first day the kit's MPU6050 showed gyro noise of up to 12.8 °/s at rest, with spikes of 71 °/s, far too much for a stance detector. We traced it to the I2C traffic itself: every transaction with the chip disturbed its gyro, and asking it for a data-ready flag between samples made it worse. The firmware now reads the chip exactly once every 5 ms on the ESP32's own clock, at 400 kHz, and the noise at rest is 0.2 to 0.4 °/s.

**The same filter on the wearable.** The filter was developed in Python on the laptop and then ported to C++ for the ESP32. Both versions were run over all our recordings: step, stair and floor counts are identical, and positions agree to within 0.02 mm in single precision. On the boot unit the sampling loop never waits for the filter: each IMU sample goes into a queue, and a separate task on the ESP32's second core runs the filter. The wearable therefore knows its own position even when the radio link to the command station is lost, which happened in several of our walks.

On the kit one filter update takes 0.23 ms (0.25 ms at worst) inside the full firmware with the radio running, against the 5 ms available between samples, and no sample was dropped in any recorded run. In the 29 runs where the laptop followed the whole walk, the position computed on the shoe and the position computed on the laptop ended within 12 cm of each other, and within 4 cm in the 20 runs recorded before the laptop was allowed to bridge two lost radio packets.

### 2. Floor detection

**Counting stairs, not integrating height.** Inertial height drifts by a few centimetres per step, so SAATHI treats any rise under 9 cm as level ground and counts stair steps instead. With one instrumented shoe, a person climbing normally lands that shoe on every second step; the software recognises this gait from the size of the rises and fills in the steps in between.

**Barometer confirmation.** The BMP180 is not fused into the position. After the wearer pauses on a landing, the pressure change has to agree with the counted stairs in direction and size before the floor number changes. A pressure change with no stairs does not count, so a door slam or a gust cannot move the wearer to another floor.

**Decided on the wearable.** This check runs on the boot unit itself, so the floor on the OLED is the confirmed one, with or without the command station. We ran the wearable's code and the command-station code over all 29 recordings from our earlier prototype: both confirmed the same 22 floor changes with the same stair counts.

**On the kit.** Thirteen runs up one flight of seven risers and back down, some placing the instrumented foot on every step and some climbing normally with alternating feet. The command station ended on the right floor in all 13. The wearable was right in 12: in one alternating-feet descent the pressure change fell just outside its acceptance window, and it stayed on the upper floor. Going up, both were right every time.

### 3. Man-down alarm

**PASS timing, on the wearable.** If the boot unit reports no motion for 20 s the wrist unit pre-alarms with one beep a second. At 30 s the full alarm sounds and is reported to the command station. The timing follows the PASS convention in NFPA 1970 (2024 edition). The full alarm is latched: movement does not silence it, only a deliberate reset does.

**Glove controls.** We use the proximity channel of the APDS9960, not its direction-sensing gestures. A gloved hand passing over the sensor produces one short reflection pulse whichever way it moves, which is all a cancel needs, and it takes only one register read every 20 ms. A swipe cancels a pre-alarm. Holding a hand over the sensor for three seconds asks for a Mayday, which must then be confirmed with a swipe or the button within five seconds, so a glove resting on the sensor cannot send one. The button is a backup for gloves that reflect infrared poorly.

**A fault is not a man-down.** If the IMU stops answering (a pulled cable, a power glitch) or the wrist unit stops hearing the boot unit, the display shows FAULT and the reason, the alarm timer is frozen, and the firmware keeps trying to bring the sensor back. A disconnected sensor is never read as a motionless firefighter.

**On the kit.** Over ten trials the pre-alarm came 20.3 to 20.6 s after the last movement of the shoe and the full alarm 30.3 to 30.6 s after it. Moving the shoe or swiping during the pre-alarm cancelled it, shaking the shoe during the full alarm did not silence it, a three-second hold cleared it, and pulling the IMU cable gave FAULT instead of an alarm.

The glove controls were tried with a bare hand, leather gloves and thick dark winter gloves, 50 swipes and 20 holds each. Every swipe was recognised in all three. The holds were 20 of 20 with both gloves and 19 of 20 with the bare hand, where the one miss was the tester not making the gesture. We did not have a structural firefighting glove to try.

To look for false triggers the wrist unit was worn for 30 minutes of ordinary desk work, with every swipe and hold the sensor recognised reported to the laptop. It recognised none, so nothing was cancelled and no Mayday was started by accident. Three deliberate swipes straight afterwards were all reported, which confirms the count.

**Sound level.** A phone sound meter 3 m from the wrist unit read 66 to 70 dB(A) during the alarm, over a background of 44 dB(A). Our target is 95 dB(A). A phone is not a calibrated meter, but the gap to the target is far larger than any calibration error, so the on-board buzzer serves for the bench and the next hardware step is a separate sounder.

### 4. Back-to-exit guidance

**Breadcrumbs.** On the way in, the wearable drops a breadcrumb every metre and at every bend of more than about 35 degrees. When the wearer asks for it (the button on the motherboard held for two seconds), the wrist unit sends the request to the boot unit and the breadcrumbs are followed in reverse, always aiming at the nearest one still ahead.

**An arrow on the wrist.** The OLED shows an arrow to the next breadcrumb, the turn in degrees, the distance to that breadcrumb and the straight-line distance to the exit. The arrow is relative to the instrumented foot and is refreshed each time that foot is flat on the ground, because that is the only moment the heading can be trusted; between steps the last arrow stays on screen. More than 2 m from the route the display says OFF ROUTE instead of pointing somewhere it cannot justify.

**The same answer in two places.** The command station runs the same guidance on the data it receives. We replayed a recorded walk through the wearable's C++ code and through the dashboard: both gave the same 19 cue changes, at the same times and angles.

**Limits.** Guidance covers the entry floor. Once a floor change is counted it stops and says so, since a breadcrumb trail drawn in two dimensions cannot lead someone down a staircase safely.

**On the kit.** Five runs on an L-shaped route of about 8.5 m: walk in, ask for the return from the wrist, then follow only the arrow. All five ended with NEAR START, 24 to 30 s after the request, with the toe 0.19 to 0.84 m from the tape at the entry (mean 0.49 m).

These five were the second attempt. In the first five only two reached NEAR START. A breadcrumb counted as reached only if the instrumented foot landed within 0.5 m of it, but that foot lands every 1.2 to 1.5 m, so it could step past a breadcrumb and be sent back for it; and the entry point had to be reached to within 0.5 m, which is tighter than the position estimate after a walk. The guide now aims at the nearest of the next three breadcrumbs, drops one once the foot is past it, and announces NEAR START within 1 m of the entry. Both sets of runs are in the repository.

### 5. Command station

**Live dashboard.** A gateway ESP32 hears both the boot unit and the wrist unit and forwards every packet to a Python dashboard that shows the track, floor, stair counts, barometer height, alarm state and the health of the radio link. The wearable's own position estimate arrives twice a second and is shown and logged next to the laptop's. Everything is recorded, and any recording can be replayed through the same software later.

**Honest about gaps.** If more than 120 ms of data is missing (three radio packets in a row), the dashboard stops the track and says so instead of drawing a path it cannot support.

### 6. Results so far

**On the MYOSA kit.** All runs below were made in December 2026 with the kit's own MPU6050 and BMP180 on the shoe and the kit's motherboard, APDS9960 and OLED as the wrist unit. Every recording, including the ones that went wrong, is in `data/kit_runs/` with a line in `run_log.csv`.

| Test | Runs | Result |
|---|---|---|
| One flight of 7 risers, up and back | 13 | right floor at the end: command station 13 of 13, wearable 12 of 13 |
| Man-down timing | 10 | pre-alarm 20.3 to 20.6 s, alarm 30.3 to 30.6 s after the last movement |
| Glove swipes: bare hand, leather, winter glove | 50 each | 50 of 50 recognised in each |
| Glove holds: bare hand, leather, winter glove | 20 each | 19, 20 and 20 recognised |
| False swipes or holds while worn at a desk | 30 minutes | none |
| Alarm level at 3 m, phone sound meter | 6 | 66 to 70 dB(A); our target was 95 |
| Straight walk, about 6.8 m out and back | 5 | back within 0.22 to 0.44 m of the start after about 13.6 m |
| L-shaped walk, about 8.5 m out and back | 5 | back within 0.09 to 0.44 m of the start after about 17 m |
| Rectangle 2.4 m by 1.04 m, five laps (about 34 m, 20 corners) | 9 | ended a mean 0.33 m from the start, 1.0 % of the distance; worst 0.56 m |
| Return by arrow, L-shaped route of about 8.5 m | 5 | NEAR START in all five, toe 0.19 to 0.84 m from the entry mark |
| Wearable against command station | 29 | final positions within 0.12 m, within 0.04 m in the first 20; no samples dropped |

The rectangle runs were four clockwise and five anticlockwise; a tenth was stopped by a loose IMU wire just before the end of its last lap and is not counted. The walking routes were laid out by eye, not with tape on the floor, so the route lengths are approximate and the return-to-start figures assume the wearer stopped where they began. What does not depend on that: six straight walks ended within 6 cm of each other at the far end, and the right-angle corner of the L came out at 89 to 90 degrees.

**Earlier results.** Before the kit arrived we built a prototype on breakout modules of the same chips (an ESP32 dev board with an MPU6050 and a BMP180 on the left shoe). These are development results on routes we know:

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

**Limits and next steps.**

- Everything was done by one wearer, on one staircase and in one home, and heading drifts with no correction. More wearers, other buildings and longer routes come next.
- Twelve recordings were cut short by a sensor fault. The boot unit's ESP32 is still held by the laces with jumper wires to the sensor boards, and a wire that moves is the likely cause. The firmware reports the fault instead of guessing; the fix is a fixed harness and an enclosure for the boot unit.
- The radio lost between 0.1 % and 1 % of packets. On the L route the laptop lost three packets in a row near the far end in every run and stopped its track, while the wearable's own navigation carried on.
- The buzzer is about 25 dB short of the level we wanted, so a separate sounder is the next hardware change.
- Return guidance has only been walked on one short route with a single corner, and the false-trigger check on the glove controls was 30 minutes seated at a desk. Longer routes with more turns, and a check while crawling and handling equipment, are the next tests to make.

---

## Usage Instructions

1. **Build the boot unit:** screw the MPU6050 and BMP180 boards to the printed mount (`hardware/boot_mount/`), join them with a JST cable, and wire the MPU6050 board to an ESP32 dev board: VCC to 3V3, GND to GND, SDA to GPIO21, SCL to GPIO22.
2. **Build the wrist unit:** connect the APDS9960 and OLED boards to the MYOSA motherboard with the JST cables.
3. **Flash** the boot firmware to the ESP32 dev board, the wrist firmware to the motherboard and the gateway firmware to the third ESP32 (see Installation).
4. **Wear** the boot unit with the mount tied flat over the laces so it cannot move, and the wrist unit on the forearm. Each runs from a USB power bank.
5. **Plug in** the gateway to the laptop and start the dashboard.
6. **Power on** both units and stand still at the entry, facing into the building. The OLED shows HOLD STILL for about three seconds, then 0.0m and F+0. The dashboard shows ALIGN, then counts barometer readings, then READY.
7. **Walk.** The OLED shows the distance to the entry point and the floor. The dashboard draws the track.
8. **Man-down:** stop moving and the unit pre-alarms at 20 s. Swipe a hand over the wrist sensor to cancel. At 30 s the full alarm sounds and the command station is told. Hold a hand over the sensor for 3 s to reset it.
9. **Manual Mayday:** hold a hand over the wrist sensor for 3 s, then swipe or press the button within five seconds to confirm.
10. **Return to exit:** stand still, hold the button on the motherboard for 2 s and follow the arrow on the OLED. It ends with NEAR START at the entry point.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Hardware | MYOSA Mini kit: motherboard (ESP32-WROOM-32E), MPU6050, BMP180, APDS9960, SSD1306 OLED |
| Add-on hardware | Two ESP32 dev boards (boot unit, USB gateway); 3D-printed PLA mounts for the shoe sensors and the wrist unit; USB power banks |
| Firmware | C++ (Arduino framework) on PlatformIO; register-level sensor drivers; Adafruit SSD1306 and GFX for drawing |
| Navigation | Error-state EKF with zero-velocity updates, GLRT stance detector, stair and floor logic |
| Radio | ESP-NOW broadcast with CRC-32 between boot unit, wrist unit and gateway, no router |
| Dashboard | Python, NumPy, Matplotlib, pyserial |
| Offline analysis | Python, NumPy, pandas, Matplotlib |

---

## Requirements / Installation

### Hardware

- MYOSA Mini kit (motherboard, MPU6050, BMP180, APDS9960, SSD1306)
- Two more ESP32 boards: one for the boot unit, one for the command-station gateway
- Four jumper wires for the boot unit, and the printed mount in `hardware/boot_mount/`
- USB cables, and a USB power bank for each of the two worn units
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
pio run -e boardtest -t upload   # optional, on the motherboard: checks every board in the kit
pio run -e boot -t upload        # ESP32 dev board on the shoe
pio run -e wrist -t upload       # MYOSA motherboard
pio run -e gateway -t upload     # ESP32 on the laptop
cd ..
```

### Run the dashboard

```bash
python3 tools/check_link.py --port /dev/ttyUSB0
python3 -u dashboard/saathi_dashboard.py --port /dev/ttyUSB0 --rise 1.32 --forward-deg -115
```

`--rise` is the height of one flight of stairs in metres in the building being used. `--forward-deg` is the angle between the sensor board and the toe of the shoe on our mount. With several boards plugged in, add `--upload-port` to each upload command and check which port the gateway is on.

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
│   ├── platformio.ini    environments: boardtest, boot, wrist, gateway and bench tools
│   ├── src/              firmware sources
│   ├── lib/              navigation filter, return guidance and alarm logic
│   ├── host_tests/       laptop tests of the alarm logic, OLED screens drawn on a laptop
│   └── test_host/        C++ navigation replay, compared with Python
├── dashboard/            live dashboard, replay, Python filter, tests
├── tools/                accelerometer calibration, link check, test runners
├── analysis/             offline analysis of the pilot recordings
├── calib/                accelerometer calibration
├── hardware/             printed shoe and wrist mounts (OpenSCAD and STL)
├── data/                 recorded runs; kit_runs/ holds the validation on the kit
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
