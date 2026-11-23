// =====================================================================
//  Robot Arm ITB Insight - Firmware ESP32
//  3 sendi, 4 servo: base (GPIO 13), lengan kiri (GPIO 14), gripper (GPIO 27),
//  lengan kanan (GPIO 26, spec 005) = cerminan lengan kiri: 180 - lengan + trim.
//  Kiri/kanan dilihat dari depan robot. Kedua servo lengan memegang poros yang sama, berhadapan.
//  Protokol serial 115200, ASCII, satu perintah per baris '\n':
//    A <base> <lengan> <grip>   target sudut servo; grip 0 = buka, 1 = tutup
//    H                          pulang pelan ke home            -> OK
//    S <deg_per_tick>           batas kecepatan (1..30)         -> OK
//    G <open> <close>           sudut gripper buka/tutup (0..180) -> OK   (tambahan)
//    P                          ping                            -> OK
//    T <0|1>                    matikan/nyalakan laporan status -> OK   (spec 004)
//    K <trim>                   trim servo lengan kanan (-15..15) -> OK (spec 005)
//  Balasan: READY (sekali setelah boot), OK, ERR <pesan>
//
//  Laporan status (spec 004), dikirim saat berubah (paling sering 10x/detik) dan 1x/detik walau diam:
//    T <posisi b l g l2> | <target b l g l2> | <AKTIF|TAHAN|PULANG>
//    contoh: T 90 60 20 120 | 90 60 20 120 | AKTIF   (l2 = servo lengan kanan, spec 005)
//  Pesan koneksi: INFO terhubung (perintah A pertama / setelah TAHAN atau PULANG),
//                 INFO terputus  (1 detik tanpa perintah A)
//
//  Mode simulasi aplikasi menjalankan file ini apa adanya (SIL, spec 003). Format laporan T
//  dibaca app/telemetry.py: kalau diubah, ubah juga di sana.
// =====================================================================
#include <Arduino.h>
#include <ESP32Servo.h>

// ---------------- Konstanta (sesuaikan setelah kalibrasi mekanik) ----------------
static const int PIN_BASE   = 13;
static const int PIN_LENGAN = 14;
static const int PIN_GRIP   = 27;
static const int PIN_LENGAN2 = 26;   // servo lengan kanan (spec 005), cerminan PIN_LENGAN
static const int TRIM_MAX    = 15;   // batas trim servo lengan kanan (derajat)

// Batas keselamatan per servo {base, lengan, gripper}
static const int MIN_DEG[3] = {20, 30, 0};
static const int MAX_DEG[3] = {160, 160, 180};

static const int HOME_BASE   = 90;
static const int HOME_LENGAN = 90;

static int gripOpenDeg  = 20;   // default, bisa diubah dengan perintah G
static int gripCloseDeg = 80;

static const uint32_t TICK_MS          = 20;     // loop servo 50 Hz
static const int      DEFAULT_MAX_STEP = 3;      // derajat per tick (~150 deg/s)
static const int      HOME_STEP        = 1;      // derajat per tick saat pulang ke home
static const uint32_t HOLD_TIMEOUT_MS  = 1000;   // tanpa perintah A -> tahan posisi
static const uint32_t HOME_TIMEOUT_MS  = 10000;  // tanpa perintah A -> pulang ke home

// Lebar pulsa per servo {base, lengan, gripper} untuk 0°..180°.
// Base & lengan MG996R: 500..2500 us (batas terlebar ESP32Servo). Gripper SG90: 500..2400 us.
// Nilai default; dikalibrasi ulang di hardware. Ujung 0°/180° tidak pernah dikirim karena MIN/MAX_DEG.
static const int SERVO_MIN_US[3] = {500, 500, 500};
static const int SERVO_MAX_US[3] = {2500, 2500, 2400};

static const uint32_t TELEMETRY_MIN_MS       = 100;   // laporan saat berubah: maks 10x/detik
static const uint32_t TELEMETRY_HEARTBEAT_MS = 1000;  // laporan walau diam: 1x/detik
// ----------------------------------------------------------------------------------

enum WatchdogState { WD_ACTIVE, WD_HOLD, WD_HOME };

Servo servos[3];
Servo servoArm2;                     // lengan kanan: sudutnya selalu dihitung dari lengan kiri
static const int PINS[3] = {PIN_BASE, PIN_LENGAN, PIN_GRIP};

int currentDeg[3];
int targetDeg[3];
int maxStep = DEFAULT_MAX_STEP;
int stepNow = DEFAULT_MAX_STEP;
int trimTarget = 0;                  // dari perintah K (dikirim aplikasi dari config.yaml)
int trimNow = 0;                     // bergerak 1 derajat per tick menuju trimTarget
uint32_t lastACommandMs = 0;
uint32_t lastTickMs = 0;
WatchdogState wdState = WD_HOME;

char lineBuf[64];
size_t lineLen = 0;
bool lineOverflow = false;

// Laporan status (spec 004)
bool telemetryOn = true;
uint32_t lastReportMs = 0;
int lastReported[9] = {-1, -1, -1, -1, -1, -1, -1, -1, -1};   // posisi x4, target x4, watchdog

static int clampDeg(int i, int v) { return constrain(v, MIN_DEG[i], MAX_DEG[i]); }

// Sudut servo lengan kanan: cermin lengan kiri karena dipasang berhadapan, ditambah trim.
static int arm2Deg(int lenganDeg, int trim) { return constrain(180 - lenganDeg + trim, 0, 180); }

static const char* wdName(WatchdogState s) {
  if (s == WD_ACTIVE) return "AKTIF";
  if (s == WD_HOLD) return "TAHAN";
  return "PULANG";
}

static void reportStatus(uint32_t now) {
  char buf[64];
  int pos2 = arm2Deg(currentDeg[1], trimNow);
  int tgt2 = arm2Deg(targetDeg[1], trimTarget);
  snprintf(buf, sizeof(buf), "T %d %d %d %d | %d %d %d %d | %s",
           currentDeg[0], currentDeg[1], currentDeg[2], pos2,
           targetDeg[0], targetDeg[1], targetDeg[2], tgt2, wdName(wdState));
  Serial.println(buf);
  for (int i = 0; i < 3; i++) {
    lastReported[i] = currentDeg[i];
    lastReported[i + 4] = targetDeg[i];
  }
  lastReported[3] = pos2;
  lastReported[7] = tgt2;
  lastReported[8] = (int)wdState;
  lastReportMs = now;
}

// Kirim laporan kalau ada perubahan (paling cepat tiap 100 ms) atau sudah 1 detik sejak laporan terakhir.
static void maybeReport(uint32_t now) {
  if (!telemetryOn) return;
  bool changed = lastReported[8] != (int)wdState
              || lastReported[3] != arm2Deg(currentDeg[1], trimNow)
              || lastReported[7] != arm2Deg(targetDeg[1], trimTarget);
  for (int i = 0; i < 3; i++) {
    if (lastReported[i] != currentDeg[i] || lastReported[i + 4] != targetDeg[i]) changed = true;
  }
  uint32_t elapsed = now - lastReportMs;
  if ((changed && elapsed >= TELEMETRY_MIN_MS) || elapsed >= TELEMETRY_HEARTBEAT_MS) reportStatus(now);
}

static void info(const char* text) {
  if (!telemetryOn) return;
  char buf[48];
  snprintf(buf, sizeof(buf), "INFO %s", text);
  Serial.println(buf);
}

static void goHome() {
  targetDeg[0] = clampDeg(0, HOME_BASE);
  targetDeg[1] = clampDeg(1, HOME_LENGAN);
  targetDeg[2] = clampDeg(2, gripOpenDeg);
  stepNow = HOME_STEP;
}

// Parse bilangan bulat ketat (boleh tanda minus). true kalau valid.
static bool parseInt(const char* s, int& out) {
  if (s == nullptr || *s == '\0') return false;
  char* end = nullptr;
  long v = strtol(s, &end, 10);
  if (end == s || *end != '\0') return false;
  if (v < -10000 || v > 10000) return false;
  out = (int)v;
  return true;
}

static void handleLine(char* line) {
  char* tok[5];
  int n = 0;
  for (char* t = strtok(line, " \t\r"); t && n < 5; t = strtok(nullptr, " \t\r")) tok[n++] = t;
  if (n == 0) return;
  char cmd = toupper(tok[0][0]);
  bool single = tok[0][1] == '\0';

  if (single && cmd == 'A' && n == 4) {
    int b, l, g;
    if (!parseInt(tok[1], b) || !parseInt(tok[2], l) || !parseInt(tok[3], g)) {
      Serial.println("ERR angka tidak valid"); return;
    }
    if (g != 0 && g != 1) { Serial.println("ERR grip harus 0 atau 1"); return; }
    if (wdState != WD_ACTIVE) info("terhubung");          // A pertama, atau setelah TAHAN/PULANG
    targetDeg[0] = clampDeg(0, b);
    targetDeg[1] = clampDeg(1, l);
    targetDeg[2] = clampDeg(2, g ? gripCloseDeg : gripOpenDeg);
    stepNow = maxStep;
    lastACommandMs = millis();
    wdState = WD_ACTIVE;
    return;  // A tidak dibalas (supaya serial tidak penuh)
  }
  if (single && cmd == 'H' && n == 1) {
    goHome();
    wdState = WD_HOME;
    Serial.println("OK"); return;
  }
  if (single && cmd == 'S' && n == 2) {
    int v;
    if (!parseInt(tok[1], v)) { Serial.println("ERR angka tidak valid"); return; }
    if (v < 1 || v > 30) { Serial.println("ERR S harus 1..30"); return; }
    maxStep = v;
    if (wdState == WD_ACTIVE) stepNow = v;
    Serial.println("OK"); return;
  }
  if (single && cmd == 'G' && n == 3) {
    int o, c;
    if (!parseInt(tok[1], o) || !parseInt(tok[2], c)) { Serial.println("ERR angka tidak valid"); return; }
    if (o < 0 || o > 180 || c < 0 || c > 180) { Serial.println("ERR G harus 0..180"); return; }
    bool wasClosed = abs(targetDeg[2] - gripCloseDeg) < abs(targetDeg[2] - gripOpenDeg);
    gripOpenDeg = o;
    gripCloseDeg = c;
    targetDeg[2] = clampDeg(2, wasClosed ? c : o);
    Serial.println("OK"); return;
  }
  if (single && cmd == 'P' && n == 1) {
    Serial.println("OK"); return;
  }
  if (single && cmd == 'T' && n == 2) {
    int v;
    if (!parseInt(tok[1], v)) { Serial.println("ERR angka tidak valid"); return; }
    if (v != 0 && v != 1) { Serial.println("ERR T harus 0 atau 1"); return; }
    telemetryOn = (v == 1);
    if (telemetryOn) lastReportMs = millis() - TELEMETRY_HEARTBEAT_MS;   // langsung lapor lagi
    Serial.println("OK"); return;
  }
  if (single && cmd == 'K' && n == 2) {
    int v;
    if (!parseInt(tok[1], v)) { Serial.println("ERR angka tidak valid"); return; }
    if (v < -TRIM_MAX || v > TRIM_MAX) { Serial.println("ERR K harus -15..15"); return; }
    trimTarget = v;                                       // diterapkan bertahap di servoTick
    Serial.println("OK"); return;
  }
  Serial.println("ERR perintah tidak dikenal");
}

// Baca serial tanpa blocking; baris terlalu panjang dibuang dan dibalas ERR.
static void pollSerial() {
  while (Serial.available() > 0) {
    char c = (char)Serial.read();
    if (c == '\n') {
      if (lineOverflow) {
        Serial.println("ERR baris terlalu panjang");
      } else {
        lineBuf[lineLen] = '\0';
        handleLine(lineBuf);
      }
      lineLen = 0;
      lineOverflow = false;
    } else if (!lineOverflow) {
      if (lineLen < sizeof(lineBuf) - 1) lineBuf[lineLen++] = c;
      else lineOverflow = true;
    }
  }
}

static void servoTick(uint32_t now) {
  uint32_t idle = now - lastACommandMs;
  if (wdState == WD_ACTIVE && idle > HOLD_TIMEOUT_MS) {
    wdState = WD_HOLD;                                   // tahan posisi terakhir
    for (int i = 0; i < 3; i++) targetDeg[i] = currentDeg[i];
    info("terputus");
  }
  if (wdState == WD_HOLD && idle > HOME_TIMEOUT_MS) {
    wdState = WD_HOME;                                   // pulang pelan ke home
    goHome();
  }
  for (int i = 0; i < 3; i++) {
    int d = targetDeg[i] - currentDeg[i];
    if (abs(d) <= stepNow) currentDeg[i] = targetDeg[i];
    else currentDeg[i] += (d > 0) ? stepNow : -stepNow;
    servos[i].write(currentDeg[i]);
  }
  // servo lengan kanan ditulis di tick yang sama, dari posisi lengan kiri yang baru
  if (trimNow < trimTarget) trimNow++;
  else if (trimNow > trimTarget) trimNow--;
  servoArm2.write(arm2Deg(currentDeg[1], trimNow));
}

void setup() {
  Serial.begin(115200);
  ESP32PWM::allocateTimer(0);
  ESP32PWM::allocateTimer(1);

  currentDeg[0] = clampDeg(0, HOME_BASE);
  currentDeg[1] = clampDeg(1, HOME_LENGAN);
  currentDeg[2] = clampDeg(2, gripOpenDeg);
  for (int i = 0; i < 3; i++) {
    targetDeg[i] = currentDeg[i];
    servos[i].setPeriodHertz(50);
    servos[i].attach(PINS[i], SERVO_MIN_US[i], SERVO_MAX_US[i]);
    servos[i].write(currentDeg[i]);
    if (i == 1) {                                         // lengan kanan tepat setelah lengan kiri
      servoArm2.setPeriodHertz(50);
      servoArm2.attach(PIN_LENGAN2, SERVO_MIN_US[1], SERVO_MAX_US[1]);
      servoArm2.write(arm2Deg(currentDeg[1], trimNow));
    }
  }
  lastACommandMs = millis();
  lastTickMs = millis();
  delay(200);
  Serial.println("READY");
  reportStatus(millis());                                 // laporan pertama langsung setelah READY
}

void loop() {
  pollSerial();
  uint32_t now = millis();
  if (now - lastTickMs >= TICK_MS) {
    lastTickMs += TICK_MS;
    if (now - lastTickMs > 10 * TICK_MS) lastTickMs = now;  // jangan mengejar kalau tertinggal jauh
    servoTick(now);
  }
  maybeReport(now);
}
