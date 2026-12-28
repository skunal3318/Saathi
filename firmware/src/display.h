// SSD1306 OLED on the shared I2C bus.
//
// Drawing goes into the Adafruit GFX buffer in RAM. Sending the whole 1 kB
// buffer in one go would hold the bus for about 100 ms at 100 kHz and the IMU
// would lose twenty samples. Instead the buffer is cut into 64 pieces of 16
// bytes, only the pieces that changed since the last refresh are sent, and
// each call to step() does one short transaction (under 2 ms at 100 kHz).
#pragma once
#include "pins.h"
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <Wire.h>

// 0 as the board is printed, 2 turned half a circle. Set in platformio.ini
// for the way the wrist unit is worn.
#ifndef OLED_ROTATION
#define OLED_ROTATION 0
#endif

struct Screen {
  static constexpr uint8_t ADDRESS = 0x3c;
  static constexpr int CHUNK = 16, CHUNKS = 1024 / CHUNK, PER_PAGE = 128 / CHUNK;

  Adafruit_SSD1306 gfx{128, 64, &Wire, -1, I2C_HZ, I2C_HZ};
  bool present = false;

  bool begin() {
    Wire.beginTransmission(ADDRESS);
    present = Wire.endTransmission() == 0 &&
              gfx.begin(SSD1306_SWITCHCAPVCC, ADDRESS, false, false);
    if (present) {
      // Page addressing: the write pointer stays inside one 128-byte page, so a
      // piece can be addressed with three one-byte commands.
      static const uint8_t pageMode[] = {0x00, 0x20, 0x02};
      Wire.beginTransmission(ADDRESS);
      Wire.write(pageMode, sizeof pageMode);
      present = Wire.endTransmission() == 0;
      gfx.setRotation(OLED_ROTATION);
      gfx.clearDisplay();
      gfx.setTextColor(SSD1306_WHITE);
      gfx.setTextWrap(false);
    }
    next_ = cursor_ = -1;
    repaint_ = true;
    dirty_ = false;
    return present;
  }

  // Call after drawing a new picture.
  void commit() { dirty_ = true; }
  bool idle() const { return next_ < 0 && !dirty_; }

  // Does the next transaction of a refresh. Returns true if it used the bus.
  bool step() {
    if (!present)
      return false;
    if (next_ < 0) {
      if (!dirty_)
        return false;
      dirty_ = false;
      memcpy(out_, gfx.getBuffer(), sizeof out_);
      next_ = 0;
    }
    while (next_ < CHUNKS && !repaint_ &&
           !memcmp(out_ + next_ * CHUNK, shown_ + next_ * CHUNK, CHUNK))
      next_++;
    if (next_ == CHUNKS) {
      next_ = -1;
      repaint_ = false;
      return false;
    }
    if (cursor_ != next_) { // move the display's write pointer to this piece
      const uint8_t column = (next_ % PER_PAGE) * CHUNK;
      const uint8_t seek[] = {0x00, uint8_t(0xb0 | (next_ / PER_PAGE)), uint8_t(column & 15),
                              uint8_t(0x10 | (column >> 4))};
      Wire.beginTransmission(ADDRESS);
      Wire.write(seek, sizeof seek);
      if (Wire.endTransmission() == 0)
        cursor_ = next_;
      else
        abandon();
      return true;
    }
    Wire.beginTransmission(ADDRESS);
    Wire.write(0x40);
    Wire.write(out_ + next_ * CHUNK, CHUNK);
    if (Wire.endTransmission() != 0) {
      abandon();
      return true;
    }
    memcpy(shown_ + next_ * CHUNK, out_ + next_ * CHUNK, CHUNK);
    next_++;
    cursor_ = next_ % PER_PAGE ? next_ : -1; // the pointer does not carry over to the next page
    if (next_ == CHUNKS) {
      next_ = -1;
      repaint_ = false;
    }
    return true;
  }

  // Blocking refresh for start-up screens and the board test.
  void flush() {
    commit();
    while (present && !idle())
      step();
  }

private:
  // A failed transfer leaves the panel in an unknown state: send everything
  // again on the next refresh.
  void abandon() {
    next_ = cursor_ = -1;
    repaint_ = true;
  }

  uint8_t out_[1024], shown_[1024];
  int next_ = -1, cursor_ = -1;
  bool dirty_ = false, repaint_ = true;
};
