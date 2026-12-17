// Glove inputs for the SAATHI wearable: hand gestures over the APDS9960
// proximity channel, and the push button.
//
// Only proximity is used, not the direction-sensing gesture engine. A gloved
// hand passing over the sensor gives one short reflection pulse whatever its
// direction, and one register read every 20 ms keeps the shared I2C bus free
// for the 200 Hz IMU.
#pragma once
#include "mandown.h"

namespace saathi {

class Hover {
public:
  static constexpr int RISE = 40; // counts above the background to count as near
  static constexpr int FALL = 25; // lower release level, so the edge does not chatter
  static constexpr uint32_t SWIPE_MIN_MS = 40;
  static constexpr uint32_t SWIPE_MAX_MS = 900;
  static constexpr uint32_t HOLD_MS = 3000;
  static constexpr uint32_t STUCK_MS = 10000;

  bool near() const { return near_; }
  int background() const { return int(background_ + 0.5f); }

  // Call every 20 ms with the raw proximity reading (0 to 255).
  Input step(uint32_t now, uint8_t proximity) {
    if (!primed_) {
      primed_ = true;
      background_ = proximity;
      return Input::None;
    }
    const bool raw = proximity > background_ + (near_ ? FALL : RISE);
    Input result = Input::None;
    if (raw == near_) {
      streak_ = 0;
    } else if (++streak_ >= 2) { // two readings in a row before changing state
      streak_ = 0;
      near_ = raw;
      if (near_) {
        since_ = now;
        held_ = false;
      } else {
        const uint32_t width = now - since_;
        if (!held_ && width >= SWIPE_MIN_MS && width <= SWIPE_MAX_MS)
          result = Input::Swipe;
      }
    }
    if (near_) {
      if (!held_ && now - since_ >= HOLD_MS) {
        held_ = true;
        result = Input::Hold;
      }
      // Something has settled in front of the sensor (a sleeve, a resting
      // glove). Accept it as the new background instead of staying "near".
      if (now - since_ >= STUCK_MS) {
        background_ = proximity;
        near_ = false;
      }
    } else {
      background_ += 0.02f * (proximity - background_);
    }
    return result;
  }

private:
  float background_ = 0;
  bool primed_ = false, near_ = false, held_ = false;
  uint8_t streak_ = 0;
  uint32_t since_ = 0;
};

class Button {
public:
  static constexpr uint32_t DEBOUNCE_MS = 30;
  static constexpr uint32_t LONG_MS = 2000;

  // Call every 20 ms. `down` is true while the button is pressed.
  Input step(uint32_t now, bool down) {
    if (down != raw_) {
      raw_ = down;
      changed_ = now;
    }
    if (now - changed_ < DEBOUNCE_MS)
      return Input::None;
    if (raw_ && !pressed_) {
      pressed_ = true;
      fired_ = false;
      since_ = now;
    } else if (raw_ && !fired_ && now - since_ >= LONG_MS) {
      fired_ = true;
      return Input::LongPress;
    } else if (!raw_ && pressed_) {
      pressed_ = false;
      if (!fired_)
        return Input::Press;
    }
    return Input::None;
  }

private:
  bool raw_ = false, pressed_ = false, fired_ = false;
  uint32_t changed_ = 0, since_ = 0;
};

} // namespace saathi
