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

namespace onboard {

using Snapshot = NavSnapshot;

enum Kind : uint8_t { IMU, BEGIN_RETURN };

struct Message {
  Kind kind;
  Sample sample;
};

// The heading is only valid with the foot on the ground. Between stances the
// last arrow stays on the screen for this long.
constexpr uint32_t ARROW_HOLD_US = 3000000;

static NavCore core{nav_t(FORWARD_DEG)};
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
  for (;;) {
    if (xQueueReceive(inbox, &m, portMAX_DELAY) != pdTRUE)
      continue;
    if (m.kind == BEGIN_RETURN) {
      core.beginReturn();
    } else {
      const uint32_t start = micros();
      core.feed(m.sample.us, m.sample.a, m.sample.g);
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

inline void push(const Sample &sample) {
  Message m{IMU, sample};
  if (xQueueSend(inbox, &m, 0) != pdTRUE)
    droppedCount = droppedCount + 1;
}

// The wearer asked for the way back. `us` is the current micros().
inline void requestReturn(uint32_t us) {
  Message m{BEGIN_RETURN, {}};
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
