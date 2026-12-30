# Bringing up the MYOSA Mini kit

Work through these steps in order the first time the kit is on the desk. Each
step checks one thing, so when something fails you know where to look. All
commands are run from the repository root on Ubuntu.

Steps 1 to 6 use the single-board bench build, with all four sensor boards on
the motherboard. The worn system is the two-part build in step 6b.

## Before connecting anything

1. Look over the motherboard and note what is printed on it:
   - the labels on the female header strips (which GPIO numbers are there, and
     whether there is a 5 V or VIN pin),
   - the JST connector pin order (3V3, GND, SDA, SCL),
   - whether the gesture board has an INT pad.

   Write these into `docs/hardware.md`.
2. List what came in the box. SAATHI needs the motherboard, MPU6050, BMP180,
   APDS9960 and the OLED.
3. Connect the four sensor boards to the motherboard with the JST cables. The
   order in the chain does not matter.
4. Plug the motherboard into the laptop with a USB-C data cable. The 3.3 V LED
   should light. Find the port:

       ls -l /dev/serial/by-id/

   The examples below use `/dev/ttyUSB0`. If the port shows up and disappears
   again, remove `brltty` (`sudo apt remove brltty`).

## Step 1: I2C scan

    cd firmware
    pio run -e scan -t upload --upload-port /dev/ttyUSB0
    pio device monitor -p /dev/ttyUSB0 -b 115200

Expected, repeated every two seconds:

    0x39  APDS9960 gesture / proximity         id 0xAB ok
    0x3C  SSD1306 OLED
    0x69  MPU6050 (AD0 high, MYOSA board)      id 0x68 ok
    0x77  BMP180 barometer                     id 0x55 ok
    4 device(s). Gesture yes, OLED yes, IMU yes, barometer yes

The identity values differ between batches. Our kit's MPU6050 reports 0x70 and
its APDS9960 reports 0x9E; the firmware accepts both.

A missing address means that board or its cable. `UNEXPECTED ID` means a
different chip than expected is fitted: note the value before going on. If the
upload stops at "Connecting...", hold the BOOT button until it starts.

## Step 2: board test

    pio run -e boardtest -t upload --upload-port /dev/ttyUSB0
    pio device monitor -p /dev/ttyUSB0 -b 115200

One line a second, and the same on the OLED. Check each item:

| Item | What to do | Expected |
|---|---|---|
| IMU | leave the board flat and still | about 200 Hz, `|a|` between 9.6 and 10.1 m/s², gyro max under 3 dps |
| Barometer | nothing | 95000 to 102000 Pa at our altitude, room temperature |
| Proximity | pass a hand over the gesture board in under a second | reading jumps, one beep, `last input: swipe` |
| Proximity | hold a hand over it for three seconds | two beeps, `last input: hold` |
| Button | press BOOT briefly | one beep, `last input: press` |
| Button | hold BOOT for two seconds | GPIO26 goes high for 0.3 s (spare output; no motor is fitted) |
| Buzzer | any of the above | audible |
| LED | nothing | toggles every second |

Repeat the proximity test with each glove to be used and write
down the readings (`prox` and `background`). If a gloved hand does not reach
40 counts above the background, lower `RISE` and `FALL` in
`firmware/lib/saathi_logic/src/inputs.h`.

## Step 3: filter timing on the ESP32

    pio run -e navbench -t upload --upload-port /dev/ttyUSB0
    pio device monitor -p /dev/ttyUSB0 -b 115200

Prints the time one navigation update takes on the motherboard. Note the mean
and the worst case; the budget at 200 Hz is 5000 µs.

## Step 4: wearable firmware over USB

    pio run -e boot -t upload --upload-port /dev/ttyUSB0
    cd ..
    python3 tools/check_link.py --port /dev/ttyUSB0 --seconds 15

The wearable sends the same data over USB as over the radio, so this works with
just the motherboard. Expected: about 200 samples and 10 barometer readings
every second, the largest gap under 8 ms, nothing lost, and "Link is clean".

The bus runs at 400 kHz and the IMU is read once every 5 ms by the ESP32's own
clock, with nothing else sent to it in between. This matters on the MYOSA
MPU6050 board: every transaction with the chip shows up in its gyro output.
Measured at rest on our kit (`pio run -e imunoise -t upload`, 400 samples per
case):

| How the IMU is read | Gyro noise X / Y / Z (deg/s) | Largest (deg/s) |
|---|---|---|
| Asking for the data-ready flag between samples, 100 kHz | 3.8 / 12.8 / 4.3 | 71 |
| One read per sample, 100 kHz | 1.8 / 3.4 / 0.9 | 36 |
| One read per sample, 400 kHz | 0.4 / 0.3 / 0.2 | 2.4 |
| The same with constant barometer traffic in between | 0.4 / 0.3 / 0.2 | 2.9 |

Traffic addressed to the other boards does no harm. If the board test ever
shows gyro noise above about 1 deg/s at rest, run the noise check first.

Each second the wearable also prints a line starting `# SAATHI nav`, and
`check_link` shows the same under each row as `wearable: ...`. Check two
things in it:

- `filter ... us` is the time the navigation filter takes per sample and
  `worst` its longest. Both must stay well under 5000.
- `dropped` must stay at 0. If it grows, the filter is not keeping up; build
  `wearable_stream` instead (no on-board navigation) and report the numbers.

For comparison, an ESP32 dev board with breakout sensors gave about 140 µs
and 0 dropped. On the kit's boot unit, inside the full firmware with the
radio running, it is about 230 µs.

The OLED shows HOLD STILL for about three seconds after power-on, then the
distance to the start (0.0m), the floor (F+0) and the path walked. The third
line reads "barometer settling" for the first ten seconds or so of standing
still and then shows the height above the start level. Floor changes are only
confirmed after that.

Then try the alarm on the desk, without the dashboard:

1. Leave the board still. After 20 s the OLED shows PRE-ALARM and the buzzer
   beeps once a second.
2. Swipe a hand over the gesture board. The display returns to OK.
3. Leave it still again for 30 s. ALARM, continuous tone. Moving the board
   does not clear it.
4. Hold a hand over the gesture board for 3 s (or BOOT for 2 s). Back to OK.
5. From OK, hold a hand over the board for 3 s: MAYDAY? with a double chirp.
   Swipe within 5 s to confirm, or wait and it goes back to OK.

## Step 5: dashboard

    python3 -u dashboard/saathi_dashboard.py --port /dev/ttyUSB0 --rise 1.32

Keep the board still until the badge reads READY. Every action from step 4
should now also appear under "Recent events" and in the terminal as
`Wearable: ...`.

## Step 6: radio link

Flash the gateway onto the second ESP32 and plug it into the laptop. Power the
motherboard from a power bank.

    cd firmware
    pio run -e gateway -t upload --upload-port /dev/ttyUSB1
    cd ..
    python3 tools/check_link.py --port /dev/ttyUSB1 --seconds 30

Same expectations as step 4. Walk away with the wearable and note the distance
at which packets start to be lost.

## Step 6b: two-part wearable

Wire the boot unit as in `hardware.md` (MPU6050 board to an ESP32 dev board
with four jumper wires, BMP180 chained to it) and leave the OLED, the
APDS9960 and the buzzer on the motherboard.

    cd firmware
    pio run -e boot  -t upload --upload-port /dev/ttyUSB0     # ESP32 dev board
    pio run -e wrist -t upload --upload-port /dev/ttyUSB1     # MYOSA motherboard
    cd ..
    python3 tools/check_link.py --port /dev/ttyUSB0 --seconds 15
    pio device monitor -p /dev/ttyUSB1 -b 460800

The boot unit must pass the same check as in step 4. The wrist unit prints one
line a second, `# SAATHI wrist link ok 10/s boot ok ...`. Check that:

- the OLED goes from HOLD STILL to the distance screen;
- the buzzer starts after the sensor boards have been still for 20 s and
  stops when the MPU6050 board is moved;
- pulling the boot unit's power gives FAULT within 2 s, and it recovers;
- a 2 s press of the button gives "no route recorded yet" on the bottom line.

Only one program can read a serial port at a time. A monitor left open on the
same port makes `check_link` report damaged lines and no samples.

## Step 7: calibrate, then walk

`calib/accel_calib.json` is the calibration of the kit's MPU6050 on our shoe
mount. The earlier breakout sensor's is kept as
`calib/accel_calib_breakout.json`. A different board or mount needs a new one,
taken with the sensor fixed in its final mount:

    python3 tools/calibrate_accel.py --port /dev/ttyUSB1 --out calib/accel_calib.json

A good fit has a worst gravity error under 0.05 m/s². Give the same
calibration to the filter on the wearable and upload it again:

    python3 tools/make_calibration_header.py
    cd firmware
    pio run -e wearable -t upload --upload-port /dev/ttyUSB0
    cd ..

Then record the first
walk: stand still at a marked start until READY, walk 4 m, pause 5 s, turn,
walk back to the mark and stand still for 5 s.

    python3 -u dashboard/saathi_dashboard.py --port /dev/ttyUSB1 --rise 1.32 --forward-deg -115 --auto-return-m 3

The run is saved under `data/live/`. The file ending `_wearable.csv` holds the
position computed on the wearable next to the laptop's for the same moment;
the two should agree within a few centimetres.

Now the return on the wearable itself. Walk 4 m, stop, hold the button for
2 s and stand still. The OLED should show a TURN arrow pointing down (the way
back is behind you). Turn round and the arrow should swing to AHEAD; walk and
it ends with NEAR START at the mark.

If the arrow is wrong by a fixed angle, the sensor is mounted differently from
the breakout prototype. The setting is the angle from the sensor's X axis to the
direction the toe points: `--forward-deg` for the dashboard and
`-D FORWARD_DEG=...` in `build_flags` of `firmware/platformio.ini` for the
wearable. The dashboard's default is -90, the value for the breakout prototype. The
firmware is built with -115, found for the printed shoe mount from the walks
in `data/kit_walks`, so run the dashboard with `--forward-deg -115`.

The measurements on the kit are in `data/kit_runs/`. The plan they followed is
[validation_plan.md](validation_plan.md).

## If something goes wrong

| Symptom | Likely cause |
|---|---|
| Unreadable characters in the monitor | wrong baud: 115200 for scan, boardtest, imunoise and navbench; 460800 for wearable, boot, wrist and gateway |
| `check_link` shows bytes but no samples | wrong baud, or the board is running older firmware |
| OLED shows FAULT | IMU or BMP180 not answering; the next line says which. It retries every second |
| OLED stays on HOLD STILL | the foot sensor is moving; keep the boot flat and still for three seconds |
| OLED shows "position unreliable" | sensor data was interrupted; restart the wearable (EN button) at the start mark |
| OLED stays on "barometer settling" | the foot keeps moving, or the pressure is unsteady (fan, open window); stand still for ten seconds |
| Floor does not change after a staircase | pause four seconds on the landing; check `FLIGHT_RISE_M` matches the real flight height |
| OLED shows "no return: new floor" | a floor change was counted; guidance only covers the entry floor |
| Dashboard says "Changed sender or reboot" | the wearable restarted; restart the dashboard |
| Dashboard stops at "GAP >120 ms" | a break in the data; press R to start a new track and check the link |
| Permission denied on the port | `sudo usermod -aG dialout $USER`, then log out and in |
| A press is registered when the monitor opens | some serial programs hold the BOOT line low; use `pio device monitor` |
