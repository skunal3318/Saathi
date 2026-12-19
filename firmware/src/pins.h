// Pin map for the MYOSA motherboard (ESP32-WROOM-32E).
// The LED, buzzer and I2C pins are the ones documented by MYOSA. The motor
// and glove-button pins are our own add-ons and must be checked against the header silkscreen.
#pragma once
#include <Arduino.h>

#ifndef I2C_HZ
#define I2C_HZ 400000
#endif

constexpr int PIN_SDA = 21;
constexpr int PIN_SCL = 22;
constexpr int PIN_LED = 2;     // blue LED on the motherboard
constexpr int PIN_BUZZER = 12; // on-board buzzer, active high
constexpr int PIN_MOTOR = 26;  // vibration motor through a 2N2222 (add-on)
constexpr int PIN_BUTTON = 0;  // BOOT button, active low, free once the board has started
constexpr int PIN_GLOVE_BUTTON = 27; // optional large button to GND (add-on)

inline bool buttonDown() {
  return digitalRead(PIN_BUTTON) == LOW || digitalRead(PIN_GLOVE_BUTTON) == LOW;
}
