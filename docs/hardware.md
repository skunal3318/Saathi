# Hardware

## Boards

| Board | Chip | I2C address | Used for |
|---|---|---|---|
| MYOSA motherboard | ESP32-WROOM-32E | | sampling, alarm logic, radio, display |
| Accelerometer + gyroscope | MPU6050 | 0x69 | foot motion (boot pod) |
| Barometric pressure | BMP180 | 0x77 | confirming floor changes |
| Light, proximity and gesture | APDS9960 | 0x39 | glove controls |
| OLED display | SSD1306, 128 x 64 | 0x3C | status for the wearer |
| Gateway | any ESP32 dev board | | ESP-NOW receiver on the laptop |

The sensor boards connect to the motherboard's I2C port with 4-wire JST cables
(3V3, GND, SDA, SCL) and can be chained. The bus runs at 100 kHz.

![Bench wiring](diagrams/saathi_bench_wiring.png)

## Pins

| GPIO | Function | Where | Status |
|---|---|---|---|
| 21 | I2C SDA | JST port | documented by MYOSA |
| 22 | I2C SCL | JST port | documented by MYOSA |
| 2 | blue LED | on the motherboard | documented by MYOSA |
| 12 | buzzer, active high | on the motherboard | documented by MYOSA |
| 0 | BOOT button, used as the control button | on the motherboard | standard ESP32 |
| 26 | vibration motor driver | header, add-on | provisional |
| 27 | glove button to GND | header, add-on | provisional |
| 32 | SDA of the second I2C bus (boot cable) | header, add-on | provisional |
| 33 | SCL of the second I2C bus (boot cable) | header, add-on | provisional |
| 34 | battery voltage through a divider | header, add-on | provisional |

Provisional pins have to be checked against the header silkscreen. They are set
in `firmware/src/pins.h` and, for the second bus, in `firmware/platformio.ini`.
Do not move anything onto GPIO 0, 2, 5, 12 or 15 (start-up pins) or use
GPIO 34 to 39 as outputs (input only).

![Pin map](diagrams/saathi_pin_map.png)

## Add-on circuits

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

Not built yet: the battery chain, the motor driver and the louder alarm stage.
The on-board buzzer is used for now. It is not expected to reach the 95 dBA at
3 m of a PASS device; the measured level will be reported.

## Boot pod link

![Boot link options](diagrams/saathi_boot_link_options.png)

The MPU6050 has to be on the foot, the rest is worn on the wrist. Two ways to
connect them:

- **Cable (as proposed).** About 1.8 m of 4-core shielded cable from the
  MPU6050 board to the motherboard's second I2C controller at 100 kHz. Build
  the firmware with `pio run -e wearable_cable`.
- **Radio (current prototype).** A small ESP32 on the boot reads the MPU6050
  and sends ESP-NOW frames. No cable to snag, but a second controller and
  battery on the wearer.

## Electrical checklist

1. All sensor boards on 3.3 V. The APDS9960 is not 5 V tolerant.
2. MT3608 set to 5.0 V before connecting.
3. Motors and external buzzers only through a transistor, never straight from
   a GPIO.
4. Diode band towards the positive supply.
5. Unplug USB before changing wiring.
6. Keep the barometer's vent hole uncovered and out of direct airflow.
