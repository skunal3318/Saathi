// Register-level drivers for the three MYOSA sensor boards SAATHI reads:
// MPU6050 (accelerometer + gyroscope), BMP180 (barometer) and APDS9960
// (proximity). Written against the registers instead of the stock libraries
// because the foot IMU needs +/-16 g, +/-2000 deg/s and a steady 200 Hz, and
// every bus transaction has to be short enough to fit between IMU samples.
#pragma once
#include "baro.h"
#include "pins.h"
#include <Arduino.h>
#include <Wire.h>

namespace bus {

inline bool read(TwoWire &wire, uint8_t address, uint8_t reg, uint8_t *out, size_t n) {
  wire.beginTransmission(address);
  wire.write(reg);
  if (wire.endTransmission(false) != 0 || wire.requestFrom(address, n) != n)
    return false;
  while (n--)
    *out++ = wire.read();
  return true;
}

inline bool write(TwoWire &wire, uint8_t address, uint8_t reg, uint8_t value) {
  wire.beginTransmission(address);
  wire.write(reg);
  wire.write(value);
  return wire.endTransmission() == 0;
}

inline bool present(TwoWire &wire, uint8_t address) {
  wire.beginTransmission(address);
  return wire.endTransmission() == 0;
}

inline uint16_t wordBE(const uint8_t *p) { return (uint16_t(p[0]) << 8) | p[1]; }

} // namespace bus

// MPU6050 at 200 Hz, +/-16 g (2048 counts per g), +/-2000 deg/s (16.4 counts
// per deg/s), 44 Hz low-pass. The MYOSA board answers at 0x69, common breakout
// modules at 0x68. Identity 0x70 is an MPU6500-family part sold as an MPU6050;
// it needs its accelerometer filter set separately.
struct Imu {
  TwoWire *wire = &Wire;
  uint8_t address = 0, id = 0;

  bool find() {
    for (uint8_t candidate : {0x69, 0x68}) {
      uint8_t who;
      if (bus::read(*wire, candidate, 0x75, &who, 1) && (who == 0x68 || who == 0x70)) {
        address = candidate;
        id = who;
        return true;
      }
    }
    return false;
  }

  bool configure() {
    // Device reset. The chip may restart before it acknowledges the command,
    // so the answer is not checked here; the writes below fail if it is absent.
    bus::write(*wire, address, 0x6b, 0x80);
    delay(120);
    if (!bus::write(*wire, address, 0x6b, 0x01)) // wake, gyro PLL clock
      return false;
    delay(50);
    return bus::write(*wire, address, 0x1a, 3) &&      // low-pass 44 Hz
           bus::write(*wire, address, 0x19, 0) &&      // new output every 1 ms
           bus::write(*wire, address, 0x1b, 0x18) &&   // +/-2000 deg/s
           bus::write(*wire, address, 0x1c, 0x18) &&   // +/-16 g
           (id != 0x70 || bus::write(*wire, address, 0x1d, 3)) &&
           bus::write(*wire, address, 0x38, 1);        // data-ready flag
  }

  // A supply glitch can put the chip back to its power-on ranges without any
  // bus error. Checked once a second.
  bool configIntact() {
    uint8_t who, c[4];
    return bus::read(*wire, address, 0x75, &who, 1) && who == id &&
           bus::read(*wire, address, 0x19, c, 4) && c[0] == 0 && c[1] == 3 &&
           c[2] == 0x18 && c[3] == 0x18;
  }

  // Not used for sampling. On the MYOSA MPU6050 board every transaction with
  // the chip leaves a mark on the gyro output, and asking for this flag
  // between samples raised the noise at rest from 0.4 to 12 deg/s. The
  // firmware reads once every 5 ms by its own clock instead; the chip
  // refreshes its output every 1 ms, so each read is at most 1 ms old.
  // Kept for the noise check (imu_noise.cpp).
  bool dataReady(bool &ready) {
    uint8_t status;
    if (!bus::read(*wire, address, 0x3a, &status, 1))
      return false;
    ready = status & 1;
    return true;
  }

  bool read(int16_t a[3], int16_t g[3]) {
    uint8_t d[14];
    if (!bus::read(*wire, address, 0x3b, d, 14))
      return false;
    for (int j = 0; j < 3; j++) {
      a[j] = int16_t(bus::wordBE(d + 2 * j));
      g[j] = int16_t(bus::wordBE(d + 8 + 2 * j));
    }
    return true;
  }
};

// BMP180. A conversion takes 5 ms (temperature) or 26 ms (pressure at the
// highest oversampling), so the wearable starts one, goes back to the IMU and
// collects the result later. measure() is the blocking version for tests.
struct Baro {
  static constexpr uint8_t ADDRESS = 0x77;
  static constexpr int OVERSAMPLING = 3;
  int32_t coeff[11] = {};
  int32_t rawTemp = 0;

  bool identify() {
    uint8_t chip;
    return bus::read(Wire, ADDRESS, 0xd0, &chip, 1) && chip == 0x55;
  }

  bool begin() {
    uint8_t d[22];
    if (!identify() || !bus::read(Wire, ADDRESS, 0xaa, d, 22))
      return false;
    for (int i = 0; i < 11; i++) {
      uint16_t v = bus::wordBE(d + 2 * i);
      if (v == 0 || v == 0xffff)
        return false;
      coeff[i] = (i >= 3 && i <= 5) ? int32_t(v) : int16_t(v);
    }
    return true;
  }

  bool startTemperature() { return bus::write(Wire, ADDRESS, 0xf4, 0x2e); }
  bool startPressure() { return bus::write(Wire, ADDRESS, 0xf4, 0x34 | (OVERSAMPLING << 6)); }

  bool converting(bool &busy) {
    uint8_t control;
    if (!bus::read(Wire, ADDRESS, 0xf4, &control, 1))
      return false;
    busy = control & 0x20;
    return true;
  }

  bool readTemperature() {
    uint8_t d[2];
    if (!bus::read(Wire, ADDRESS, 0xf6, d, 2))
      return false;
    rawTemp = bus::wordBE(d);
    return true;
  }

  // Pressure in Pa and temperature in tenths of a degree C.
  bool readPressure(int &pa, int &t10) {
    uint8_t d[3];
    if (!bus::read(Wire, ADDRESS, 0xf6, d, 3))
      return false;
    int32_t raw = (int32_t(bus::wordBE(d)) * 256 + d[2]) >> (8 - OVERSAMPLING);
    return compensate(coeff, rawTemp, raw, OVERSAMPLING, t10, pa);
  }

  bool measure(int &pa, int &t10) {
    if (!startTemperature())
      return false;
    delay(6);
    if (!readTemperature() || !startPressure())
      return false;
    delay(27);
    return readPressure(pa, t10);
  }
};

// APDS9960, proximity engine only. The LED runs at 100 mA with 3x boost and
// eight 16 us pulses so that a dark glove still reflects enough.
struct Prox {
  static constexpr uint8_t ADDRESS = 0x39;
  bool present = false;
  uint8_t id = 0;

  bool begin() {
    present = bus::read(Wire, ADDRESS, 0x92, &id, 1) &&
              (id == 0xab || id == 0x9c || id == 0xa8 || id == 0x9e) &&
              bus::write(Wire, ADDRESS, 0x80, 0x00) && // everything off while configuring
              bus::write(Wire, ADDRESS, 0x8e, 0x87) && // 16 us pulses, 8 of them
              bus::write(Wire, ADDRESS, 0x8f, 0x08) && // LED 100 mA, proximity gain 4x
              bus::write(Wire, ADDRESS, 0x90, 0x31) && // LED boost 300 %
              bus::write(Wire, ADDRESS, 0x80, 0x05);   // power on, proximity on
    return present;
  }

  bool read(uint8_t &value) { return bus::read(Wire, ADDRESS, 0x9c, &value, 1); }
};
