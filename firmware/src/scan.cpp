// I2C scan for the MYOSA Mini kit. First thing to flash when the boards are
// connected: lists every device on the bus and checks the identity register of
// the ones SAATHI uses.
//
// Expected with all four boards on the JST chain:
//   0x39 APDS9960   0x3C SSD1306   0x69 MPU6050   0x77 BMP180
#include "pins.h"
#include "sensors.h"

struct Known {
  uint8_t address;
  const char *name;
  int idRegister; // -1 if the chip has no identity register we can read
};

static const Known KNOWN[] = {
    {0x39, "APDS9960 gesture / proximity", 0x92},
    {0x3c, "SSD1306 OLED", -1},
    {0x3d, "SSD1306 OLED (alternate address)", -1},
    {0x68, "MPU6050 (AD0 low, breakout module)", 0x75},
    {0x69, "MPU6050 (AD0 high, MYOSA board)", 0x75},
    {0x77, "BMP180 barometer", 0xd0},
};

static const char *verdict(const Known &k, uint8_t id) {
  if (k.idRegister < 0)
    return "";
  bool ok = false;
  if (k.idRegister == 0x92)
    ok = id == 0xab || id == 0x9c || id == 0xa8 || id == 0x9e;
  else if (k.idRegister == 0x75)
    ok = id == 0x68 || id == 0x70;
  else
    ok = id == 0x55;
  return ok ? "ok" : "UNEXPECTED ID";
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_LED, OUTPUT);
  Wire.begin(PIN_SDA, PIN_SCL, I2C_HZ);
  Wire.setTimeOut(20);
}

void loop() {
  digitalWrite(PIN_LED, HIGH);
  Serial.printf("\nI2C scan, SDA %d, SCL %d, %d Hz\n", PIN_SDA, PIN_SCL, I2C_HZ);
  int found = 0;
  bool have[4] = {};
  for (uint8_t address = 0x08; address < 0x78; address++) {
    if (!bus::present(Wire, address))
      continue;
    found++;
    const Known *match = nullptr;
    for (const Known &k : KNOWN)
      if (k.address == address)
        match = &k;
    if (!match) {
      Serial.printf("  0x%02X  not a SAATHI device\n", address);
      continue;
    }
    if (match->idRegister >= 0) {
      uint8_t id = 0;
      bool readable = bus::read(Wire, address, uint8_t(match->idRegister), &id, 1);
      Serial.printf("  0x%02X  %-36s id 0x%02X %s\n", address, match->name, id,
                    readable ? verdict(*match, id) : "ID NOT READABLE");
    } else {
      Serial.printf("  0x%02X  %s\n", address, match->name);
    }
    have[0] |= address == 0x39;
    have[1] |= address == 0x3c || address == 0x3d;
    have[2] |= address == 0x68 || address == 0x69;
    have[3] |= address == 0x77;
  }
  Serial.printf("%d device(s). Gesture %s, OLED %s, IMU %s, barometer %s\n", found,
                have[0] ? "yes" : "MISSING", have[1] ? "yes" : "MISSING",
                have[2] ? "yes" : "MISSING", have[3] ? "yes" : "MISSING");
  if (!found)
    Serial.println("Nothing answered. Check the JST cable and that the 3.3 V LED is on.");
  digitalWrite(PIN_LED, LOW);
  delay(2000);
}
