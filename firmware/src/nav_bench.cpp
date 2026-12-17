// Timing of the navigation filter on the ESP32.
//
// Feeds the filter a synthetic 200 Hz signal (a still period for alignment,
// then one-second strides with a rest between them) and prints how long one
// update takes. The filter has 5000 us per sample to spend; this shows how
// much of that it uses on the real processor. No sensors are needed.
#include <Arduino.h>
#include <saathi_nav.h>

static SaathiNav nav;

static void synthetic(uint32_t n, nav_t f[3], nav_t w[3]) {
  const float t = n * 0.005f;
  f[0] = f[1] = 0;
  f[2] = 9.80665f;
  w[0] = w[1] = w[2] = 0;
  if (t < 4.0f)
    return; // still, for alignment
  const float phase = fmodf(t, 1.0f);
  if (phase < 0.6f) { // swing: forward push then braking, with some pitch rate
    const float s = sinf(phase / 0.6f * 2 * 3.14159265f);
    f[0] = 6.0f * s;
    f[2] += 3.0f * fabsf(s);
    w[1] = 2.0f * s;
  }
}

void setup() {
  Serial.begin(115200);
  delay(500);
  Serial.println("\nSAATHI navigation filter timing (single precision)");
}

void loop() {
  static uint32_t n = 0;
  uint32_t total = 0, worst = 0, stance = 0;
  for (int i = 0; i < 2000; i++, n++) {
    nav_t f[3], w[3];
    synthetic(n, f, w);
    const uint32_t start = micros();
    nav.update(n * 0.005, f, w);
    const uint32_t took = micros() - start;
    total += took;
    if (took > worst)
      worst = took;
    stance += nav.status().in_stance;
  }
  const NavStatus &s = nav.status();
  Serial.printf("update: mean %.1f us, worst %lu us (budget 5000 us) | %lu%% in stance | "
                "steps %lu, distance %.1f m\n",
                total / 2000.0f, (unsigned long)worst, (unsigned long)(stance / 20),
                (unsigned long)s.steps, double(s.distance));
  delay(200);
}
