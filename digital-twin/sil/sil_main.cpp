// =====================================================================
//  Program SIL (spec 003): menjalankan firmware ESP32 ASLI di Windows.
//  ArmRobot.ino di-#include apa adanya (tidak disalin, tidak diubah).
//
//  Argumen:
//    --clock real    (default) millis() = waktu nyata; stdin dibaca oleh thread terpisah.
//    --clock manual  waktu hanya maju lewat baris "#ADV <ms>" (untuk tes, hasil selalu sama).
//                    Baris lain diteruskan ke Serial, lalu loop() dipanggil sekali.
//                    Baris berawalan '#' tidak pernah sampai ke firmware.
//  Output:
//    stdout : balasan firmware (Serial.println), persis seperti di ESP32 ("\r\n").
//    stderr : "POS <ms> <base> <lengan> <grip>" setiap kali sudut servo berubah;
//             (jam manual) "SER <ms> <baris>" untuk setiap baris yang dikirim firmware.
// =====================================================================
#include <chrono>
#include <cstdio>
#include <cstring>
#include <deque>
#include <mutex>
#include <string>
#include <thread>

#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#include <windows.h>
#include <timeapi.h>
#endif

#include "Arduino.h"
#include "ESP32Servo.h"

// ---------------- jam ----------------
static bool g_manual = false;
static uint32_t g_simMs = 0;
static const auto g_start = std::chrono::steady_clock::now();

uint32_t millis() {
  if (g_manual) return g_simMs;
  return (uint32_t)std::chrono::duration_cast<std::chrono::milliseconds>(
             std::chrono::steady_clock::now() - g_start).count();
}

void delay(uint32_t ms) {
  if (g_manual) { g_simMs += ms; return; }
  std::this_thread::sleep_for(std::chrono::milliseconds(ms));
}

// ---------------- Serial ----------------
static std::mutex g_inMutex;
static std::deque<char> g_input;

void SilSerial::begin(unsigned long) {}

int SilSerial::available() {
  std::lock_guard<std::mutex> lock(g_inMutex);
  return (int)g_input.size();
}

int SilSerial::read() {
  std::lock_guard<std::mutex> lock(g_inMutex);
  if (g_input.empty()) return -1;
  char c = g_input.front();
  g_input.pop_front();
  return (unsigned char)c;
}

void SilSerial::println(const char* text) {
  std::fputs(text, stdout);
  std::fputs("\r\n", stdout);
  std::fflush(stdout);
  if (g_manual) {                             // jam manual: catat waktu tiap baris untuk tes
    std::fprintf(stderr, "SER %lu %s\n", (unsigned long)millis(), text);
    std::fflush(stderr);
  }
}

SilSerial Serial;

static void pushInput(const std::string& s) {
  std::lock_guard<std::mutex> lock(g_inMutex);
  for (char c : s) g_input.push_back(c);
}

// ---------------- firmware ASLI ----------------
#include "../../esp32/ArmRobot/ArmRobot.ino"

// ---------------- laporan posisi ----------------
static int g_lastPos[3] = {-2, -2, -2};

static void reportPositions() {
  int p[3] = {servos[0].read(), servos[1].read(), servos[2].read()};
  if (p[0] == g_lastPos[0] && p[1] == g_lastPos[1] && p[2] == g_lastPos[2]) return;
  std::memcpy(g_lastPos, p, sizeof p);
  std::fprintf(stderr, "POS %lu %d %d %d\n", (unsigned long)millis(), p[0], p[1], p[2]);
  std::fflush(stderr);
}

// ESP32 asli memanggil loop() ribuan kali per milidetik. SIL memanggilnya beberapa kali per
// milidetik supaya pengejaran tick (catch-up) selesai secepat di hardware.
static const int LOOPS_PER_MS = 20;

static void stepLoop() {
  for (int i = 0; i < LOOPS_PER_MS; i++) loop();
  reportPositions();
}

// ---------------- mode jam manual ----------------
static int runManual() {
  // Di ESP32 asli loop() langsung berjalan setelah READY, sebelum laptop sempat mengirim apa pun,
  // sehingga pengejaran tick setelah delay(200) selesai lebih dulu.
  stepLoop();
  char buf[256];
  while (std::fgets(buf, sizeof buf, stdin)) {
    std::string line(buf);
    while (!line.empty() && (line.back() == '\n' || line.back() == '\r')) line.pop_back();
    if (!line.empty() && line[0] == '#') {
      unsigned long ms = 0;
      if (std::sscanf(line.c_str(), "#ADV %lu", &ms) == 1) {
        for (unsigned long i = 0; i < ms; i++) { g_simMs++; stepLoop(); }
      }
      continue;                                   // baris '#' tidak sampai ke firmware
    }
    pushInput(line + "\n");
    stepLoop();
  }
  return 0;
}

// ---------------- mode jam nyata ----------------
static std::mutex g_eofMutex;
static bool g_eof = false;

static void readerThread() {
  int c;
  while ((c = std::fgetc(stdin)) != EOF) {
    char ch = (char)c;
    pushInput(std::string(1, ch));
  }
  std::lock_guard<std::mutex> lock(g_eofMutex);
  g_eof = true;
}

static int runReal() {
#ifdef _WIN32
  timeBeginPeriod(1);                             // tidur 1 ms yang benar-benar ~1 ms
#endif
  std::thread(readerThread).detach();
  for (;;) {
    stepLoop();
    {
      std::lock_guard<std::mutex> lock(g_eofMutex);
      if (g_eof) break;                           // proses induk menutup stdin -> selesai
    }
    std::this_thread::sleep_for(std::chrono::milliseconds(1));
  }
  return 0;
}

int main(int argc, char** argv) {
#ifdef _WIN32
  _setmode(_fileno(stdout), _O_BINARY);           // "\r\n" dikirim apa adanya
  _setmode(_fileno(stdin), _O_BINARY);
#endif
  for (int i = 1; i + 1 < argc; i++) {
    if (std::strcmp(argv[i], "--clock") == 0) g_manual = std::strcmp(argv[i + 1], "manual") == 0;
  }
  setup();
  reportPositions();
  return g_manual ? runManual() : runReal();
}
