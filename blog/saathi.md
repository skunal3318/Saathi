---
publishDate: 2027-01-08
title: "SAATHI: Indoor Tracking and Man-Down Alarm for Firefighters on MYOSA"
excerpt: "A foot-mounted inertial navigation wearable on the MYOSA Mini kit, built for firefighters. It follows the wearer's path and floor with no GPS or building infrastructure, raises a man-down alarm and points the way back to the entry. On the kit it closed a 34 m indoor loop to within 0.33 m on average."
image: saathi_cover_wide.jpg
tags:
  - firefighter-safety
  - indoor-navigation
  - inertial-sensing
  - sensor-fusion
  - myosa
---

> A wearable for firefighters, built on the MYOSA Mini kit, that tracks position and floor indoors, raises a man-down alarm and guides the wearer back to the entry.

---

## Acknowledgements

We thank the IEEE Sensors Council and the MYOSA team for the MYOSA platform and for selecting SAATHI for MYOSA 7.0. We are grateful to our faculty mentor, Dr. M. Vinoth Kumar (Department of ECE, SRM Institute of Science and Technology, Delhi-NCR Campus), whose two rounds of review changed the design in several places: the receiver at the command station, the way the barometer is used, and the fault handling.

**Team:** Kunal Yadav (navigation filter, firmware) and Janhavi Sharma (dashboard, data collection, validation), B.Tech CSE, SRMIST Delhi-NCR Campus.

---

## Overview

### The problem

Inside a burning building, smoke can cut visibility to almost nothing within minutes. GPS does not work indoors, and buildings have no positioning beacons. Investigation reports of firefighter deaths describe, again and again, firefighters who lost the hoseline, became disoriented and could not find the way out [6].

A fire commander outside the building usually has only radio check-ins to know where each crew member is. If a firefighter collapses, the first question a rescue team asks is "where?", and often nobody knows. The motion alarm that firefighters carry, the PASS device (Personal Alert Safety System), tells people nearby that someone is down. It does not tell the commander where.

The scale of the problem in India is large. The country recorded 5,971 fire accidents and 5,888 fire deaths in 2024, about 16 a day [1]. At the 2025 Gulzar Houz fire in Hyderabad, where 17 people died, the fire service said afterwards that visibility inside was near zero and that a wall had to be broken on the first floor before firefighting could begin [7].

### What SAATHI does

SAATHI (Self-contained Alert And Tracking for Hazardous Interiors) is a wearable built on the MYOSA Mini kit, in three parts:

- A **boot unit** on the shoe carries the kit's MPU6050 and BMP180 on a printed mount, wired to a small ESP32 board. It tracks the wearer by inertial navigation, which means working out movement from acceleration and rotation alone. With a low-cost sensor the error grows very quickly. But at every step the foot rests on the ground for a moment, and in that moment its velocity is known to be zero. SAATHI uses each of those moments to remove the error that has built up, so it can follow the wearer's path with no external reference. The barometer confirms floor changes. Position, floor and the way back are all worked out on the shoe.
- A **wrist unit** carries the MYOSA motherboard, the APDS9960 (glove-operated controls), the OLED display and the kit's buzzer. It receives the boot unit's status by radio ten times a second, shows the distance to the entry, the floor and the return arrow, and runs the man-down alarm.
- A **command station**, a third ESP32 acting as a gateway on a laptop's USB port, hears both units over ESP-NOW, a radio protocol that lets ESP32 boards talk to each other directly with no router. A dashboard on the laptop draws the path, floor and alarm state.

<p align="center">
  <img src="saathi_architecture.png" width="800" alt="The boot unit, the wrist unit and the command station, with the links between them"><br/>
  <i>The three parts of SAATHI and what travels between them. Everything the wearer depends on is decided on the two worn units; the command station displays and records</i>
</p>

The whole system needs no Wi-Fi network, no router and no power in the building. A building on fire usually has none of them.

In our proposal the boot sensor was on a cable to the wrist. The MYOSA organisers allowed an additional ESP32 as long as the MYOSA boards stay at the centre of the system, so the boot and the wrist are now joined by radio and nothing runs along the leg.

### What we have measured

All of these were measured on the kit, by one wearer, in one home:

- a 34 m loop with 20 corners closed to a mean of 0.33 m, which is 1.0 % of the distance;
- the right floor after a flight of stairs in 13 of 13 runs at the command station and 12 of 13 on the boot unit;
- the man-down pre-alarm and alarm within 0.6 s of the 20 s and 30 s they are set to;
- five of five returns to the entry by following the arrow on the wrist.

The details are in section 6 below and the limits in section 7.

### What is new here

Foot-mounted inertial navigation with zero-velocity updates is an established research method [3][4][5]. Our contribution is to make all of it run on a student kit. The filter, the floor decision and the return guidance all execute on the ESP32 on the shoe, using the kit's own MPU6050 and BMP180. The result is tied to a man-down alarm with PASS-style timing and to glove controls on the kit's APDS9960.

| Approach | Tells the commander where | Needs equipment in the building | Notes |
|:---|:---:|:---:|:---|
| PASS device [2] | no, sound only | no | certified and heat-rated |
| Radio anchors or beacons | yes | yes | accurate where anchors have been placed |
| Foot-mounted inertial research units [4] | yes | no | purpose-built sensor hardware |
| SAATHI | yes, relative to the entry | no | kit sensors; a research prototype, not heat-rated |

Every board in the kit has a job:

| Kit board | Where | What we use it for |
|:---|:---|:---|
| MPU6050 | boot | acceleration and angular rate at 200 Hz, for stance detection and navigation |
| BMP180 | boot | pressure at 10 Hz, to confirm a floor change counted from the stairs |
| APDS9960 | wrist | its proximity channel, for a gloved swipe and a three-second hold |
| SSD1306 OLED | wrist | distance to the entry, floor, return arrow, alarm and fault screens |
| Motherboard (ESP32) | wrist | alarm logic, radio, the buzzer and the control button |

### Who it is for

Fire and rescue services, and anyone who has to work inside large buildings without visibility or infrastructure: mine rescue teams, disaster-response crews and industrial safety teams. SAATHI is a research prototype, not a certified PASS device. Its electronics and battery are not rated for fire temperatures.

---

## Demo / Examples

### Images

<p align="center">
  <img src="saathi_cover.jpg" width="500" alt="SAATHI worn on the forearm and the shoe"><br/>
  <i>SAATHI as worn: the wrist unit on the forearm, the boot unit over the toe, and the command-station laptop with its radio gateway</i>
</p>

<p align="center">
  <img src="saathi_wrist_unit.jpg" width="800" alt="The wrist unit on its printed mount"><br/>
  <i>The wrist unit on its printed mount: OLED, APDS9960 gesture board and the MYOSA motherboard with its buzzer</i>
</p>

<p align="center">
  <img src="saathi_wrist_worn.jpg" width="300" alt="The wrist unit worn on the forearm"><br/>
  <i>The wrist unit worn on the forearm, with the OLED nearest the elbow and the buzzer towards the hand</i>
</p>

<p align="center">
  <img src="saathi_boot_unit.jpg" width="450" alt="The boot unit on the shoe"><br/>
  <i>The boot unit: the MPU6050 and BMP180 boards on the printed mount over the toe, wired to the ESP32 board tied into the laces</i>
</p>

<p align="center">
  <img src="saathi_oled_status.jpg" width="500" alt="The status screen on the wrist unit"><br/>
  <i>The display on the wrist unit before a walk: distance to the entry, floor, path length, breadcrumbs, height and temperature</i>
</p>

<p align="center">
  <img src="saathi_oled_screens.png" width="800" alt="The screens of the wrist display"><br/>
  <i>The screens of the wrist display, drawn on a laptop by the firmware's own drawing code: alignment, walking in, three return arrows, arrival at the entry, pre-alarm and alarm</i>
</p>

<p align="center">
  <img src="saathi_dashboard.png" width="800" alt="The command-station dashboard"><br/>
  <i>Command-station dashboard replaying a return run on the L-shaped route: the breadcrumbs laid on the way in, and NEAR START back at the entry</i>
</p>

<p align="center">
  <img src="saathi_loop_runs.png" width="800" alt="Tracks of the nine rectangle runs"><br/>
  <i>The nine counted rectangle runs on the kit, five laps each, as computed on the boot unit and logged twice a second</i>
</p>

<p align="center">
  <img src="saathi_stair_run_c2.png" width="800" alt="Plots of a pilot stair run"><br/>
  <i>Pilot stair run with a phone IMU, before the kit arrived: (a) foot trajectory, top view; (b) inertial height and barometer height against the first-floor height</i>
</p>

<p align="center">
  <img src="saathi_test_setup.jpg" width="450" alt="The wrist electronics on the bench"><br/>
  <i>Bench test of the wrist electronics before they went onto the mount</i>
</p>

### Videos

<p align="center">
  <video width="800" controls preload="metadata" playsinline>
    <source src="saathi_demo.mp4" type="video/mp4">
  </video><br/>
  <i>SAATHI demo, 2 min 30 s, best viewed full screen</i>
</p>

<p align="center">If the player does not load, open the file directly: <a href="saathi_demo.mp4">demo video</a>.</p>

The video shows the two units, a walk and the guided return with the command-station screen alongside, the floor count, a pre-alarm cancelled with a glove, the full alarm and its reset, the fault screen, a manual Mayday and the measured results. Three parts are not continuous with the rest. The floor count is a replay of a stair run recorded on 25 December. The reset is a second alarm later in the same recording. The command-station panel beside the Mayday is from an earlier Mayday on the same day. The sound is the wrist buzzer, filtered to its own band and amplified.

<p align="center">
  <video width="640" controls preload="metadata" playsinline>
    <source src="saathi_glove_swipes.mp4" type="video/mp4">
  </video><br/>
  <i>Glove trial: swipes over the gesture sensor with a leather glove, each one counted on the laptop</i>
</p>

<p align="center">If the player does not load, open the file directly: <a href="saathi_glove_swipes.mp4">swipe trial video</a>.</p>

<p align="center">
  <video width="640" controls preload="metadata" playsinline>
    <source src="saathi_glove_holds.mp4" type="video/mp4">
  </video><br/>
  <i>Glove trial: three-second holds with the same glove</i>
</p>

<p align="center">If the player does not load, open the file directly: <a href="saathi_glove_holds.mp4">hold trial video</a>.</p>

---

## Features (Detailed)

### 1. Foot-mounted inertial navigation

**Zero-velocity updates.** Inertial navigation finds position by integrating acceleration twice, so a small sensor error grows very quickly. A sensor on the foot has one advantage: in every step there is a short phase, called stance, when the foot is flat on the ground and its velocity is known to be zero. SAATHI finds each stance phase and uses it to correct the navigation.

The stance detector is a generalised likelihood ratio test (GLRT) [5]. It takes the last ten samples of acceleration and angular rate, which is 50 ms, and tests whether they look like a sensor at rest: gravity only and no rotation. When they do, an error-state extended Kalman filter is told that the velocity is zero. This kind of filter does not estimate the position itself. It estimates the errors that have built up in position, velocity and orientation, and removes them. The correction is called a zero-velocity update (ZUPT), and it is what keeps a low-cost IMU usable: position error grows with distance walked instead of with the cube of time [3][4].

The MPU6050 is sampled at 200 Hz with its widest ranges (±16 g, ±2000 °/s), because a foot strike saturates the default settings. The accelerometer was calibrated once from twelve resting poses, which brought the error in measured gravity down from 0.24 to 0.02 m/s².

**Heading without a magnetometer.** The kit has no magnetometer, and magnetometers are unreliable near building steel anyway. Heading is relative to the direction the wearer faces during the three-second alignment at the entry. Gyro bias is re-estimated whenever the foot rests for more than a second.

**Gyro noise on the kit.** On the first day the kit's MPU6050 showed gyro noise of up to 12.8 °/s at rest, with spikes of 71 °/s, far too much for a stance detector. We traced it to the I2C traffic itself: every transaction with the chip disturbed its gyro, and asking it for a data-ready flag between samples made it worse. The firmware now reads the chip exactly once every 5 ms, timed by the ESP32's own clock, with the I2C bus at 400 kHz, and the noise at rest is 0.2 to 0.4 °/s.

**Running the filter on the ESP32.** The filter was developed in Python on the laptop and then ported to C++ for the ESP32. To check the port we ran both versions over the same recorded sensor data, the 29 recordings from our earlier prototype. Step, stair and floor counts are identical, and positions agree to within 0.03 mm, with the C++ version in single precision.

On the boot unit the sampling loop never waits for the filter. Each IMU sample goes into a queue, and a separate task on the ESP32's second core runs the filter. One update takes 0.23 ms on average inside the full firmware with the radio running, and at most 0.43 ms averaged over any one second (during return guidance), against the 5 ms available between samples. No sample was dropped in any recorded run.

The second check is live. During a walk the shoe computes its position from every sample, while the laptop computes its own from the samples that arrive by radio. In the 35 runs where the laptop followed the whole walk, the two final positions were within 4 cm of each other in the first 20. After those we changed the laptop to carry on across two lost packets instead of stopping, which costs it a little accuracy each time, and the difference grew: within 12 cm in 33 of the 35, with two return runs 14 cm and 26 cm apart. Our target was 10 cm. Because the position is computed on the shoe, the boot unit still knows where it is when the radio link to the command station is lost, which happened in several of our walks.

**On the kit.** The hardest walking test was five laps of a 2.4 m by 1.04 m rectangle, about 34 m with 20 corners. Over nine runs the boot unit ended a mean 0.33 m from where it started, which is 1.0 % of the route length; the worst run was 0.56 m. On a straight walk of about 6.8 m out and back it returned to within 0.22 to 0.44 m of the start, and on an L-shaped walk of about 8.5 m each way to within 0.09 to 0.44 m. The routes were laid out by eye, so these figures assume the wearer stopped where they began.

### 2. Floor detection

**Stair counting.** The height from inertial navigation drifts by a few centimetres per step, which is too much to tell floors apart by height alone. SAATHI counts stair steps instead. Any step that rises less than 9 cm is treated as level ground; a larger rise is a stair. Only one shoe carries a sensor, and a person climbing normally puts that shoe on every second step, so each rise it sees is two risers high. The software recognises this from the size of the rises and counts the steps taken by the other foot as well.

**Barometer confirmation.** The BMP180 is not fused into the position. It is used only as a check. When the wearer has stood still for about four seconds at the top or bottom of a flight, the pressure change since the last floor has to agree with the counted stairs, both in direction and in height, before the floor number changes. A pressure change with no stairs does not count, so a door slam or a gust cannot move the wearer to another floor. The height of one flight in the building has to be given in advance; in our tests it was 1.32 m.

**Where the floor is decided.** This check runs on the boot unit itself, so the floor on the OLED is the confirmed one, with or without the command station. We ran the boot unit's code and the command-station code over the 29 recordings from our earlier prototype: both confirmed the same 22 floor changes with the same stair counts.

**On the kit.** We climbed one flight of seven risers thirteen times and came back down in twelve of them; in one the power bank ran out on the landing. In five runs the instrumented foot was placed on every step. In the other eight we climbed normally, so that foot landed on every second step. The command station ended on the right floor in all 13. The boot unit was right in 12. In one descent taken normally, with that foot on every second step, the pressure change it measured fell just outside the range it accepts for one flight, so it did not count the descent and stayed on the upper floor. Going up, both were right every time.

### 3. Man-down alarm

**Alarm timing.** If the boot unit reports no motion for 20 s the wrist unit pre-alarms with one beep a second. At 30 s the full alarm sounds and is reported to the command station. The timing follows the PASS convention, which was set out in NFPA 1982 and now sits in NFPA 1970 [2]. The full alarm is latched: movement does not silence it, only a deliberate reset does.

**Glove controls.** There are two gestures. A swipe of the hand over the sensor cancels a pre-alarm. Holding the hand over the sensor for three seconds asks for a Mayday, which must then be confirmed with a swipe or the button within 5 s, so a glove resting on the sensor cannot send one. The button is a backup for gloves that reflect infrared poorly.

Both gestures use the proximity channel of the APDS9960, not its direction-sensing gestures. A gloved hand passing over the sensor produces one short reflection pulse whichever way it moves, which is all a cancel needs, and it takes only one register read every 20 ms.

**Sensor faults.** If the IMU stops answering (a pulled cable, a power glitch) or the wrist unit stops hearing the boot unit, the display shows FAULT and the reason, the alarm timer is frozen, and the firmware keeps trying to bring the sensor back. A disconnected sensor is not treated as a motionless firefighter.

**On the kit.** Over ten trials, timed from the recordings, the pre-alarm came 20.3 to 20.6 s after the last movement of the shoe and the full alarm 30.3 to 30.6 s after it. We also checked each way out of the alarm:

- moving the shoe or swiping during the pre-alarm cancelled it;
- shaking the shoe during the full alarm did not silence it;
- a three-second hold cleared the full alarm;
- pulling the IMU cable gave FAULT instead of an alarm.

The glove controls were tried with a bare hand, leather gloves and thick dark winter gloves, 50 swipes and 20 holds each. Every swipe was recognised in all three. The holds were 20 of 20 with both gloves and 19 of 20 with the bare hand, where the one miss was the tester not making the gesture. We did not have a structural firefighting glove to try.

To look for false triggers the wrist unit was worn for 30 minutes of ordinary desk work, with every swipe and hold the sensor recognised reported to the laptop. It recognised none, so nothing was cancelled and no Mayday was started by accident. The pre-alarm itself started 58 times in that half hour, because the foot was resting under the desk, and each time it stopped when the foot moved; no full alarm was raised. Three deliberate swipes straight afterwards were all reported, which shows the reporting was working.

**Sound level.** A phone sound meter 3 m from the wrist unit read 66 to 70 dB(A) during the alarm, over a background of 44 dB(A). Our target is 95 dB(A). A phone is not a calibrated meter, but the gap to the target is far larger than any calibration error, so the kit's buzzer is enough for bench work, and the next hardware step is a separate sounder.

### 4. Back-to-exit guidance

**Breadcrumbs.** On the way in, the boot unit drops a marker, a breadcrumb, every metre and at every bend of more than about 35 degrees. When the wearer asks for it (the button on the motherboard held for two seconds), the wrist unit sends the request to the boot unit and the breadcrumbs are followed in reverse, always aiming at the nearest of the next few.

**The return arrow.** The OLED shows an arrow to the next breadcrumb, the turn in degrees, the distance to that breadcrumb and the straight-line distance to the entry (shown as `exit` on the screen). The arrow shows which way to turn from the direction the toe of the sensor shoe is pointing. It is refreshed each time that foot is flat on the ground, because that is the only moment the heading can be trusted; between steps the last arrow stays on screen. More than 2 m from the next breadcrumb the display says OFF ROUTE.

**Checking the boot unit against the dashboard.** The command station runs the same guidance on the data it receives. We replayed a recorded walk through the boot unit's C++ code and through the dashboard: both gave the same 17 cue changes (each time the arrow or the message on the display changes), at the same times and angles.

**Limits.** Guidance covers the entry floor. Once the wearer starts up or down stairs it stops and says so, because the breadcrumb trail is flat and has no stairs in it.

**On the kit.** Five runs on an L-shaped route of about 8.5 m: walk in, ask for the return from the wrist, then follow only the arrow. For these runs the entry point was marked with tape. All five ended with NEAR START, 24 to 30 s after the request, with the toe 0.19 to 0.84 m from the tape (mean 0.49 m).

These five were the second attempt. In the first five only two reached NEAR START, for two reasons. First, a breadcrumb counted as reached only if the instrumented foot landed within 0.5 m of it. That foot lands only about once a metre, which is also the spacing of the breadcrumbs, so it could step past a breadcrumb without landing within 0.5 m of it and then be sent back for it. Second, the entry point had to be reached to within 0.5 m, which is tighter than the position estimate after a walk. The guide now looks a few breadcrumbs ahead and aims at the nearest, drops a breadcrumb once the foot is past it, and announces NEAR START within 1 m of the entry. Both sets of runs are in the repository.

### 5. Command station

**Live dashboard.** A gateway ESP32 hears both the boot unit and the wrist unit and forwards every packet to a Python dashboard that shows the track, floor, stair counts, barometer height, alarm state and the health of the radio link. The boot unit's own position estimate arrives twice a second and is shown and logged next to the laptop's. Everything is recorded, and any recording can be replayed through the same software later.

**Gaps in the radio link.** If more than 120 ms of data is missing (three radio packets in a row), the dashboard stops the track and says so.

### 6. Results

**On the MYOSA kit.** All runs below were made in December 2026 with the kit's own MPU6050 and BMP180 on the shoe and the kit's motherboard, APDS9960 and OLED as the wrist unit. Every recording, including the ones that went wrong, is in `data/kit_runs/` with a line in `run_log.csv`.

| Test | Runs or duration | Result |
|:---|:---:|:---|
| One flight of 7 risers, up and back down (one run up only) | 13 | right floor at the end: command station 13 of 13, boot unit 12 of 13 |
| Man-down timing | 10 | pre-alarm 20.3 to 20.6 s, alarm 30.3 to 30.6 s after the last movement |
| Glove swipes: bare hand, leather glove, winter glove | 50 each | 50 of 50 recognised with each |
| Glove holds: bare hand, leather glove, winter glove | 20 each | 19 of 20, 20 of 20 and 20 of 20 recognised |
| False swipes or holds while worn at a desk | 30 minutes | none |
| Alarm level at 3 m, phone sound meter | 6 | 66 to 70 dB(A); our target is 95 dB(A) |
| Straight walk, about 6.8 m out and back | 5 | back within 0.22 to 0.44 m of the start after about 13.6 m |
| L-shaped walk, about 8.5 m out and back | 5 | back within 0.09 to 0.44 m of the start after about 17 m |
| Rectangle 2.4 m by 1.04 m, five laps (about 34 m, 20 corners) | 9 | ended a mean 0.33 m from the start, 1.0 % of the route length; worst 0.56 m |
| Return by arrow, L-shaped route of about 8.5 m | 5 | NEAR START in all five, toe 0.19 to 0.84 m from the entry mark |
| Boot unit against command station | 35 | final positions within 0.04 m in the first 20 and within 0.12 m in 33; worst 0.26 m; no samples dropped |

The walking routes were laid out by eye, not with tape on the floor. The route lengths are therefore approximate, and the return-to-start figures assume the wearer stopped where they began. Two results do not depend on that. In six straight walks (the five in the table and one more that was stopped at the far end) the boot unit measured the leg as 6.39 to 6.45 m, the same to within 6 cm, on a route we had estimated at 6.8 m. Their end points were spread over 0.8 m sideways, which is the heading drift listed under the limits. And the corner of the L came out within about 3 degrees of a right angle.

The rectangle runs were four clockwise and five anticlockwise. A tenth was stopped by a loose IMU wire just before the end of its last lap and is not counted. The anticlockwise laps measured 31.1 to 32.7 m of path against 33.8 to 34.0 m clockwise, and their tracks come out smaller in the figure above. We have not separated the causes yet. The rectangle was walked by eye around marks on the floor, so part of the difference may simply be the tester cutting the corners more tightly in one direction than the other, and part may be the navigation itself. A walk along a taped outline in both directions would tell the two apart.

Against the targets in our proposal, four were met and three were not. Position error on the closed loop was 1 % against a target of 5 %. Alarm timing was within 0.6 s against 1 s. Every glove condition was above the 90 % target, with no false Mayday. Return guidance ended within the 2 m target, but on a route of 8.5 m and not the 50 m we had planned. The floor was right in 12 of 13 runs on the boot unit, which is 92 % against a target of 95 %; the command station was right in all 13. The alarm is 25 to 29 dB below the loudness target. The boot unit and the laptop were more than the 10 cm target apart in three of 35 runs.

**Earlier results.** Before the kit arrived we built a prototype on breakout modules of the same chips (an ESP32 dev board with an MPU6050 and a BMP180 on the left shoe). These are development results on routes we know:

| Test | Runs | Result |
|:---|:---:|:---|
| Flat walk, 4 m out and back | 10 | ended a mean 0.33 m from the start mark |
| One flight of 7 risers, up and back down | 11 | 7 up and 7 down counted in every run; all ended on the starting floor |
| Worst horizontal error on a stair run | 1 | 1.30 m from the start, with the step count still correct |
| Man-down timing | 1 | pre-alarm 20.0 s and alarm 30.0 s after arming |

Before any hardware arrived we tested the method with an iPhone 14 strapped to the instep, on two runs from the ground floor to the first floor and back:

| Run | Path (m) | Return to start, 3D | Floor height, inertial | Floor height, barometer |
|:---|:---:|:---:|:---:|:---:|
| C1 | 16.0 | 0.73 m (4.6 %) | 3.05 m | 2.77 m |
| C2 | 16.2 | 0.24 m (1.5 %) | 3.25 m | 2.84 m |

The first floor is 2.64 m above the ground floor. The height from inertial navigation alone came out 0.41 and 0.61 m too high, and it changes a great deal with the threshold of the stance detector. The barometer was 0.13 and 0.20 m too high. This is the reason SAATHI counts stairs and confirms floors with the barometer instead of trusting inertial height.

### 7. Limits and future work

- Everything was done by one wearer, on one staircase and in one home, and heading drifts with no correction. More wearers, other buildings and longer routes come next.
- Ten recordings ended in a sensor fault that we did not intend, six of them on the stairs. The boot unit's ESP32 is still held by the laces with jumper wires to the sensor boards, and a wire that moves is the likely cause. The firmware shows FAULT when this happens; the fix is a fixed harness and an enclosure for the boot unit.
- Radio loss was about 0.5 % of packets overall. Most runs lost under 1 %, the worst counted run lost 2.5 %, and three of the first return attempts lost 3 to 5 %. In all five L-shaped walks of 25 December the laptop lost two or more packets in a row just after the far end and stopped its track, while the boot unit's own navigation carried on.
- The buzzer is 25 to 29 dB short of the level we wanted, so a separate sounder is the next hardware change.
- Return guidance has only been walked on one short route with a single corner, and the false-trigger check on the glove controls was 30 minutes seated at a desk. A seated or kneeling wearer will also meet the pre-alarm often, as that check showed. Longer routes with more turns, and a check while crawling and handling equipment, are the next tests to make.

---

## Usage Instructions

1. **Build the boot unit:** screw the MPU6050 and BMP180 boards to the printed mount (`hardware/boot_mount/`), join them with a JST cable, and wire the MPU6050 board to an ESP32 dev board: VCC to 3V3, GND to GND, SDA to GPIO21, SCL to GPIO22.
2. **Build the wrist unit:** connect the APDS9960 and OLED boards to the MYOSA motherboard with the JST cables.
3. **Flash the firmware:** the boot firmware goes to the ESP32 dev board, the wrist firmware to the motherboard and the gateway firmware to the third ESP32 (see Requirements / Installation).
4. **Wear the units:** tie the boot unit's mount flat over the laces so it cannot move, and strap the wrist unit to the forearm. Each runs from a USB power bank.
5. **Start the command station:** plug the gateway into the laptop and start the dashboard.
6. **Power on and align:** switch on both units and stand still at the entry, facing into the building. The OLED shows `HOLD STILL` for about three seconds, then `0.0m` and `F+0`. The dashboard shows ALIGN, then counts barometer readings, then READY.
7. **Walk:** the OLED shows the distance to the entry point and the floor, and the dashboard draws the track.
8. **Man-down:** stop moving and the unit pre-alarms at 20 s. Swipe a hand over the wrist sensor to cancel. At 30 s the full alarm sounds and the command station is told. Hold a hand over the sensor for 3 s to reset it.
9. **Manual Mayday:** hold a hand over the wrist sensor for 3 s, then swipe or press the button within 5 s to confirm.
10. **Return to exit:** stand still, hold the button on the motherboard for 2 s and follow the arrow on the OLED. It ends with `NEAR START` at the entry point.

---

## Tech Stack

| Layer | Technology |
|:---|:---|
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
python3 dashboard/saathi_dashboard.py --replay data/replay_demo/walk_combined.csv \
    --speed 1 --auto-return-m 3
make -C firmware/host_tests
make -C firmware/test_host all test
```

### Flash the wearable and the gateway

```bash
cd firmware
pio run -e boardtest -t upload   # optional: checks every board in the kit
pio run -e boot -t upload        # ESP32 dev board on the shoe
pio run -e wrist -t upload       # MYOSA motherboard
pio run -e gateway -t upload     # ESP32 on the laptop
cd ..
```

### Run the dashboard

```bash
python3 tools/check_link.py --port /dev/ttyUSB0
python3 -u dashboard/saathi_dashboard.py --port /dev/ttyUSB0 \
    --rise 1.32 --forward-deg -115
```

`--rise` is the height of one flight of stairs in metres in the building being used. `--forward-deg` is the angle between the sensor board and the toe of the shoe on our mount. With several boards plugged in, add `--upload-port` to each upload command and check which port the gateway is on.

### Reproduce the results

The phone pilot and the prototype recordings can be re-run:

```bash
python3 analysis/analyse.py analysis data/phone_iphone14 results
python3 dashboard/validate.py data/campaigns/*.zip
```

The kit results are read from `data/kit_runs/run_log.csv` and the files beside each recording; `data/kit_runs/README.md` explains them. `python3 tools/plot_loop_runs.py` draws the rectangle runs.

---

## File Structure

```text
Saathi/
├── blog/                 this blog and its images
├── firmware/
│   ├── platformio.ini    environments: boardtest, boot, wrist, gateway and bench tools
│   ├── src/              firmware sources
│   ├── lib/              navigation filter, return guidance and alarm logic
│   ├── host_tests/       laptop tests of the alarm logic, OLED screens drawn on a laptop
│   └── test_host/        C++ navigation replay, compared with Python
├── dashboard/            live dashboard, replay, Python filter, tests
├── tools/                accelerometer calibration, link check, test runners, plots
├── analysis/             offline analysis of the pilot recordings
├── calib/                accelerometer calibration
├── profiles/             decoder settings for the dashboard
├── hardware/             printed shoe and wrist mounts (OpenSCAD and STL)
├── data/                 recorded runs; kit_runs/ holds the validation on the kit
├── results/              metrics and figures
├── docs/                 bring-up guide, validation plan, hardware notes, data format, diagrams
├── README.md
├── requirements.txt
└── LICENSE
```

---

## License

This project is released under the MIT License. See `LICENSE` in the repository.

---

## Contribution Notes

Issues and pull requests are welcome at [github.com/skunal3318/Saathi](https://github.com/skunal3318/Saathi). Recorded walking and stair data from other buildings would help most, since our stair logic has only seen one staircase. Please do not use SAATHI in place of certified safety equipment.

---

## References

1. National Crime Records Bureau, *Accidental Deaths & Suicides in India 2024*, Ministry of Home Affairs, Government of India, Table 1.11 (fire accidents by place of occurrence).
2. NFPA 1970, *Standard on Protective Ensembles for Structural and Proximity Firefighting, Work Apparel, Open-Circuit Self-Contained Breathing Apparatus (SCBA) for Emergency Services, and Personal Alert Safety Systems (PASS)*, 2025 edition. This standard combines the earlier NFPA 1971, 1975, 1981 and 1982; NFPA 1982 was the standard for PASS devices.
3. E. Foxlin, "Pedestrian tracking with shoe-mounted inertial sensors", *IEEE Computer Graphics and Applications*, vol. 25, no. 6, pp. 38-46, 2005.
4. J.-O. Nilsson, I. Skog, P. Händel and K. V. S. Hari, "Foot-mounted INS for everybody: an open-source embedded implementation", *IEEE/ION Position, Location and Navigation Symposium (PLANS)*, pp. 140-145, 2012.
5. I. Skog, P. Händel, J.-O. Nilsson and J. Rantakokko, "Zero-velocity detection: an algorithm evaluation", *IEEE Transactions on Biomedical Engineering*, vol. 57, no. 11, pp. 2657-2666, 2010.
6. T. R. Merinar, M. E. Bowyer and M. E. Loflin, "Volunteer fire fighter dies after running out of air and becoming disoriented in retail store in strip mall fire - North Carolina", NIOSH Fire Fighter Fatality Investigation and Prevention Program, report F2016-07, 2017. doi:10.26616/NIOSHFFFACEF201607. Other reports in the same series describe similar cases.
7. "Gulzar Houz fire: Kin allege delay, lapses; fire dept issues clarification", *The Siasat Daily*, 31 May 2025.
