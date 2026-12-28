// Man-down alarm and manual Mayday logic for the SAATHI wearable.
// Plain C++ with no hardware access, so it also builds and runs on a laptop
// (see firmware/host_tests).
//
// Timing follows the PASS convention: pre-alarm after 20 s without motion,
// full alarm at 30 s. A full alarm or a Mayday stays latched until the wearer
// resets it on purpose; movement alone does not clear it.
#pragma once
#include <stdint.h>

namespace saathi {

enum class Mode : uint8_t { Ok, PreAlarm, Alarm, MaydayPrompt, Mayday, Fault };

// What the wearer did since the last step.
enum class Input : uint8_t { None, Swipe, Hold, Press, LongPress };

// Notices sent to the command station. The values are the wire codes.
enum class Notice : uint8_t {
  None = 0,
  Cancel = 1,        // pre-alarm cancelled by swipe or button
  MaydayRequest = 2, // hand held over the sensor for 3 s
  MaydayConfirm = 3, // request confirmed by swipe or button
  Clear = 4,         // latched alarm or Mayday reset by the wearer
  Return = 5,        // wearer asked for back-to-exit guidance
  PreAlarm = 6,
  Alarm = 7,
  // Every gesture the sensor recognises, whether or not it did anything.
  // Sent by the wrist unit so false triggers can be counted while it is worn.
  GloveSwipe = 8,
  GloveHold = 9,
};

struct Outputs {
  bool buzzer, led, motor;
};

class ManDown {
public:
  static constexpr uint32_t PRE_ALARM_MS = 20000;
  static constexpr uint32_t ALARM_MS = 30000;
  static constexpr uint32_t PROMPT_MS = 5000;

  Mode mode() const { return mode_; }
  uint32_t stillMs(uint32_t now) const { return started_ ? now - lastMotion_ : 0; }

  // Call at a steady rate (50 Hz in the firmware). `moving` is true if the IMU
  // saw motion since the previous call. `sensorsOk` false freezes the timer: a
  // pulled cable must read as a fault, never as a motionless wearer.
  Notice step(uint32_t now, bool moving, bool sensorsOk, Input in) {
    if (!started_) {
      started_ = true;
      lastMotion_ = now;
    }
    const bool latched = mode_ == Mode::Alarm || mode_ == Mode::Mayday;
    if (!sensorsOk) {
      lastMotion_ = now;
      if (!latched)
        mode_ = Mode::Fault;
    } else if (mode_ == Mode::Fault) {
      mode_ = Mode::Ok;
      lastMotion_ = now;
    } else if (moving) {
      lastMotion_ = now;
    }
    const uint32_t still = now - lastMotion_;
    const bool confirm = in == Input::Swipe || in == Input::Press;
    const bool reset = in == Input::Hold || in == Input::LongPress;

    switch (mode_) {
    case Mode::Ok:
      if (in == Input::Hold) {
        mode_ = Mode::MaydayPrompt;
        promptAt_ = now;
        return Notice::MaydayRequest;
      }
      if (in == Input::LongPress)
        return Notice::Return;
      if (still >= PRE_ALARM_MS) {
        mode_ = Mode::PreAlarm;
        return Notice::PreAlarm;
      }
      break;
    case Mode::PreAlarm:
      if (moving) {
        mode_ = Mode::Ok;
      } else if (confirm) {
        mode_ = Mode::Ok;
        lastMotion_ = now;
        return Notice::Cancel;
      } else if (still >= ALARM_MS) {
        mode_ = Mode::Alarm;
        return Notice::Alarm;
      }
      break;
    case Mode::MaydayPrompt:
      if (confirm) {
        mode_ = Mode::Mayday;
        return Notice::MaydayConfirm;
      }
      if (still >= ALARM_MS) {
        mode_ = Mode::Alarm;
        return Notice::Alarm;
      }
      if (now - promptAt_ >= PROMPT_MS)
        mode_ = Mode::Ok;
      break;
    case Mode::Alarm:
    case Mode::Mayday:
      if (reset) {
        mode_ = Mode::Ok;
        lastMotion_ = now;
        return Notice::Clear;
      }
      break;
    case Mode::Fault:
      break;
    }
    return Notice::None;
  }

private:
  Mode mode_ = Mode::Ok;
  uint32_t lastMotion_ = 0, promptAt_ = 0;
  bool started_ = false;
};

// Sound, light and vibration pattern for each mode.
inline Outputs outputs(Mode mode, uint32_t now) {
  bool on;
  switch (mode) {
  case Mode::PreAlarm: // one short beep a second
    on = now % 1000 < 120;
    return {on, on, on};
  case Mode::Alarm:
  case Mode::Mayday: // loud and nearly continuous
    on = now % 600 < 400;
    return {on, on, on};
  case Mode::MaydayPrompt: { // double chirp, asks for confirmation
    const uint32_t p = now % 1000;
    on = p < 80 || (p >= 160 && p < 240);
    return {on, on, false};
  }
  case Mode::Fault: // rare chirp, fast LED
    return {now % 4000 < 60, now % 400 < 200, false};
  default: // heartbeat blink so a working unit is visible
    return {false, now % 2000 < 40, false};
  }
}

inline const char *name(Mode mode) {
  switch (mode) {
  case Mode::PreAlarm:
    return "PRE-ALARM";
  case Mode::Alarm:
    return "ALARM";
  case Mode::MaydayPrompt:
    return "MAYDAY?";
  case Mode::Mayday:
    return "MAYDAY";
  case Mode::Fault:
    return "SENSOR FAULT";
  default:
    return "OK";
  }
}

} // namespace saathi
