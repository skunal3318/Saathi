# Hardware

## Boards

| Board | Chip | I2C address | Used for |
|---|---|---|---|
| MYOSA motherboard | ESP32-WROOM-32E | | wrist unit: display, glove controls, alarm logic, radio |
| Accelerometer + gyroscope | MPU6050 | 0x69 | foot motion (boot unit) |
| Barometric pressure | BMP180 | 0x77 | confirming floor changes (boot unit) |
| Light, proximity and gesture | APDS9960 | 0x39 | glove controls |
| OLED display | SSD1306, 128 x 64 | 0x3C | status for the wearer |
| Boot unit controller | ESP32 dev board | | sampling, navigation, radio |
| Gateway | any ESP32 dev board | | ESP-NOW receiver on the laptop |

The sensor boards connect with 4-wire JST cables (3V3, GND, SDA, SCL) and can
be chained. In the worn system the APDS9960 and the OLED are on the
motherboard, and the MPU6050 and BMP180 are on the boot unit's ESP32. Both
buses run at 400 kHz.

![Bench wiring](diagrams/saathi_bench_wiring.png)

The figure shows the bench setup used for the first checks, with all four
boards on the motherboard.

## Pins

| GPIO | Function | Where | Status |
|---|---|---|---|
| 21 | I2C SDA | JST port | documented by MYOSA |
| 22 | I2C SCL | JST port | documented by MYOSA |
| 2 | blue LED | on the motherboard | documented by MYOSA |
| 12 | buzzer, active high | on the motherboard | documented by MYOSA |
| 0 | BOOT button, used as the control button | on the motherboard | standard ESP32 |
| 26 | vibration motor driver | header, add-on | not fitted |
| 27 | glove button to GND | header, add-on | not fitted |
| 32 | SDA of the second I2C bus (boot cable) | header, add-on | not used, the wired link was dropped |
| 33 | SCL of the second I2C bus (boot cable) | header, add-on | not used, the wired link was dropped |
| 34 | battery voltage through a divider | header, add-on | not built, not in the firmware |

The add-on pins were never wired. GPIO26 and GPIO27 are still set up by the
firmware (`firmware/src/pins.h`) so that a motor or a larger button can be
added later. The pin map below is the plan made before the kit arrived.
Do not move anything onto GPIO 0, 2, 5, 12 or 15 (start-up pins) or use
GPIO 34 to 39 as outputs (input only).

![Pin map](diagrams/saathi_pin_map.png)

## Add-on circuits (designed, not built)

![Add-on circuits](diagrams/saathi_wrist_addons.png)

**Vibration motor.** GPIO26 through 1 kΩ to the base of a 2N2222, 10 kΩ from
base to ground so the motor stays off while the ESP32 starts, emitter to
ground, motor between 3V3 and the collector, 1N4148 across the motor with the
band towards 3V3. The 1 kΩ resistor gives about 2.6 mA of base current, enough
for a coin motor. Check the transistor's pin order with a multimeter's diode
test before fitting it: the base reads about 0.6 V to both other legs.

**Glove button.** A large push button between GPIO27 and ground. The internal
pull-up is used. The BOOT button on the motherboard does the same job, so this
is only needed once the unit is in a case.

**Battery.** Li-ion cell, TP4056 charger with protection, slide switch, MT3608
boost converter, motherboard 5 V input. Set the MT3608 to 5.0 V with a
multimeter before it is connected to anything; they often ship set much
higher. Two 100 kΩ resistors from the switched battery line to ground, with
the midpoint on GPIO34, let the firmware read the cell voltage.

None of these was built. The wearable runs from USB power banks and uses the
kit's buzzer. Measured with a phone sound meter it gives 66 to 70 dB(A) at
3 m, against the 95 dB(A) we aimed for, so a separate sounder is the next
hardware step.

## Two-part wearable

The MPU6050 has to be on the foot; the display and the controls have to be
where the wearer can see and reach them. The organisers confirmed on
18 December 2026 that additional ESP32 modules may be used as long as the
MYOSA boards remain part of the system, so the wearable is built in two parts
linked by ESP-NOW:

| Unit | Controller | MYOSA boards on it | Firmware | Job |
|---|---|---|---|---|
| Boot unit | ESP32 dev board | MPU6050, BMP180 | `pio run -e boot` | sampling, navigation filter, floor confirmation, packets to the command station |
| Wrist unit | MYOSA motherboard | OLED, APDS9960, buzzer module | `pio run -e wrist` | display, glove controls, man-down alarm |

The barometer sits on the boot with the IMU, so the position and the floor
never depend on the radio. The radio carries only a summary ten times a
second (see `protocol.md`); a lost packet is replaced by the next one. If the
wrist unit hears nothing for 1.5 s it shows a fault and freezes the man-down
timer.

Boot unit wiring, four jumper wires from the pin socket of the MPU6050 board:

| MPU6050 board | ESP32 dev board |
|---|---|
| VCC | 3V3 |
| GND | GND |
| SDA | GPIO21 |
| SCL | GPIO22 |

The BMP180 board is chained to the MPU6050 board with a JST cable.

The single-board build (`pio run -e wearable`, every board on the
motherboard) is kept for bench work. A wired boot link (`wearable_cable`) was
the original proposal; it is not used, because at 100 kHz the gyro of the
kit's MPU6050 board is several times noisier (see `bringup.md`).

![Boot link options](diagrams/saathi_boot_link_options.png)

## Shoe mount

`hardware/boot_mount/boot_mount.scad` is a printed plate for the two sensor
boards of the boot unit. Each board is screwed to four posts on its 1.5 inch
hole pattern with M3 screws, 11.5 mm above the plate so that its header pins
touch nothing. The plate sits on the toe area ahead of the laces on a piece of
foam, held by a strap through the two side ears and a tie from the rear tab
to the first lace crossing. The ESP32 is tied down separately and its jumper
wires are tied to the rear tab.

Printed in PLA: 0.2 mm layers, 4 walls, 5 top and bottom layers, 25 % gyroid
infill, no supports, about 20 g.

![Shoe mount](../hardware/boot_mount/preview.png)

The board may sit at a tilt; the filter measures the tilt at every start. The
direction the board faces is set once (`FORWARD_DEG`, see `bringup.md`).

## Wrist mount

`hardware/wrist_mount/wrist_mount.scad` is a printed plate for the forearm
with the motherboard, the OLED board and the APDS9960 board in a row, each on
four posts. It is worn with the motherboard towards the hand, the APDS9960 in
the middle and the OLED nearest the elbow, so the display is turned through
180 degrees in the firmware (`OLED_ROTATION=2` in `platformio.ini`). The plate is 182 mm by 58 mm, with two pairs of strap
slots and two tie holes at each end.

The screw holes are slots. The motherboard's hole spacing was taken with a
ruler (40 mm across, about 70 mm along), so its slots allow 2 mm either way
along the board. `fit_test.stl` is the four motherboard posts on a thin
frame, to be printed and tried before the full plate.

Printed on 27 December 2026. All three boards fit and screw down. As built,
the APDS9960 board is in the middle bay and the OLED in the end bay; the two
bays are identical, so either order works.

![Wrist mount](../hardware/wrist_mount/preview.png)

## Notes on the kit as received

- The MPU6050 board answers at 0x69 with identity 0x70 (an MPU6500-family
  part). The firmware accepts 0x68 and 0x70.
- The APDS9960 board reports identity 0x9E.
- Each sensor board has two JST connectors for the chain and a 4-pin socket
  (SCL, SDA, GND, VCC) that takes ordinary jumper wires.
- The buzzer is a separate 3-pin module that plugs onto the motherboard
  header; it is driven from GPIO12.

## Electrical checklist

Items 2 to 4 apply only if the add-on circuits are built.

1. All sensor boards on 3.3 V. The APDS9960 is not 5 V tolerant.
2. MT3608 set to 5.0 V before connecting.
3. Motors and external buzzers only through a transistor, never straight from
   a GPIO.
4. Diode band towards the positive supply.
5. Unplug USB before changing wiring.
6. Keep the barometer's vent hole uncovered and out of direct airflow.
