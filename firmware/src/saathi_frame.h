// Radio packets shared by the wearable and the gateway.
//
// Frame: ten IMU samples plus the latest barometer reading, 196 bytes, sent
//        20 times a second. Unchanged from protocol version 2.
// Event: a 20-byte notice for alarm and control actions taken on the wearable.
// NavReport: the position and guidance computed on the wearable itself, 48
//        bytes, twice a second.
#pragma once
#include <Arduino.h>
#include <WiFi.h>
#include <cstring>
#include <esp_now.h>
#include <esp_system.h>
#include <esp_wifi.h>

constexpr uint8_t RADIO_CHANNEL = 1;

struct Sample {
  uint32_t us;
  int16_t a[3], g[3];
};

struct Frame {
  uint16_t magic = 0x5341;
  uint8_t version = 2, fault = 0;
  uint32_t session = 0, number = 0, first = 0, baroCount = 0, baroUs = 0;
  int32_t pressure = 0;
  int16_t temp10 = 0;
  uint16_t txErrors = 0;
  Sample samples[10] = {};
  uint32_t crc = 0;
};

struct Event {
  uint16_t magic = 0x4553;
  uint8_t version = 1, code = 0;
  uint32_t session = 0, number = 0, us = 0;
  uint32_t crc = 0;
};

struct NavReport {
  enum : uint8_t {
    ALIGNED = 1,
    RETURNING = 2,
    GAP = 4,
    HAS_ANGLE = 8,
    CALIBRATED = 16,
    BARO_READY = 32, // pressure baseline taken; floor changes can be confirmed
  };
  uint16_t magic = 0x4e53;
  uint8_t version = 1, flags = 0;
  uint32_t session = 0, number = 0, us = 0;
  int32_t xCm = 0, yCm = 0;  // position in the frame fixed at alignment
  uint32_t pathCm = 0;       // distance walked
  int16_t heightCm = 0;      // sum of stair rises
  int8_t floor = 0;          // confirmed by the barometer
  uint8_t cue = 0;           // Cue in guide.h
  uint16_t steps = 0;
  int16_t angleDdeg = 0;     // turn to the next breadcrumb, 0.1 degree, positive = left
  uint16_t rangeCm = 0;      // distance to the next breadcrumb
  uint16_t breadcrumbs = 0;
  uint16_t filterUs = 0;     // average filter time per sample
  uint16_t dropped = 0;      // samples the filter did not get
  uint32_t crc = 0;
};

static_assert(sizeof(Sample) == 16 && sizeof(Frame) == 196 && sizeof(Event) == 20 &&
                  sizeof(NavReport) == 48,
              "Unexpected wire layout");

// CRC-32 (IEEE), the same polynomial as zlib.crc32 on the laptop side.
inline uint32_t crc32(const uint8_t *data, size_t n) {
  uint32_t c = ~0u;
  for (size_t i = 0; i < n; i++) {
    c ^= data[i];
    for (int bit = 0; bit < 8; bit++)
      c = (c >> 1) ^ ((c & 1) ? 0xedb88320u : 0u);
  }
  return ~c;
}

template <typename T> uint32_t checksum(const T &packet) {
  return crc32(reinterpret_cast<const uint8_t *>(&packet), sizeof(T) - 4);
}

// One text line per packet on the serial port: a prefix character, the packet
// in hexadecimal, and a newline. '@' marks a Frame, '!' an Event and '$' a
// NavReport.
template <typename T> size_t hexLine(char prefix, const T &packet, char *out) {
  static const char digits[] = "0123456789abcdef";
  auto p = reinterpret_cast<const uint8_t *>(&packet);
  out[0] = prefix;
  for (size_t i = 0; i < sizeof(T); i++) {
    out[2 * i + 1] = digits[p[i] >> 4];
    out[2 * i + 2] = digits[p[i] & 15];
  }
  out[2 * sizeof(T) + 1] = '\n';
  return 2 * sizeof(T) + 2;
}

inline void haltBoard(const char *why) {
  for (;;) {
    Serial.printf("# fatal %s\n", why);
    delay(1000);
  }
}

inline void radio() {
  if (!WiFi.mode(WIFI_STA))
    haltBoard("STA");
  WiFi.disconnect();
  delay(150);
  if (esp_wifi_set_channel(RADIO_CHANNEL, WIFI_SECOND_CHAN_NONE) != ESP_OK ||
      esp_now_init() != ESP_OK)
    haltBoard("ESP-NOW channel");
}
