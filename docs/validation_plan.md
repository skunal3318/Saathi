# Validation plan

This is the plan written before the kit arrived, kept as it was: the
measurements SAATHI had to produce on the MYOSA kit, in the order they were to
be done. Each test says what to do, how many times, what to record and what
counts as a pass. The targets are the ones in the submitted proposal.

What was actually done is in the table under "As carried out". The results are
in the blog and every recording is in `data/kit_runs/`. Where the plan and the
runs differ, the difference is a limit of the result.

## Targets

| # | Quantity | Target |
|---|---|---|
| T1 | Closed-loop position error | at most 5 % of the distance walked |
| T2 | Open-path position error | at most 5 % of the distance walked |
| T3 | Floor after a stair run | correct in at least 95 % of runs |
| T4 | Man-down timing | pre-alarm at 20 s, alarm at 30 s, each within 1 s |
| T5 | Glove gestures | at least 90 % recognised over 50 trials per glove, no false Mayday |
| T6 | Alarm loudness | at least 95 dBA at 3 m |
| T7 | Return guidance | ends within 2 m of the entry point on a 50 m route |
| T8 | On-board navigation | same step and floor counts as the laptop; position within 0.1 m |

## As carried out

| # | Planned | Done |
|---|---|---|
| T1 | rectangle of about 40 m, ten runs, two wearers | rectangle 2.4 m by 1.04 m, five laps (about 34 m), nine runs counted, one wearer: mean 0.33 m from the start (1.0 %), worst 0.56 m |
| T2 | straight 25 m and an L of 15 m plus 10 m, taped | straight of about 6.8 m and an L of about 8.5 m, walked out and back, five runs each, laid out by eye: back within 0.22 to 0.44 m and 0.09 to 0.44 m of the start |
| T3 | twenty runs on two staircases | thirteen runs on one staircase, one flight, twelve of them up and back down: command station right in 13, wearable in 12 |
| T4 | ten trials | ten trials: pre-alarm 20.3 to 20.6 s, alarm 30.3 to 30.6 s |
| T5 | three glove conditions; 30 minutes of walking and working | bare hand, leather glove, thick winter glove (no structural glove available): all swipes recognised, holds 19, 20 and 20 of 20; the 30 minutes were seated at a desk, with no false swipe or hold |
| T6 | sound level meter | phone sound meter: 66 to 70 dB(A) at 3 m. Target missed |
| T7 | 50 m with three turns | L-shaped route of about 8.5 m with one corner, five runs: NEAR START in all five, toe 0.19 to 0.84 m from the entry mark |
| T8 | position within 0.1 m | 35 runs: within 0.04 m in the first 20 and within 0.12 m in 33; two return runs ended 0.14 m and 0.26 m apart; no samples dropped |

## Before the first run

1. Finish every step of [bringup.md](bringup.md), including the calibration
   and `tools/make_calibration_header.py`.
2. Fix the boot pod so that it cannot move on the boot. Take a photo of the
   mount; the forward angle depends on it.
3. Mark the routes with tape and measure them with a tape measure, not by
   pacing. Write the lengths in the run log.
4. Measure one riser and count the risers of each flight used. `--rise` for
   the dashboard is risers per flight times riser height.
5. Note the firmware in use: `git rev-parse --short HEAD`, the environment
   (`boot` and `wrist`) and `I2C_HZ`.

## How every run is recorded

Start the dashboard before the wearer moves and stop it after the final
stand-still:

    python3 -u dashboard/saathi_dashboard.py --port /dev/ttyUSB1 --rise <flight height>

Four files appear in `data/live/` for each run. `tools/run_test.py` does the
rest: it starts the dashboard, and when the window is closed it moves the
files into a folder for that test, asks for the end offset and a note, and
adds a line to the run log `data/kit_runs/run_log.csv`:

    python3 tools/run_test.py t1_loop --route "hall rectangle" --length 40

    date,test,run,wearer,route,true_length_m,end_offset_m,floor_true,recording,notes

Restart the boot unit on the start mark before each run, so that the wearable
and the laptop start from the same place.

`end_offset_m` is the distance, measured on the floor with the tape, between
the start mark and where the instrumented foot actually stopped. It is
subtracted from the error; nobody stops exactly on the mark.

No run is deleted. A run that went wrong stays in the folder and gets a note
saying why (stumble, cable caught, data gap). Results are reported over all
runs, with the excluded ones counted and explained.

The rule for every walk: stand still on the start mark until the dashboard
reads READY and the OLED shows 0.0m, and stand still for five seconds at the
end before stopping the recording.

## T1: closed loop

Route: a rectangle of about 40 m (for example 12 m by 8 m in a corridor or a
hall), starting and ending on the same mark. Ten runs, at least two wearers,
half clockwise and half anticlockwise so that a heading bias does not hide.

Record: the final "From start" on the dashboard, the final distance on the
OLED, and the path length.

Error = (reported distance from start, corrected by `end_offset_m`) divided by
the measured route length. Pass: mean at most 5 %, and report the worst run.

## T2: open path

Route: a straight line of 25 m with both ends marked, then an L of 15 m plus
10 m. Five runs of each.

Record: the final position (x, y) from the dashboard. The true end point is
known from the tape. For the L, the first leg defines the direction of the
axis, so the error includes the heading error at the corner.

Error = distance between reported and true end point, divided by the route
length. Pass: mean at most 5 %.

## T3: floors

Twenty runs in total on at least two different staircases (the breakout
prototype only ever saw one): ten going up one floor and back, five going up
two floors and back, five going down one floor and back. Mix one-foot-per-step
and alternating-feet climbing and write which in the notes. Pause three
seconds on each landing.

Before the first run, set the flight height for the wearable as well as for
the dashboard: `-D FLIGHT_RISE_M=<flight height>` in `build_flags` of
`firmware/platformio.ini`, then upload.

Record: the floor on the OLED and the floor on the dashboard at every landing
(both are confirmed by the barometer, each from its own calculation), and the
stair counts.

Pass: the OLED floor is right at every landing in at least 19 of 20 runs.
Report the dashboard floor next to it and every landing where the two differ.
The barometer is on the boot with the IMU. Report the numbers as they are.

## T4: man-down timing

Ten trials. Put the boot down, start a stopwatch at the last movement, and
note the time of the first pre-alarm beep and of the full alarm. The event
times also appear in the dashboard terminal as `Wearable: PRE-ALARM` and
`Wearable: ALARM`.

Then five trials of each: cancel during pre-alarm by swipe; move during
pre-alarm; try to clear a full alarm by moving (it must stay latched); reset
by a three-second hold; pull the IMU cable during the count (FAULT, no alarm).

Pass: 20 s and 30 s within 1 s in every trial, and every behaviour as listed.

## T5: glove gestures

Three conditions: bare hand, leather work glove, structural firefighting
glove if one can be borrowed (otherwise a thick dark fabric glove, and say so).
For each, 50 swipes and 20 three-second holds, at a natural pace. Count
recognised, missed and wrong.

`python3 tools/gesture_test.py <condition>` runs the trials: it prompts for
one gesture at a time and reads the line the wrist unit prints on USB for
every swipe and hold it recognises. The boot unit stays switched off, so the
count is of the gesture detector alone; that a swipe cancels a pre-alarm and
a hold clears an alarm is checked in T4.

Also leave the wrist unit running for 30 minutes while walking and working
with the arms, with nobody trying to gesture, and count false swipes and
false Mayday prompts.

Pass: at least 90 % recognised per glove, and no confirmed Mayday in the
30 minutes. If a glove fails, record the proximity readings from the board
test, adjust `RISE` and `FALL` in `firmware/lib/saathi_logic/src/inputs.h`,
and repeat all three conditions with the new values.

## T6: alarm loudness

Sound level meter (or a phone app checked against a meter, and say which),
A-weighted, slow, at 3 m from the wrist unit in a quiet room. Note the
background level first. Three readings of the full alarm with the on-board
buzzer, then again with any added sounder.

Pass: at least 95 dBA. If the on-board buzzer does not reach it, report the
measured value as it is; do not round up.

## T7: return guidance

Route: 50 m with at least three turns, on one floor. Five runs. Walk in,
stand still, hold the button for two seconds, then follow only the OLED
arrow; a second person follows to stop the wearer walking into anything and
does not give directions.

Record: where the instrumented foot is when the OLED shows NEAR START
(distance to the start mark, with the tape), the number of OFF ROUTE
messages, and the time taken.

Pass: within 2 m of the start mark in all five runs.

## T8: wearable against laptop

No extra walking: this uses the `_wearable.csv` file of every T1, T2 and T7
run. For each run compare the last row's `x, y, steps, floor` with
`laptop_x, laptop_y, laptop_floor` and the dashboard's final strides, and note
the largest `filter_us` and the final `dropped`.

Pass: steps and floor equal, position within 0.1 m, `dropped` 0. A difference
here means the two filters did not see the same samples (radio loss) or do
not use the same calibration; find out which before reporting anything else.

## Reporting

For each target the blog gets: the number of runs, the mean, the worst, the
pass or fail against the target, and one sentence on anything excluded. A
target that is missed is reported as missed with the measured value.

Suggested order over the days after the kit arrives:

| Day | Work |
|---|---|
| 1 | bring-up steps 1 to 6 |
| 2 | calibration, first walk, forward angle, T4 on the desk |
| 3 | T1 and T2 |
| 4 | T3 on two staircases |
| 5 | T5 and T6 |
| 6 | T7, then T8 from the files already recorded |
| 7 | spare day for repeats; photos and video for the blog |
