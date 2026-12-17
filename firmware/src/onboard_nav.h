// Navigation task of the wearable.
//
// The sampling loop must never wait, so the filter does not run inside it.
// Each IMU sample is copied into a queue and a separate task on the other
// processor core runs the filter and the return guidance. The loop reads the
// result as a snapshot whenever it redraws the screen.
#pragma once
#include "calibration.h"
#include "saathi_frame.h"
#include <freertos/FreeRTOS.h>
#include <freertos/queue.h>
#include <freertos/task.h>
#include <nav_core.h>

// Direction of the toe measured from the sensor X axis, in degrees. Depends
// on how the MPU6050 board sits on the boot; see docs/bringup.md.
#ifndef FORWARD_DEG
#define FORWARD_DEG -90
#endif

// Height of one flight of stairs in the building, in metres. A floor change
// is confirmed when the pressure change on a landing is close to this.
#ifndef FLIGHT_RISE_M
#define FLIGHT_RISE_M 1.32
#endif

namespace onboard {

using Snapshot = NavSnapshot;

enum Kind : uint8_t { IMU, BEGIN_RETURN };

struct Message {
  Kind kind;
  bool hasBaro;
  Sample sample;
  BaroReading baro;
};

// The heading is only valid with the foot on the ground. Between stances the
// last arrow stays on the screen for this long.
constexpr uint32_t ARROW_HOLD_US = 3000000;

static NavCore core{nav_t(FORWARD_DEG), FLIGHT_RISE_M};
static QueueHandle_t inbox;
static portMUX_TYPE lock = portMUX_INITIALIZER_UNLOCKED;
static Snapshot shared;
static volatile uint32_t droppedCount;

static void run(void *) {
  Message m;
  uint32_t spent = 0, worst = 0, count = 0, meanUs = 0, worstUs = 0;
  uint32_t arrowAt = 0;
  float arrowDeg = 0;
  bool haveArrow = false;
  ReturnAnswer answer = ReturnAnswer::Started;
  uint32_t requests = 0;
  for (;;) {
    if (xQueueReceive(inbox, &m, portMAX_DELAY) != pdTRUE)
      continue;
    if (m.kind == BEGIN_RETURN) {
      answer = core.beginReturn();
      requests++;
    } else {
      const uint32_t start = micros();
      core.feed(m.sample.us, m.sample.a, m.sample.g, m.hasBaro ? &m.baro : nullptr);
      const uint32_t took = micros() - start;
      spent += took;
      if (took > worst)
        worst = took;
      if (++count == 200) {
        meanUs = spent / count;
        worstUs = worst;
        spent = worst = count = 0;
      }
    }
    Snapshot s;
    s.view = core.view();
    if (s.view.hasAngle) {
      haveArrow = true;
      arrowDeg = s.view.angle;
      arrowAt = m.sample.us;
    }
    const bool following = s.view.returning &&
                           (s.view.hasAngle || s.view.cue == Cue::WaitForStance);
    if (!following || m.sample.us - arrowAt > ARROW_HOLD_US)
      haveArrow = false;
    s.arrow = haveArrow;
    s.arrowDeg = arrowDeg;
    s.meanUs = meanUs;
    s.worstUs = worstUs;
    s.dropped = droppedCount;
    s.answer = answer;
    s.requests = requests;
    portENTER_CRITICAL(&lock);
    shared = s;
    portEXIT_CRITICAL(&lock);
  }
}

inline bool begin() {
  if (ACCEL_CALIBRATED) {
    const nav_t bias[3] = {ACCEL_BIAS_MPS2[0], ACCEL_BIAS_MPS2[1], ACCEL_BIAS_MPS2[2]};
    const nav_t scale[3] = {ACCEL_SCALE[0], ACCEL_SCALE[1], ACCEL_SCALE[2]};
    core.setCalibration(bias, scale);
  }
  inbox = xQueueCreate(64, sizeof(Message));
  // Core 0, below the radio tasks. The sampling loop runs on core 1.
  return inbox && xTaskCreatePinnedToCore(run, "nav", 8192, nullptr, 2, nullptr, 0) == pdPASS;
}

// One IMU sample, with the barometer reading that arrived since the last
// sample if there was one.
inline void push(const Sample &sample, const BaroReading *baro) {
  Message m{IMU, baro != nullptr, sample, baro ? *baro : BaroReading{}};
  if (xQueueSend(inbox, &m, 0) != pdTRUE)
    droppedCount = droppedCount + 1;
}

// The wearer asked for the way back. `us` is the current micros().
inline void requestReturn(uint32_t us) {
  Message m{BEGIN_RETURN, false, {}, {}};
  m.sample.us = us;
  xQueueSend(inbox, &m, 0);
}

inline Snapshot snapshot() {
  portENTER_CRITICAL(&lock);
  Snapshot s = shared;
  portEXIT_CRITICAL(&lock);
  return s;
}

} // namespace onboard
