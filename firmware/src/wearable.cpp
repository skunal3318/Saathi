// SAATHI wearable firmware: the boot unit (environment boot) and the
// single-board bench build on the MYOSA motherboard.
//
// Reads the MPU6050 at 200 Hz and the BMP180 at 10 Hz and sends both to the
// command station, ten IMU samples per packet, over ESP-NOW and over USB.
// The man-down alarm runs here on the wearable: the OLED shows its state, the
// proximity sensor and the BOOT button are the glove controls, and the buzzer
// and LED are the outputs (GPIO26 is also driven for a vibration motor, which
// is not fitted). Every alarm action is also sent to
// the command station as an Event packet.
//
// The wearable also works out its own position. The navigation filter runs on
// the second processor core (onboard_nav.h) and the OLED shows the distance
// from the entrance, the floor and, on the way back, an arrow to the next
// breadcrumb. A long press of the button starts the return. Build with
// -D ONBOARD_NAV=0 (environment wearable_stream) to leave this out.
//
// Built with -D BOOT_UNIT=1 (environment boot) the same firmware runs on a
// plain ESP32 in the boot pod with only the MPU6050 and BMP180 boards. It
// keeps the sampling, the navigation and the packets to the command station,
// and leaves the display, the glove controls and the alarm to the wrist unit
// (wrist.cpp), which it keeps informed with a PodStatus packet ten times a
// second.
//
// The IMU and BMP180 must be present. The OLED and the proximity sensor are
// detected at start-up and the firmware runs without them, so the same build
// works on a bare ESP32 with breakout modules.
//
// One loop owns the I2C bus. After each IMU sample there are about 3 ms of
// free bus time, and exactly one other transaction is placed there: a
// barometer step, a proximity read, or 16 bytes of the display.
#include "display.h"
#include "inputs.h"
#include "mandown.h"
#include "saathi_frame.h"
#include "screens.h"
#include "sensors.h"

#ifndef ONBOARD_NAV
#define ONBOARD_NAV 1
#endif
#if ONBOARD_NAV
#include "onboard_nav.h"
#endif

#ifndef BOOT_UNIT
#define BOOT_UNIT 0
#endif
#if BOOT_UNIT && !ONBOARD_NAV
#error "The boot unit needs the on-board navigation"
#endif

using namespace saathi;

static Imu imu;
static Baro baro;
static Prox prox;
static Screen screen;
static ManDown manDown;
static Hover hover;
static Button button;

static Frame frame;
static uint8_t broadcast[6] = {255, 255, 255, 255, 255, 255};
static bool sensorsOk = false;
static const char *faultText = "starting";

// Sampling state
static uint32_t pollAt, prevSample, maxGap, sampleSeq, reportAt;
static int used, imuCount, baroCount;
static uint32_t imuSkips, baroSkips; // readings lost to a failed bus transaction
static int baroFailures;             // barometer cycles failed in a row
static int baroStage, pressurePa, temp10;
static uint32_t baroCycle, baroReady;
static float accelMean = 2048;
static bool movedSinceTick;
static bool baroFresh; // a barometer reading the navigation has not seen yet

// Inputs and events
static uint8_t proximity;
static Input gesture = Input::None;
static uint32_t eventNumber;
static struct {
  Event packet;
  uint8_t repeats = 0;
  uint32_t at = 0;
} outbox[4];

static void sendUsb(const char *line, size_t n) {
  // Never wait for the serial port; a full buffer just drops the line.
  if (size_t(Serial.availableForWrite()) >= n)
    Serial.write(reinterpret_cast<const uint8_t *>(line), n);
}

static void transmit() {
  frame.crc = checksum(frame);
  if (esp_now_send(broadcast, reinterpret_cast<const uint8_t *>(&frame), sizeof frame) != ESP_OK)
    ++frame.txErrors;
  char line[2 * sizeof(Frame) + 2];
  sendUsb(line, hexLine('@', frame, line));
  ++frame.number;
}

// ESP-NOW broadcasts are not acknowledged, so each event goes out three times.
// The station drops the repeats by event number.
[[maybe_unused]] static void notify(Notice notice) {
  if (notice == Notice::None)
    return;
  for (auto &slot : outbox) {
    if (slot.repeats)
      continue;
    slot.packet.code = uint8_t(notice);
    slot.packet.session = frame.session;
    slot.packet.number = ++eventNumber;
    slot.packet.us = micros();
    slot.packet.crc = checksum(slot.packet);
    slot.repeats = 3;
    slot.at = millis();
    char line[2 * sizeof(Event) + 2];
    sendUsb(line, hexLine('!', slot.packet, line));
    return;
  }
}

static void serviceOutbox(uint32_t ms) {
  for (auto &slot : outbox) {
    if (slot.repeats && int32_t(ms - slot.at) >= 0) {
      esp_now_send(broadcast, reinterpret_cast<const uint8_t *>(&slot.packet), sizeof(Event));
      slot.repeats--;
      slot.at = ms + 40;
    }
  }
}

#if ONBOARD_NAV
// Position and guidance for the command station, twice a second.
static void sendNavReport(const onboard::Snapshot &nav) {
  static uint32_t number = 0;
  const NavView &v = nav.view;
  NavReport r;
  r.flags = (v.aligned ? NavReport::ALIGNED : 0) | (v.returning ? NavReport::RETURNING : 0) |
            (v.gap ? NavReport::GAP : 0) | (v.hasAngle ? NavReport::HAS_ANGLE : 0) |
            (ACCEL_CALIBRATED ? NavReport::CALIBRATED : 0) |
            (v.baroReady ? NavReport::BARO_READY : 0);
  r.session = frame.session;
  r.number = number++;
  r.us = micros();
  r.xCm = lroundf(v.x * 100);
  r.yCm = lroundf(v.y * 100);
  r.pathCm = lroundf(v.path * 100);
  r.heightCm = constrain(lroundf(v.height * 100), -32000L, 32000L);
  r.floor = constrain(v.floor, -120, 120);
  r.cue = uint8_t(v.cue);
  r.steps = v.steps;
  r.angleDdeg = v.hasAngle ? lroundf(v.angle * 10) : 0;
  r.rangeCm = v.hasRange ? min(lroundf(v.range * 100), 65535L) : 0;
  r.breadcrumbs = v.breadcrumbs;
  r.filterUs = min(nav.meanUs, uint32_t(65535));
  r.dropped = min(nav.dropped, uint32_t(65535));
  r.crc = checksum(r);
  esp_now_send(broadcast, reinterpret_cast<const uint8_t *>(&r), sizeof r);
  char line[2 * sizeof(NavReport) + 2];
  sendUsb(line, hexLine('$', r, line));
}

#endif

static void fail(const char *why, uint8_t code) {
  sensorsOk = false;
  faultText = why;
  frame.fault = code;
  Serial.printf("# SAATHI fault %u: %s\n", unsigned(code), why);
}

static bool startSensors() {
  if (!imu.find())
    return fail("IMU not found", 1), false;
  if (!baro.begin())
    return fail("BMP180 not found", 2), false;
  if (!imu.configure() || !imu.configIntact())
    return fail("IMU configuration", 3), false;
  frame = Frame();
  frame.session = esp_random() | 1u;
  used = imuCount = baroCount = baroStage = baroFailures = 0;
  sampleSeq = maxGap = 0;
  baroFresh = false;
  pollAt = prevSample = baroCycle = reportAt = micros();
  sensorsOk = true;
  Serial.printf("# SAATHI ready, IMU 0x%02X id 0x%02X, OLED %s, proximity %s\n", imu.address,
                imu.id, screen.present ? "yes" : "no", prox.present ? "yes" : "no");
  return true;
}

[[maybe_unused]] static void draw(uint32_t ms) {
  if (!screen.present)
    return;
  ScreenData data;
  data.mode = manDown.mode();
  data.faultText = faultText;
  data.stillS = manDown.stillMs(ms) / 1000;
  data.pressurePa = pressurePa;
  data.temp10 = temp10;
  data.sent = frame.number;
  data.txErrors = frame.txErrors;
#if ONBOARD_NAV
  static uint32_t requestsSeen = 0, refusedAt = 0;
  data.hasNav = true;
  data.nav = onboard::snapshot();
  if (data.nav.requests != requestsSeen) { // a new answer to "take me back"
    requestsSeen = data.nav.requests;
    refusedAt = data.nav.answer == ReturnAnswer::Started ? 0 : (ms | 1);
  }
  data.returnRefused = refusedAt && ms - refusedAt < 4000;
#endif
  drawScreen(screen.gfx, ms, data);
  screen.commit();
}

#if BOOT_UNIT
// Requests from the wrist unit. Runs in the Wi-Fi task: note the request and
// leave the rest to the loop.
static volatile bool returnWanted;

static void receive(const esp_now_recv_info_t *, const uint8_t *data, int len) {
  static uint32_t handled = 0;
  if (len != sizeof(Command))
    return;
  Command c;
  memcpy(&c, data, sizeof c);
  if (c.magic != 0x4353 || c.version != 1 || c.crc != checksum(c) ||
      c.session != frame.session || c.number == handled)
    return;
  handled = c.number;
  if (c.code == Command::BEGIN_RETURN)
    returnWanted = true;
}

// What the wrist unit needs for its screen and its man-down timer.
static void sendStatus(uint32_t idleMs) {
  static uint32_t number = 0;
  const onboard::Snapshot nav = onboard::snapshot();
  const NavView &v = nav.view;
  PodStatus s;
  s.fault = frame.fault;
  s.session = frame.session;
  s.number = number++;
  s.idleMs = idleMs;
  s.flags = (v.aligned ? PodStatus::ALIGNED : 0) | (v.gap ? PodStatus::GAP : 0) |
            (v.returning ? PodStatus::RETURNING : 0) | (v.hasRange ? PodStatus::HAS_RANGE : 0) |
            (v.baroReady ? PodStatus::BARO_READY : 0) |
            (v.stairsPending ? PodStatus::STAIRS_PENDING : 0) |
            (nav.arrow ? PodStatus::ARROW : 0);
  s.cue = uint8_t(v.cue);
  s.answer = uint8_t(nav.answer);
  s.requests = uint16_t(nav.requests);
  s.arrowDdeg = lroundf(nav.arrowDeg * 10);
  s.fromStartCm = lroundf(v.fromStart * 100);
  s.pathCm = lroundf(v.path * 100);
  s.steps = v.steps;
  s.rangeCm = v.hasRange ? min(lroundf(v.range * 100), 65535L) : 0;
  s.breadcrumbs = v.breadcrumbs;
  s.baroHeightCm = constrain(lroundf(v.baroHeight * 100), -32000L, 32000L);
  s.temp10 = temp10;
  s.pressure = pressurePa;
  s.sent = frame.number;
  s.txErrors = frame.txErrors;
  s.floor = constrain(v.floor, -120, 120);
  s.crc = checksum(s);
  esp_now_send(broadcast, reinterpret_cast<const uint8_t *>(&s), sizeof s);
}

// Every 20 ms. The alarm, the controls and the display are on the wrist unit;
// this side reports how long the foot has been still and passes on requests.
static void tick(uint32_t ms) {
  static uint32_t lastMotion = 0, statusAt = 0, reported = 0;
  if (movedSinceTick || !sensorsOk)
    lastMotion = ms;
  movedSinceTick = false;
  if (returnWanted) {
    returnWanted = false;
    onboard::requestReturn(micros());
  }
  if (ms - statusAt >= 100) {
    statusAt = ms;
    sendStatus(ms - lastMotion);
  }
  if (sensorsOk && ms - reported >= 500) {
    reported = ms;
    sendNavReport(onboard::snapshot());
  }
  digitalWrite(PIN_LED, sensorsOk ? ms % 2000 < 40 : ms % 400 < 200);
}
#else
// Alarm logic, outputs and screen content. Runs every 20 ms and never touches
// the I2C bus.
static void tick(uint32_t ms) {
  static uint32_t drawn = 0;
  static Mode shown = Mode::Fault;
  Input in = button.step(ms, buttonDown());
  if (in == Input::None)
    in = gesture;
  gesture = Input::None;
  const Notice notice = manDown.step(ms, movedSinceTick, sensorsOk, in);
  notify(notice);
  movedSinceTick = false;
#if ONBOARD_NAV
  static uint32_t reported = 0;
  if (notice == Notice::Return)
    onboard::requestReturn(micros());
  if (sensorsOk && ms - reported >= 500) {
    reported = ms;
    sendNavReport(onboard::snapshot());
  }
#endif

  const Outputs out = outputs(manDown.mode(), ms);
  digitalWrite(PIN_BUZZER, out.buzzer);
  digitalWrite(PIN_LED, out.led);
  digitalWrite(PIN_MOTOR, out.motor);

  if (manDown.mode() != shown || ms - drawn >= 500) {
    shown = manDown.mode();
    drawn = ms;
    draw(ms);
  }
}
#endif

// A barometer step that fails gives up that reading; the next cycle starts
// 100 ms later. Five lost in a row is a fault.
static void baroFailed(const char *why) {
  baroStage = 0;
  baroSkips++;
  if (++baroFailures >= 5)
    fail(why, 2);
}

// One short bus transaction in the gap after an IMU sample.
static void useSpareBusTime(uint32_t now) {
  static uint32_t proxAt = 0;
  if (!baroStage && int32_t(now - baroCycle) >= 0) {
    baroCycle = now + 100000;
    if (!baro.startTemperature())
      return baroFailed("BMP180 command");
    baroReady = micros() + 6000;
    baroStage = 1;
    return;
  }
  if (baroStage && int32_t(now - baroReady) >= 0) {
    bool busy;
    if (!baro.converting(busy) || busy)
      return baroFailed("BMP180 busy");
    if (baroStage == 1) {
      if (!baro.readTemperature() || !baro.startPressure())
        return baroFailed("BMP180 temperature");
      baroReady = micros() + 27000;
      baroStage = 2;
    } else {
      if (!baro.readPressure(pressurePa, temp10))
        return baroFailed("BMP180 pressure");
      baroStage = 0;
      baroFailures = 0;
      baroCount++;
      frame.pressure = pressurePa;
      frame.temp10 = temp10;
      frame.baroUs = micros();
      ++frame.baroCount;
      baroFresh = true;
    }
    return;
  }
  const uint32_t ms = millis();
  if (prox.present && ms - proxAt >= 20) {
    proxAt = ms;
    if (prox.read(proximity)) {
      Input seen = hover.step(ms, proximity);
      if (seen != Input::None)
        gesture = seen;
    }
    return;
  }
  screen.step();
}

static void sample(uint32_t now) {
  // A read that fails once is skipped, not treated as a fault: on the boot
  // the wires move with every step and a contact can open for a moment. The
  // navigation accepts gaps up to 100 ms; if the IMU stays silent that long
  // the loop reports "IMU stalled" and the sensors are started again.
  Sample &s = frame.samples[used];
  if (!imu.read(s.a, s.g) || !(s.a[0] | s.a[1] | s.a[2] | s.g[0] | s.g[1] | s.g[2])) {
    imuSkips++;
    return;
  }
  s.us = now;
  if (!used)
    frame.first = sampleSeq;
  ++sampleSeq;
  if (++used == 10) {
    transmit();
    used = 0;
  }
  if (now - prevSample > maxGap)
    maxGap = now - prevSample;
  prevSample = now;
  imuCount++;
#if ONBOARD_NAV
  if (baroFresh) {
    const BaroReading reading{frame.baroUs, pressurePa};
    onboard::push(s, &reading);
    baroFresh = false;
  } else {
    onboard::push(s, nullptr);
  }
#endif

  // Motion for the man-down timer: more than 15 deg/s of rotation, or the
  // acceleration magnitude leaving its recent average by more than 0.06 g.
  const float rate2 = float(s.g[0]) * s.g[0] + float(s.g[1]) * s.g[1] + float(s.g[2]) * s.g[2];
  const float accel = sqrtf(float(s.a[0]) * s.a[0] + float(s.a[1]) * s.a[1] + float(s.a[2]) * s.a[2]);
  if (rate2 > 246.0f * 246.0f || fabsf(accel - accelMean) > 123.0f)
    movedSinceTick = true;
  accelMean += 0.01f * (accel - accelMean);
}

static void report(uint32_t now) {
  if (now - reportAt < 1000000)
    return;
  const float seconds = (now - reportAt) * 1e-6f;
  reportAt = now;
  // Asked twice, so that one failed transaction is not taken for a chip that
  // lost its settings.
  if (!imu.configIntact() && !imu.configIntact())
    return fail("IMU settings lost", 3);
  if ((!baro.identify() && !baro.identify()) || !baroCount)
    return fail("BMP180 stopped", 2);
  char line[200];
  int n = snprintf(line, sizeof line,
                   "# SAATHI imu %.1f Hz bmp %.1f Hz gap %.1f ms %d Pa %.1f C tx-err %u skipped %lu+%lu %s still %lu s prox %u\n",
                   imuCount / seconds, baroCount / seconds, maxGap * 0.001f, pressurePa,
                   temp10 * 0.1f, unsigned(frame.txErrors), (unsigned long)imuSkips,
                   (unsigned long)baroSkips, name(manDown.mode()),
                   (unsigned long)(manDown.stillMs(millis()) / 1000), unsigned(proximity));
  sendUsb(line, min(n, int(sizeof line) - 1));
#if ONBOARD_NAV
  const onboard::Snapshot nav = onboard::snapshot();
  n = snprintf(line, sizeof line,
               "# SAATHI nav %s x %.2f y %.2f m path %.1f m steps %lu floor %+ld baro %s %+.2f m "
               "%s filter %lu us worst %lu dropped %lu\n",
               !nav.view.aligned ? "aligning" : nav.view.gap ? "gap" : "ok", nav.view.x, nav.view.y,
               nav.view.path, (unsigned long)nav.view.steps, long(nav.view.floor),
               nav.view.baroReady ? "ready" : "settling", nav.view.baroHeight,
               cueName(nav.view.cue), (unsigned long)nav.meanUs, (unsigned long)nav.worstUs,
               (unsigned long)nav.dropped);
  sendUsb(line, min(n, int(sizeof line) - 1));
#endif
  imuCount = baroCount = 0;
  maxGap = 0;
}

// Sensors missing or failed: say so, keep the alarm timer frozen, and try to
// bring them back once a second.
static void recover(uint32_t ms) {
  static uint32_t tried = 0, sent = 0;
  if (ms - sent >= 500) {
    sent = ms;
    transmit(); // fault frames tell the station why the data stopped
  }
  screen.step();
  if (ms - tried >= 1000) {
    tried = ms;
    Wire.end();
    Wire.begin(PIN_SDA, PIN_SCL, I2C_HZ);
    Wire.setTimeOut(20);
#ifdef IMU_SDA
    Wire1.end();
    Wire1.begin(IMU_SDA, IMU_SCL, 100000);
    Wire1.setTimeOut(20);
#endif
    // A pulled cable may have cut power to these boards as well.
    screen.begin();
    prox.begin();
    startSensors();
  }
}

void setup() {
  pinMode(PIN_LED, OUTPUT);
  pinMode(PIN_BUZZER, OUTPUT);
  pinMode(PIN_MOTOR, OUTPUT);
  pinMode(PIN_BUTTON, INPUT_PULLUP);
  pinMode(PIN_GLOVE_BUTTON, INPUT_PULLUP);
  Serial.setTxBufferSize(4096);
  Serial.begin(460800);
  delay(300);

  radio();
  esp_now_peer_info_t peer = {};
  memcpy(peer.peer_addr, broadcast, 6);
  peer.channel = RADIO_CHANNEL;
  peer.ifidx = WIFI_IF_STA;
  if (esp_now_add_peer(&peer) != ESP_OK)
    haltBoard("peer");
#if BOOT_UNIT
  if (esp_now_register_recv_cb(receive) != ESP_OK)
    haltBoard("callback");
#endif

  Wire.begin(PIN_SDA, PIN_SCL, I2C_HZ);
  Wire.setTimeOut(20);
#ifdef IMU_SDA
  Wire1.begin(IMU_SDA, IMU_SCL, 100000);
  Wire1.setTimeOut(20);
  imu.wire = &Wire1;
#endif
  if (screen.begin()) {
    screen.gfx.setTextSize(2);
    screen.gfx.setCursor(0, 0);
    screen.gfx.print("SAATHI");
    screen.gfx.setTextSize(1);
    screen.gfx.setCursor(0, 28);
    screen.gfx.print("starting sensors");
    screen.flush();
  }
  prox.begin();
#if ONBOARD_NAV
  if (!onboard::begin())
    haltBoard("navigation task");
#endif
  frame.session = esp_random() | 1u;
  startSensors();
}

void loop() {
  static uint32_t ticked = 0;
  const uint32_t ms = millis();
  if (ms - ticked >= 20) {
    ticked = ms;
    tick(ms);
  }
  serviceOutbox(ms);
  if (!sensorsOk)
    return recover(ms);

  const uint32_t now = micros();
  // One read every 5 ms by our own clock, and nothing else sent to the IMU in
  // between: asking it whether a sample is ready disturbs its gyro.
  if (int32_t(now - pollAt) >= 0) {
    pollAt += 5000;
    if (int32_t(now - pollAt) >= 0)
      pollAt = now + 5000; // fell behind (radio, display); start a fresh schedule
    sample(now);
    if (sensorsOk)
      useSpareBusTime(micros());
  }
  if (sensorsOk && micros() - prevSample > 100000)
    return fail("IMU stalled", 1);
  if (sensorsOk)
    report(now);
}
