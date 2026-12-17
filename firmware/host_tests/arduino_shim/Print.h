#pragma once
#include <stdarg.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

class Print {
public:
  virtual ~Print() {}
  virtual size_t write(uint8_t c) = 0;
  size_t print(const char *text) {
    size_t n = 0;
    while (*text)
      n += write(uint8_t(*text++));
    return n;
  }
  size_t println(const char *text) { return print(text) + write('\n'); }
  size_t printf(const char *format, ...) __attribute__((format(printf, 2, 3))) {
    char text[128];
    va_list args;
    va_start(args, format);
    vsnprintf(text, sizeof text, format, args);
    va_end(args);
    return print(text);
  }
};
