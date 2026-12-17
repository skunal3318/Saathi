// SAATHI command-station gateway. Any ESP32 dev board on the laptop's USB
// port. Receives the wearable's ESP-NOW packets and forwards each one as a
// line of text at 460800 baud: '@' + hex for a Frame, '!' + hex for an Event,
// '$' + hex for a NavReport.
// Once a second it prints "# gw received lost overflow bad".
#include "saathi_frame.h"
#include <atomic>
#include <freertos/FreeRTOS.h>
#include <freertos/queue.h>

struct Packet {
  uint8_t length;
  uint8_t data[sizeof(Frame)];
};

static QueueHandle_t inbox;
static std::atomic<uint32_t> overflow{0}, bad{0};

// Runs in the Wi-Fi task: check the packet and queue it, nothing more.
static void receive(const esp_now_recv_info_t *, const uint8_t *data, int len) {
  Packet p;
  if (len == sizeof(Frame)) {
    Frame f;
    memcpy(&f, data, sizeof f);
    if (f.magic != 0x5341 || f.version != 2 || f.crc != checksum(f)) {
      ++bad;
      return;
    }
  } else if (len == sizeof(Event)) {
    Event e;
    memcpy(&e, data, sizeof e);
    if (e.magic != 0x4553 || e.version != 1 || e.crc != checksum(e)) {
      ++bad;
      return;
    }
  } else if (len == sizeof(NavReport)) {
    NavReport r;
    memcpy(&r, data, sizeof r);
    if (r.magic != 0x4e53 || r.version != 1 || r.crc != checksum(r)) {
      ++bad;
      return;
    }
  } else {
    return; // some other ESP-NOW device on the channel
  }
  p.length = uint8_t(len);
  memcpy(p.data, data, len);
  if (xQueueSend(inbox, &p, 0) != pdTRUE)
    ++overflow;
}

void setup() {
  Serial.setTxBufferSize(4096);
  Serial.begin(460800);
  inbox = xQueueCreate(32, sizeof(Packet));
  if (!inbox)
    haltBoard("queue");
  radio();
  if (esp_now_register_recv_cb(receive) != ESP_OK)
    haltBoard("callback");
  Serial.println("# SAATHI gateway, channel 1");
}

void loop() {
  static uint32_t last = 0, session = 0, received = 0, lost = 0, report = 0;
  Packet p;
  if (xQueueReceive(inbox, &p, 1) == pdTRUE) {
    char line[2 * sizeof(Frame) + 2];
    if (p.length == sizeof(Event)) {
      Event e;
      memcpy(&e, p.data, sizeof e);
      Serial.write(reinterpret_cast<uint8_t *>(line), hexLine('!', e, line));
    } else if (p.length == sizeof(NavReport)) {
      NavReport r;
      memcpy(&r, p.data, sizeof r);
      Serial.write(reinterpret_cast<uint8_t *>(line), hexLine('$', r, line));
    } else {
      Frame f;
      memcpy(&f, p.data, sizeof f);
      if (session != f.session) { // wearable restarted
        session = f.session;
        received = lost = 0;
      }
      const uint32_t delta = f.number - last;
      if (received && (!delta || delta >= 0x80000000u))
        return; // repeated or out of order
      if (received)
        lost += delta - 1;
      last = f.number;
      ++received;
      Serial.write(reinterpret_cast<uint8_t *>(line), hexLine('@', f, line));
    }
  }
  if (millis() - report >= 1000) {
    report = millis();
    Serial.printf("# gw %u %u %u %u\n", unsigned(received), unsigned(lost),
                  unsigned(overflow.load()), unsigned(bad.load()));
  }
}
