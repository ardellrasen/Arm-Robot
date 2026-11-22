// =====================================================================
//  Arduino.h TIRUAN untuk SIL (spec 003): ArmRobot.ino asli dikompilasi untuk Windows.
//  Hanya API yang dipakai firmware. Implementasi ada di sil_main.cpp.
//  - Serial  : input dari stdin, output ke stdout (baris diakhiri "\r\n" seperti Arduino)
//  - millis(): jam nyata atau jam terkendali (--clock manual)
// =====================================================================
#pragma once

#include <cctype>    // toupper
#include <cstdint>   // uint32_t
#include <cstdlib>   // abs, strtol
#include <cstring>   // strtok

uint32_t millis();
void delay(uint32_t ms);

template <class T, class L, class H>
inline T constrain(T x, L lo, H hi) {
  return x < (T)lo ? (T)lo : (x > (T)hi ? (T)hi : x);
}

class SilSerial {
 public:
  void begin(unsigned long baud);
  int available();
  int read();
  void println(const char* text);
};

extern SilSerial Serial;
