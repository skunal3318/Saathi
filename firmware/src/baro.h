#pragma once
#include <stdint.h>
// Bosch BMP180 integer compensation. Input coefficients in EEPROM order.
inline bool compensate(const int32_t *c, int32_t ut, int32_t up, int oss,
                       int &t10, int &pa) {
  using I = int64_t;
  I x = ((I(ut) - c[5]) * c[4]) >> 15;
  if (x + c[10] == 0)
    return false;
  I b5 = x + I(c[9]) * 2048 / (x + c[10]);
  if (b5 < -6500 || b5 > 13800)
    return false;
  t10 = (b5 + 8) >> 4;
  I b6 = b5 - 4000, q = (b6 * b6) >> 12;
  I b3 =
      ((4 * I(c[0]) + ((c[7] * q) >> 11) + ((c[1] * b6) >> 11)) * (1 << oss) +
       2) >>
      2;
  I x3 = (((c[2] * b6) >> 13) + ((c[6] * q) >> 16) + 2) >> 2;
  I b4 = (c[3] * (x3 + 32768)) >> 15;
  I b7 = (I(up) - b3) * (50000 >> oss);
  if (b4 <= 0 || b7 <= 0)
    return false;
  I p = b7 < 2147483648LL ? 2 * b7 / b4 : (b7 / b4) * 2;
  if (p < 25000 || p > 120000)
    return false;
  p += ((((p >> 8) * (p >> 8) * 3038) >> 16) + ((-7357 * p) >> 16) + 3791) >> 4;
  pa = int(p);
  return pa >= 30000 && pa <= 110000 && t10 >= -400 && t10 <= 850;
}
