# Data format

The wearable sends three kinds of packet, by ESP-NOW broadcast on Wi-Fi
channel 1 and as text on its own USB port. The gateway forwards what it
receives in the same text form, so the dashboard reads a wearable on USB and a
gateway in exactly the same way. Serial speed is 460800 baud. All fields are
little-endian.

## Frame: sensor data, 196 bytes, 20 per second

| Bytes | Field | Notes |
|---|---|---|
| 2 | magic | 0x5341 |
| 1 | version | 2 |
| 1 | fault | 0 none, 1 IMU, 2 barometer, 3 identity or configuration |
| 4 | session | random, new at every start of the wearable |
| 4 | number | frame counter |
| 4 | first | sequence number of the first sample |
| 4 | baroCount | barometer reading counter |
| 4 | baroUs | time of the barometer reading, µs |
| 4 | pressure | Pa |
| 2 | temp10 | tenths of a degree C |
| 2 | txErrors | failed radio sends |
| 160 | samples | ten of: time in µs (4), acceleration x y z (3 x int16), angular rate x y z (3 x int16) |
| 4 | crc | CRC-32 of the first 192 bytes |

Acceleration is 2048 counts per g, angular rate 16.4 counts per degree per
second. On serial: `@` followed by 392 hexadecimal characters and a newline.

## Event: alarm and control actions, 20 bytes

| Bytes | Field | Notes |
|---|---|---|
| 2 | magic | 0x4553 |
| 1 | version | 1 |
| 1 | code | see below |
| 4 | session | as in the frames |
| 4 | number | event counter |
| 4 | us | time, µs |
| 4 | crc | CRC-32 of the first 16 bytes |

| Code | Meaning |
|---|---|
| 1 | pre-alarm cancelled by the wearer |
| 2 | Mayday requested (hand held over the sensor for 3 s) |
| 3 | Mayday confirmed |
| 4 | latched alarm or Mayday reset by the wearer |
| 5 | back-to-exit guidance requested |
| 6 | pre-alarm started on the wearable |
| 7 | full alarm started on the wearable |

ESP-NOW broadcasts are not acknowledged, so each event is sent three times,
40 ms apart, with the same number. The dashboard keeps the first copy. On
serial: `!` followed by 40 hexadecimal characters and a newline.

## NavReport: position computed on the wearable, 48 bytes, 2 per second

Sent by the builds with on-board navigation (`wearable`, `wearable_cable`).
The command station still computes its own position from the frames; this
report lets the two be compared and is logged next to the laptop's estimate.

| Bytes | Field | Notes |
|---|---|---|
| 2 | magic | 0x4E53 |
| 1 | version | 1 |
| 1 | flags | 1 aligned, 2 returning, 4 data gap seen, 8 angle valid, 16 accelerometer calibration in use, 32 barometer baseline taken |
| 4 | session | as in the frames |
| 4 | number | report counter |
| 4 | us | time, µs |
| 4 + 4 | x, y | cm, in the frame fixed at alignment |
| 4 | path | cm walked |
| 2 | height | cm, sum of stair rises |
| 1 | floor | confirmed by the barometer on the wearable |
| 1 | cue | 0 outbound, 1 straight, 2 left, 3 right, 4 U-turn, 5 wait for stance, 6 off route, 7 near start, 8 uncertain stride, 9 level change, 10 left entry area, 11 data gap, 12 route full |
| 2 | steps | |
| 2 | angle | turn to the next breadcrumb, 0.1°, positive to the left |
| 2 | range | cm to the next breadcrumb |
| 2 | breadcrumbs | |
| 2 | filterUs | average filter time per sample, µs |
| 2 | dropped | samples the filter did not receive |
| 4 | crc | CRC-32 of the first 44 bytes |

On serial: `$` followed by 96 hexadecimal characters and a newline.

## Other lines

Lines starting with `#` are status text for people and are ignored by the
decoder, except `# gw received lost overflow bad` from the gateway (once a
second) and `# fatal ...`.

The CRC detects damaged packets. There is no authentication or encryption.
