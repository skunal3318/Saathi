// Gyro noise check for the MYOSA Mini kit.
//
// With the boards lying still the gyro should read close to zero. This test
// measures how much it scatters for different ways of using the I2C bus. It
// was written when the kit's MPU6050 board turned out to be far noisier than
// expected, and showed that every transaction with the chip disturbs its gyro:
//
//   A  asking the chip for new data over and over (how the firmware first did it)
//   B  one read every 5 ms and nothing else on the bus, at 100 kHz
//   C  the same at 400 kHz, so each read is four times shorter
//   D  the same at 800 kHz
//   E  asking over and over at 400 kHz
//   F  one read every 5 ms at 400 kHz, with constant traffic to the barometer
//      in between (does traffic meant for other boards disturb the gyro?)
//
// The result of phase C is also shown on the OLED, so the test can be repeated on a power bank with
// no laptop connected. Serial monitor at 115200.
#include "display.h"
#include "sensors.h"

static Imu imu;
static Prox prox;
static Screen screen;

static const int N = 400; // two seconds
static int16_t gyro[N][3], accel[N][3];

static double lastNoise[3];

// Ways of using the bus while measuring.
enum Mode { POLL, TIMED, TIMED_WITH_TRAFFIC };

static void measure(const char *name, Mode mode, uint32_t hz, double perDps = 16.4) {
  Wire.setClock(hz);
  delay(300); // let the filters settle after switching things
  int n = 0, failed = 0;
  const uint32_t start = millis();
  uint32_t due = micros();
  while (n < N && millis() - start < 4000) {
    if (mode == POLL) {
      bool ready = false;
      if (imu.dataReady(ready) && ready && imu.read(accel[n], gyro[n]))
        n++;
      continue;
    }
    if (int32_t(micros() - due) < 0) {
      if (mode == TIMED_WITH_TRAFFIC) {
        uint8_t id;
        bus::read(Wire, 0x77, 0xd0, &id, 1);
      }
      continue;
    }
    due += 5000;
    if (imu.read(accel[n], gyro[n]))
      n++;
    else
      failed++;
  }
  if (failed)
    Serial.printf("  (%d reads failed at %lu Hz)\n", failed, (unsigned long)hz);
  double mean[3] = {0, 0, 0}, rms[3] = {0, 0, 0};
  int worst = 0, big = 0;
  for (int i = 0; i < n; i++)
    for (int j = 0; j < 3; j++)
      mean[j] += gyro[i][j] / double(n);
  for (int i = 0; i < n; i++) {
    bool spike = false;
    for (int j = 0; j < 3; j++) {
      const double d = gyro[i][j] - mean[j];
      rms[j] += d * d / n;
      if (abs(gyro[i][j]) > worst)
        worst = abs(gyro[i][j]);
      spike |= fabs(d) > 5 * perDps;
    }
    big += spike;
  }
  Serial.printf("%-34s %3d samples | offset %+6.2f %+6.2f %+6.2f dps | noise %5.2f %5.2f %5.2f dps | "
                "largest %5.1f dps | over 5 dps: %d\n",
                name, n, mean[0] / perDps, mean[1] / perDps, mean[2] / perDps, sqrt(rms[0]) / perDps,
                sqrt(rms[1]) / perDps, sqrt(rms[2]) / perDps, worst / perDps, big);
  for (int j = 0; j < 3; j++)
    lastNoise[j] = sqrt(rms[j]) / perDps;
}

void setup() {
  Serial.begin(115200);
  delay(500);
  Wire.begin(PIN_SDA, PIN_SCL, I2C_HZ);
  Wire.setTimeOut(20);
  Serial.println("\nSAATHI gyro noise check. Keep every board flat and still.");
  if (!imu.find() || !imu.configure()) {
    Serial.println("IMU not found");
    for (;;)
      delay(1000);
  }
  uint8_t c[5] = {0}, power = 0;
  bus::read(Wire, imu.address, 0x19, c, 5);
  bus::read(Wire, imu.address, 0x6b, &power, 1);
  Serial.printf("IMU 0x%02X id 0x%02X, settings %02X %02X %02X %02X %02X, power %02X\n", imu.address,
                imu.id, c[0], c[1], c[2], c[3], c[4], power);
  prox.begin();
  if (screen.begin()) {
    screen.gfx.setCursor(0, 0);
    screen.gfx.print("gyro noise check");
    screen.flush();
  }
  Serial.printf("proximity %s, OLED %s\n", prox.present ? "yes" : "no", screen.present ? "yes" : "no");
}

void loop() {
  static int round = 0;
  Serial.printf("\nround %d\n", ++round);
  measure("A asking repeatedly, 100 kHz", POLL, 100000);
  measure("B one read per sample, 100 kHz", TIMED, 100000);
  measure("C one read per sample, 400 kHz", TIMED, 400000);
  const double shown[3] = {lastNoise[0], lastNoise[1], lastNoise[2]};
  measure("D one read per sample, 800 kHz", TIMED, 800000);
  measure("E asking repeatedly, 400 kHz", POLL, 400000);
  measure("F C plus barometer traffic", TIMED_WITH_TRAFFIC, 400000);
  Wire.setClock(100000);
  if (screen.present) {
    auto &d = screen.gfx;
    d.clearDisplay();
    d.setTextSize(1);
    d.setCursor(0, 0);
    d.printf("gyro noise, round %d\n\n", round);
    d.setTextSize(2);
    d.printf("%.1f %.1f\n%.1f dps", shown[0], shown[1], shown[2]);
    screen.flush();
  }
}
