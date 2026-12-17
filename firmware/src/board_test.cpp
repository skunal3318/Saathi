// Board test for the MYOSA Mini kit. Exercises everything SAATHI depends on
// and reports once a second on the serial port (115200) and on the OLED:
//
//   IMU        sample rate, mean |a|, largest gyro rate
//   barometer  pressure and temperature
//   proximity  raw reading and background; a swipe beeps once, a 3 s hold
//              beeps twice (these are the wearable's gestures)
//   button     BOOT button: short press beeps, 2 s press pulses the motor pin
//   LED        blinks with every report
//
// Missing boards are reported and the rest keep running.
#include "display.h"
#include "inputs.h"
#include "sensors.h"

using namespace saathi;

static Imu imu;
static Baro baro;
static Prox prox;
static Screen screen;
static Hover hover;
static Button button;
static bool haveImu, haveBaro;
static const char *lastInput = "-";

static void beep(int times, int ms = 60) {
  for (int i = 0; i < times; i++) {
    digitalWrite(PIN_BUZZER, HIGH);
    delay(ms);
    digitalWrite(PIN_BUZZER, LOW);
    delay(ms);
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_LED, OUTPUT);
  pinMode(PIN_BUZZER, OUTPUT);
  pinMode(PIN_MOTOR, OUTPUT);
  pinMode(PIN_BUTTON, INPUT_PULLUP);
  pinMode(PIN_GLOVE_BUTTON, INPUT_PULLUP);
  Wire.begin(PIN_SDA, PIN_SCL, I2C_HZ);
  Wire.setTimeOut(20);
  delay(300);

  haveImu = imu.find() && imu.configure();
  haveBaro = baro.begin();
  prox.begin();
  screen.begin();
  Serial.println("\nSAATHI board test");
  if (haveImu)
    Serial.printf("IMU        ok at 0x%02X, id 0x%02X\n", imu.address, imu.id);
  else
    Serial.println("IMU        MISSING");
  Serial.printf("Barometer  %s\n", haveBaro ? "ok" : "MISSING");
  if (prox.present)
    Serial.printf("Proximity  ok, id 0x%02X\n", prox.id);
  else
    Serial.println("Proximity  MISSING");
  Serial.printf("OLED       %s\n", screen.present ? "ok" : "MISSING");
  beep(1, 100);
}

void loop() {
  static uint32_t report = 0, inputs = 0, samples = 0, firstSample = 0, lastSample = 0;
  static float sumA = 0, maxGyro = 0;
  static uint8_t proximity = 0;

  if (haveImu) {
    bool ready = false;
    int16_t a[3], g[3];
    if (imu.dataReady(ready) && ready && imu.read(a, g)) {
      lastSample = micros();
      if (!samples++)
        firstSample = lastSample;
      sumA += sqrtf(float(a[0]) * a[0] + float(a[1]) * a[1] + float(a[2]) * a[2]) *
              (9.80665f / 2048);
      float rate = sqrtf(float(g[0]) * g[0] + float(g[1]) * g[1] + float(g[2]) * g[2]) / 16.4f;
      if (rate > maxGyro)
        maxGyro = rate;
    }
  }

  uint32_t now = millis();
  if (now - inputs >= 20) {
    inputs = now;
    Input gesture = Input::None;
    if (prox.present && prox.read(proximity))
      gesture = hover.step(now, proximity);
    Input press = button.step(now, buttonDown());
    if (gesture == Input::Swipe) {
      lastInput = "swipe";
      beep(1);
    } else if (gesture == Input::Hold) {
      lastInput = "hold";
      beep(2);
    } else if (press == Input::Press) {
      lastInput = "press";
      beep(1);
    } else if (press == Input::LongPress) {
      lastInput = "long press";
      digitalWrite(PIN_MOTOR, HIGH);
      delay(300);
      digitalWrite(PIN_MOTOR, LOW);
    }
  }

  if (now - report >= 1000) {
    report = now;
    digitalWrite(PIN_LED, !digitalRead(PIN_LED));
    int pa = 0, t10 = 0;
    bool baroOk = haveBaro && baro.measure(pa, t10);
    float hz = samples > 1 ? (samples - 1) * 1e6f / (lastSample - firstSample) : 0;
    float meanA = samples ? sumA / samples : 0;
    Serial.printf("IMU %.1f Hz |a| %.2f m/s2 gyro max %.1f dps | ", hz, meanA, maxGyro);
    if (baroOk)
      Serial.printf("BMP %d Pa %.1f C | ", pa, t10 * 0.1);
    else
      Serial.print("BMP -- | ");
    Serial.printf("prox %u (background %d) %s | last input: %s\n", unsigned(proximity),
                  hover.background(), hover.near() ? "NEAR" : "far", lastInput);

    if (screen.present) {
      auto &d = screen.gfx;
      d.clearDisplay();
      d.setTextSize(1);
      d.setCursor(0, 0);
      d.println("SAATHI board test");
      d.printf("IMU %5.1f Hz %s\n", hz, haveImu ? "" : "MISSING");
      d.printf("|a| %5.2f  w %5.1f\n", meanA, maxGyro);
      if (baroOk)
        d.printf("P %d Pa  %.1f C\n", pa, t10 * 0.1);
      else
        d.println("BMP missing");
      if (prox.present)
        d.printf("prox %3u  bg %3d %s\n", unsigned(proximity), hover.background(),
                 hover.near() ? "NEAR" : "");
      else
        d.println("prox missing");
      d.printf("input: %s\n", lastInput);
      screen.flush();
    }
    samples = 0;
    sumA = maxGyro = 0;
  }
}
