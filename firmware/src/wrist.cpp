// SAATHI wrist unit for the MYOSA motherboard.
//
// Used when the wearable is split in two. The boot unit (wearable.cpp built
// with BOOT_UNIT) carries the MPU6050 and the BMP180, works out the position
// and talks to the command station. This unit carries what the firefighter
// sees, hears and touches: the OLED, the buzzer, the LED, the proximity sensor
// and the button (a motor output is driven too, but no motor is fitted). The two are linked by ESP-NOW only.
//
// Ten times a second the boot unit sends a PodStatus packet with the position,
// the guidance and the time since the foot last moved. The man-down alarm runs
// here on that information. If the packets stop for 1.5 s the unit shows a
// fault and freezes the alarm timer: a lost link must never look like a
// motionless wearer, and never like a moving one either.
//
// A long press asks the boot unit for the way back. The request is repeated
// until the boot unit's status shows it was handled.
#include "display.h"
#include "inputs.h"
#include "mandown.h"
#include "saathi_frame.h"
#include "screens.h"
#include "sensors.h"

using namespace saathi;

static constexpr uint32_t LINK_TIMEOUT_MS = 1500;
static constexpr uint32_t MOVING_WITHIN_MS = 400; // foot counted as moving this long after motion

static Prox prox;
static Screen screen;
static ManDown manDown;
static Hover hover;
static Button button;
static uint8_t broadcast[6] = {255, 255, 255, 255, 255, 255};

// Latest status from the boot unit, written by the Wi-Fi task.
static portMUX_TYPE lock = portMUX_INITIALIZER_UNLOCKED;
static PodStatus shared;
static uint32_t sharedAt, sharedCount;
static uint8_t boot[6];
static bool paired;

// The first boot unit heard after power-up is the one this unit follows.
static void receive(const esp_now_recv_info_t *info, const uint8_t *data, int len) {
  if (len != sizeof(PodStatus))
    return;
  PodStatus s;
  memcpy(&s, data, sizeof s);
  if (s.magic != 0x5350 || s.version != 1 || s.crc != checksum(s))
    return;
  const uint32_t now = millis();
  portENTER_CRITICAL(&lock);
  if (!paired) {
    memcpy(boot, info->src_addr, 6);
    paired = true;
  }
  if (!memcmp(boot, info->src_addr, 6)) {
    shared = s;
    sharedAt = now;
    sharedCount++;
  }
  portEXIT_CRITICAL(&lock);
}

static PodStatus status;
static uint32_t statusAt, statusCount;
static bool linked, bootOk;
static const char *faultText = "waiting for boot unit";

static uint8_t proximity;
static uint32_t proxFrom; // first reading is taken this long after switching the sensor on
static uint32_t eventNumber;
static struct {
  Event packet;
  uint8_t repeats = 0;
  uint32_t at = 0;
} outbox[4];

// Pending request for the way back.
static struct {
  bool active = false;
  uint32_t number = 0, until = 0, sendAt = 0;
  uint16_t requestsBefore = 0;
} wayBack;

static void sendUsb(const char *line, size_t n) {
  if (size_t(Serial.availableForWrite()) >= n)
    Serial.write(reinterpret_cast<const uint8_t *>(line), n);
}

// ESP-NOW broadcasts are not acknowledged, so each event goes out three times.
// The station drops the repeats by event number.
static void notify(Notice notice) {
  if (notice == Notice::None)
    return;
  for (auto &slot : outbox) {
    if (slot.repeats)
      continue;
    slot.packet.code = uint8_t(notice);
    slot.packet.session = status.session;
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
  if (wayBack.active) {
    if (!linked || status.requests != wayBack.requestsBefore ||
        int32_t(ms - wayBack.until) >= 0) {
      wayBack.active = false;
    } else if (int32_t(ms - wayBack.sendAt) >= 0) {
      Command c;
      c.code = Command::BEGIN_RETURN;
      c.session = status.session;
      c.number = wayBack.number;
      c.crc = checksum(c);
      esp_now_send(broadcast, reinterpret_cast<const uint8_t *>(&c), sizeof c);
      wayBack.sendAt = ms + 100;
    }
  }
}

static const char *faultName(uint8_t code) {
  switch (code) {
  case 1:
    return "boot unit: IMU";
  case 2:
    return "boot unit: barometer";
  default:
    return "boot unit: IMU settings";
  }
}

static void draw(uint32_t ms) {
  if (!screen.present)
    return;
  static uint16_t requestsSeen = 0;
  static uint32_t refusedAt = 0;
  ScreenData data;
  data.mode = manDown.mode();
  data.faultText = faultText;
  data.stillS = manDown.stillMs(ms) / 1000;
  data.pressurePa = status.pressure;
  data.temp10 = status.temp10;
  data.sent = status.sent;
  data.txErrors = status.txErrors;
  data.hasNav = true;
  NavView &v = data.nav.view;
  v.aligned = status.flags & PodStatus::ALIGNED;
  v.gap = status.flags & PodStatus::GAP;
  v.returning = status.flags & PodStatus::RETURNING;
  v.hasRange = status.flags & PodStatus::HAS_RANGE;
  v.baroReady = status.flags & PodStatus::BARO_READY;
  v.stairsPending = status.flags & PodStatus::STAIRS_PENDING;
  v.cue = Cue(status.cue);
  v.fromStart = status.fromStartCm * 0.01f;
  v.path = status.pathCm * 0.01f;
  v.steps = status.steps;
  v.range = status.rangeCm * 0.01f;
  v.breadcrumbs = status.breadcrumbs;
  v.baroHeight = status.baroHeightCm * 0.01f;
  v.floor = status.floor;
  data.nav.arrow = status.flags & PodStatus::ARROW;
  data.nav.arrowDeg = status.arrowDdeg * 0.1f;
  data.nav.answer = ReturnAnswer(status.answer);
  if (status.requests != requestsSeen) { // a new answer to "take me back"
    requestsSeen = status.requests;
    refusedAt = data.nav.answer == ReturnAnswer::Started ? 0 : (ms | 1);
  }
  data.returnRefused = refusedAt && ms - refusedAt < 4000;
  drawScreen(screen.gfx, ms, data);
  screen.commit();
}

// Every 20 ms: glove controls, alarm logic, outputs and screen content.
static void tick(uint32_t ms) {
  static uint32_t drawn = 0;
  static Mode shown = Mode::Ok;
  static bool first = true;

  portENTER_CRITICAL(&lock);
  status = shared;
  statusAt = sharedAt;
  statusCount = sharedCount;
  portEXIT_CRITICAL(&lock);
  linked = statusCount && ms - statusAt < LINK_TIMEOUT_MS;
  bootOk = linked && !status.fault;
  if (!statusCount)
    faultText = "waiting for boot unit";
  else if (!linked)
    faultText = "no signal from boot unit";
  else if (status.fault)
    faultText = faultName(status.fault);
  const bool moving = bootOk && status.idleMs + (ms - statusAt) < MOVING_WITHIN_MS;

  Input in = button.step(ms, buttonDown());
  // The sensor returns zero until its first measurement is finished, and a
  // zero taken as the background would make an empty room look like a hand.
  if (prox.present && int32_t(ms - proxFrom) >= 0 && prox.read(proximity)) {
    const Input seen = hover.step(ms, proximity);
    // Every gesture is reported on USB, whatever the alarm state does with
    // it, so tools/gesture_test.py can count recognised and missed ones.
    if (seen == Input::Swipe || seen == Input::Hold) {
      char line[40];
      const int n = snprintf(line, sizeof line, "# SAATHI glove %s prox %u\n",
                             seen == Input::Swipe ? "swipe" : "hold", unsigned(proximity));
      sendUsb(line, n);
      notify(seen == Input::Swipe ? Notice::GloveSwipe : Notice::GloveHold);
    }
    if (in == Input::None)
      in = seen;
  }
  const Notice notice = manDown.step(ms, moving, bootOk, in);
  notify(notice);
  if (notice == Notice::Return && !wayBack.active) {
    wayBack.active = true;
    wayBack.number = esp_random() | 1u;
    wayBack.requestsBefore = status.requests;
    wayBack.sendAt = ms;
    wayBack.until = ms + 1500;
  }

  const Outputs out = outputs(manDown.mode(), ms);
  digitalWrite(PIN_BUZZER, out.buzzer);
  digitalWrite(PIN_LED, out.led);
  digitalWrite(PIN_MOTOR, out.motor);

  // The arrow has to follow the foot, so the screen is redrawn more often
  // than on the single-board wearable.
  if (first || manDown.mode() != shown || ms - drawn >= 250) {
    first = false;
    shown = manDown.mode();
    drawn = ms;
    draw(ms);
  }
}

static void report(uint32_t ms) {
  static uint32_t at = 0, counted = 0;
  if (ms - at < 1000)
    return;
  at = ms;
  char line[160];
  const int n = snprintf(line, sizeof line,
                         "# SAATHI wrist link %s %lu/s boot %s foot idle %lu ms %s still %lu s prox %u\n",
                         linked ? "ok" : statusCount ? "LOST" : "waiting",
                         (unsigned long)(statusCount - counted),
                         !linked ? "-" : status.fault ? faultName(status.fault) : "ok",
                         (unsigned long)status.idleMs, name(manDown.mode()),
                         (unsigned long)(manDown.stillMs(ms) / 1000), unsigned(proximity));
  counted = statusCount;
  sendUsb(line, min(n, int(sizeof line) - 1));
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
  if (esp_now_register_recv_cb(receive) != ESP_OK)
    haltBoard("callback");

  Wire.begin(PIN_SDA, PIN_SCL, I2C_HZ);
  Wire.setTimeOut(20);
  screen.begin();
  prox.begin();
  proxFrom = millis() + 300;
  Serial.printf("# SAATHI wrist unit, OLED %s, proximity %s\n", screen.present ? "yes" : "no",
                prox.present ? "yes" : "no");
}

void loop() {
  static uint32_t ticked = 0, retried = 0;
  const uint32_t ms = millis();
  if (ms - ticked >= 20) {
    ticked = ms;
    tick(ms);
    report(ms);
  }
  serviceOutbox(ms);
  screen.step();
  // A board that was plugged in late, or lost power for a moment.
  if ((!screen.present || !prox.present) && ms - retried >= 2000) {
    retried = ms;
    if (!screen.present)
      screen.begin();
    if (!prox.present) {
      prox.begin();
      proxFrom = ms + 300;
    }
  }
}
