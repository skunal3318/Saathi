// Laptop tests for the alarm and input logic used by the wearable firmware.
// Build and run:  make -C firmware/host_tests
#include "../lib/saathi_logic/src/inputs.h"
#include <cstdio>
#include <cstdlib>

using namespace saathi;

static int failures = 0;
#define CHECK(cond)                                                            \
  do {                                                                         \
    if (!(cond)) {                                                             \
      std::printf("FAIL line %d: %s\n", __LINE__, #cond);                      \
      ++failures;                                                              \
    }                                                                          \
  } while (0)

// Runs the alarm for `ms` with no motion and no input; returns the last notice seen.
static Notice idle(ManDown &m, uint32_t &t, uint32_t ms, bool ok = true) {
  Notice last = Notice::None;
  for (uint32_t end = t + ms; t < end; t += 20) {
    Notice n = m.step(t, false, ok, Input::None);
    if (n != Notice::None)
      last = n;
  }
  return last;
}

static void timing() {
  ManDown m;
  uint32_t t = 1000;
  CHECK(idle(m, t, 19900) == Notice::None && m.mode() == Mode::Ok);
  CHECK(idle(m, t, 200) == Notice::PreAlarm && m.mode() == Mode::PreAlarm);
  CHECK(idle(m, t, 9700) == Notice::None && m.mode() == Mode::PreAlarm);
  CHECK(idle(m, t, 400) == Notice::Alarm && m.mode() == Mode::Alarm);
}

static void cancelAndLatch() {
  ManDown m;
  uint32_t t = 0;
  idle(m, t, 21000);
  CHECK(m.mode() == Mode::PreAlarm);
  CHECK(m.step(t, false, true, Input::Hold) == Notice::None); // a resting hand must not cancel
  CHECK(m.step(t += 20, false, true, Input::Swipe) == Notice::Cancel);
  CHECK(m.mode() == Mode::Ok && m.stillMs(t) == 0);

  idle(m, t, 21000);
  CHECK(m.step(t += 20, true, true, Input::None) == Notice::None);
  CHECK(m.mode() == Mode::Ok); // movement ends a pre-alarm

  idle(m, t, 31000);
  CHECK(m.mode() == Mode::Alarm);
  for (int i = 0; i < 100; i++) // movement and swipes do not clear a full alarm
    m.step(t += 20, true, true, i % 7 ? Input::None : Input::Swipe);
  CHECK(m.mode() == Mode::Alarm);
  CHECK(m.step(t += 20, false, true, Input::Hold) == Notice::Clear);
  CHECK(m.mode() == Mode::Ok);
}

static void mayday() {
  ManDown m;
  uint32_t t = 0;
  m.step(t, true, true, Input::None);
  CHECK(m.step(t += 20, true, true, Input::Swipe) == Notice::None); // swipe alone does nothing
  CHECK(m.step(t += 20, true, true, Input::Hold) == Notice::MaydayRequest);
  CHECK(m.mode() == Mode::MaydayPrompt);
  for (uint32_t end = t + 5100; t < end; t += 20) // not confirmed: request expires
    m.step(t, true, true, Input::None);
  CHECK(m.mode() == Mode::Ok);

  m.step(t += 20, true, true, Input::Hold);
  CHECK(m.step(t += 2000, true, true, Input::Press) == Notice::MaydayConfirm);
  CHECK(m.mode() == Mode::Mayday);
  CHECK(m.step(t += 20, true, true, Input::LongPress) == Notice::Clear);
  CHECK(m.step(t += 20, true, true, Input::LongPress) == Notice::Return);
}

static void fault() {
  ManDown m;
  uint32_t t = 0;
  idle(m, t, 15000);
  idle(m, t, 60000, false); // cable pulled for a minute
  CHECK(m.mode() == Mode::Fault);
  CHECK(m.step(t += 20, false, true, Input::None) == Notice::None);
  CHECK(m.mode() == Mode::Ok && m.stillMs(t) == 0); // timer restarts after recovery
  idle(m, t, 31000);
  CHECK(m.mode() == Mode::Alarm);
  idle(m, t, 5000, false); // a fault does not hide a latched alarm
  CHECK(m.mode() == Mode::Alarm);
}

// Feeds a proximity pulse of the given width; returns the inputs produced.
static int pulse(Hover &h, uint32_t &t, uint32_t width, Input want) {
  int count = 0;
  for (uint32_t end = t + width; t < end; t += 20)
    count += h.step(t, 180) == want;
  for (uint32_t end = t + 400; t < end; t += 20)
    count += h.step(t, 12) == want;
  return count;
}

static void gestures() {
  Hover h;
  uint32_t t = 0;
  for (; t < 1000; t += 20)
    CHECK(h.step(t, 12) == Input::None);
  CHECK(pulse(h, t, 200, Input::Swipe) == 1);
  CHECK(pulse(h, t, 20, Input::Swipe) == 0);   // a single-sample glitch
  CHECK(pulse(h, t, 1500, Input::Swipe) == 0); // too slow for a swipe
  CHECK(pulse(h, t, 3500, Input::Hold) == 1);
  CHECK(pulse(h, t, 3500, Input::Swipe) == 0); // releasing a hold is not a swipe

  // A glove left on the sensor gives one hold, then becomes the background.
  int holds = 0;
  for (uint32_t end = t + 30000; t < end; t += 20)
    holds += h.step(t, 200) == Input::Hold;
  CHECK(holds == 1 && !h.near() && h.background() == 200);
}

static void button() {
  Button b;
  uint32_t t = 0;
  int press = 0, longPress = 0;
  auto run = [&](uint32_t ms, bool down) {
    for (uint32_t end = t + ms; t < end; t += 20) {
      Input in = b.step(t, down);
      press += in == Input::Press;
      longPress += in == Input::LongPress;
    }
  };
  run(200, false);
  run(300, true);
  run(200, false);
  CHECK(press == 1 && longPress == 0);
  run(2500, true);
  run(200, false);
  CHECK(press == 1 && longPress == 1);
}

static void patterns() {
  CHECK(!outputs(Mode::Ok, 500).buzzer);
  CHECK(outputs(Mode::Alarm, 100).buzzer && !outputs(Mode::Alarm, 500).buzzer);
  CHECK(outputs(Mode::PreAlarm, 50).motor && !outputs(Mode::PreAlarm, 500).motor);
}

int main() {
  timing();
  cancelAndLatch();
  mayday();
  fault();
  gestures();
  button();
  patterns();
  std::printf(failures ? "%d check(s) failed\n" : "all logic checks passed\n", failures);
  return failures ? EXIT_FAILURE : EXIT_SUCCESS;
}
