// =====================================================================
//  ESP32Servo.h TIRUAN untuk SIL (spec 003). Tidak ada PWM; Servo hanya mencatat sudut
//  terakhir yang ditulis firmware. sil_main.cpp melaporkannya ke stderr ("POS ...").
//  Perilaku write() meniru ESP32Servo 3.2.1: nilai < 500 dianggap derajat, dipotong 0..180.
// =====================================================================
#pragma once

class ESP32PWM {
 public:
  static void allocateTimer(int) {}
};

class Servo {
 public:
  int attach(int pin, int minUs = 544, int maxUs = 2400) {
    pin_ = pin;
    minUs_ = minUs < 500 ? 500 : minUs;      // ESP32Servo memotong ke 500..2500 us
    maxUs_ = maxUs > 2500 ? 2500 : maxUs;
    attached_ = true;
    return 1;
  }
  void setPeriodHertz(int hz) { hz_ = hz; }
  void write(int value) {
    if (value < 500) {                        // derajat
      if (value < 0) value = 0;
      if (value > 180) value = 180;
      deg_ = value;
    }
    writes_++;
  }
  int read() const { return deg_; }
  bool attached() const { return attached_; }
  int pin() const { return pin_; }
  int minUs() const { return minUs_; }
  int maxUs() const { return maxUs_; }
  long writes() const { return writes_; }

 private:
  int pin_ = -1, minUs_ = 544, maxUs_ = 2400, hz_ = 50, deg_ = -1;
  bool attached_ = false;
  long writes_ = 0;
};
