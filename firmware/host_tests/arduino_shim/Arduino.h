// The few pieces of the Arduino core that Adafruit GFX needs, so the screen
// drawing code can be compiled and run on a laptop.
#pragma once
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <string>

#define PROGMEM
#define pgm_read_byte(addr) (*(const unsigned char *)(addr))
#define pgm_read_word(addr) (*(const unsigned short *)(addr))
#define pgm_read_dword(addr) (*(const unsigned int *)(addr))
#define F(text) (text)
#define radians(deg) ((deg) * 0.017453292519943295)

typedef bool boolean;
typedef uint8_t byte;
class __FlashStringHelper;

class String : public std::string {
public:
  using std::string::string;
};

#include "Print.h"
