# Spec 000: Baseline — Lengan robot gestur ITB Insight — V1

Status: implemented (retroaktif — ditulis setelah kode ada; perlu direview pemilik proyek)
Tanggal: 2026-11-14
Sumber: dokumen spesifikasi awal proyek (dihapus di spec 001, masih ada di riwayat git) dan
keputusan di [CLAUDE.md](../../CLAUDE.md)
Diperbarui: 2026-11-15 oleh [spec 001](../001-repo-structure/spec.md) (struktur repo, Arduino CLI)

Spec ini menggambarkan sistem **seperti adanya sekarang**, sebagai titik acuan bagi spec-spec
perubahan berikutnya. Perubahan pada perilaku di bawah ini wajib lewat spec baru
(`specs/NNN-…`) yang merujuk ke bagian spec ini. Spec ini hanya diperbarui **setelah** perubahan
selesai (status `implemented`).

## 1. Tujuan
Pengunjung pameran menggerakkan tangan di depan webcam, lalu lengan robot 3 servo mengikuti
secara real-time: kiri–kanan → base (yaw), naik–turun → lengan (pitch), cubit → gripper.
Operator bisa memantau dan menghentikan robot (E-STOP) kapan saja. Seluruh sistem bisa dijalankan
tanpa hardware (mode simulasi) dengan perilaku yang sama seperti robot asli.

## 2. Hardware (tetap, jangan diganti tanpa persetujuan)
Robot ini **hanya punya 3 servo total**: 2 sendi gerak + 1 gripper. Jangan menambah sendi.

| Komponen | Detail |
| --- | --- |
| Kontroler | ESP32 DevKit (Arduino core), terhubung ke laptop via USB |
| Servo base | 1× MG90S, putaran horizontal (yaw), GPIO 13 |
| Servo lengan | 1× MG90S, angkat/turun lengan (pitch) di atas base, GPIO 14 |
| Servo gripper | 1× SG90, buka/tutup capit di ujung lengan, GPIO 27 |
| Daya servo | PSU 5V ≥ 2A terpisah, kapasitor 1000 µF, GND disatukan dengan ESP32 |
| Kamera | Webcam USB 720p 30 fps, posisi tetap menghadap area interaksi |
| Komputer | Laptop Windows/Linux/macOS |

(Base dan lengan akan diganti MG996R lewat spec 002 `servo-mg996r`.)

Geometri (placeholder, akan diukur, diatur lewat config dan tidak di-hardcode):
- `L` panjang lengan dari sumbu servo lengan ke titik tengah gripper: 10.0 cm
- `H0` tinggi sumbu servo lengan dari meja: 6.0 cm

Konsekuensi desain 2 sendi: panjang lengan tetap, jadi ujung gripper bergerak di permukaan
"kubah" berjari-jari `L`. Tidak ada gerak maju–mundur terpisah, dan tidak perlu estimasi jarak
tangan ke kamera.

## 3. Perilaku
### 3.1 Input → sudut
- Sumber input: webcam (MediaPipe, frame di-mirror), `--video`, `--mouse`, `--demo`.
- Fitur tangan: landmark 9 (x, y), pinch = |lm4–lm8| / |lm0–lm9|. Tangan terbesar yang dipakai.
- Filter One Euro (default) atau EMA, diterapkan ke x dan y.
- x → yaw linear dengan clamp (`yaw_range`). y → tinggi ujung gripper (mode `height`) → pitch
  lewat `asin`, atau y → pitch langsung (mode `angle`). Pinch → grip dengan hysteresis.
- Sendi → servo: `offset + sign × sudut`, di-clamp ke `servos.*.min/max`.

### 3.2 State machine
IDLE → (tangan terlihat) → LIVE → (tangan hilang > `idle_timeout_s`) → IDLE.
Di LIVE, tangan yang hilang sebentar membuat robot menahan target terakhir.
E-STOP **terkunci**: robot diam di posisinya saat itu (dikirim sebagai target + keep-alive) sampai
Space/tombol ditekan lagi, lalu masuk IDLE. Saat masuk IDLE, aplikasi mengirim `H`.

### 3.3 Protokol serial (115200, ASCII, `\n`)
`A <base> <lengan> <grip01>` (tanpa balasan), `H`, `S <1..30>`, `G <open> <close>`, `P` → `OK`.
Baris yang tidak valid → `ERR <pesan>`. Saat boot → `READY`. `A` dikirim hanya kalau nilainya
berubah, atau minimal tiap `keepalive_ms` (200 ms). Setelah `READY` (atau `OK` dari ping),
aplikasi mengirim `S` dan `G` dari config.

### 3.4 Firmware ESP32
Lokasi: `esp32/ArmRobot/ArmRobot.ino`. Build dengan Arduino CLI (`arduino-cli compile
esp32/ArmRobot`). `sketch.yaml` mengunci FQBN `esp32:esp32:esp32`, core esp32 3.3.12, dan
ESP32Servo 3.2.1. Port upload diberikan saat upload (`-p COMx`).
Loop 50 Hz, tiap tick maksimal `MAX_STEP` (3°). Ke home pakai 1°/tick. Clamp `MIN_DEG/MAX_DEG`.
Watchdog: 1 s tanpa `A` → tahan posisi, 10 s → pulang pelan ke home. Parsing tanpa blocking.

### 3.5 Mode
- **Simulasi:** `MockLink` + `VirtualESP32` (tiruan firmware di Python, perilakunya identik).
- **Asli:** `SerialLink`: thread baca, reconnect tiap 1 s, `VirtualESP32` sebagai bayangan
  untuk memperkirakan posisi servo.

### 3.6 UI
- Utama: web lokal (`http://localhost:8765`, hanya 127.0.0.1, dibuka sebagai jendela app
  Edge/Chrome). Isinya model 3D prosedural (Three.js, offline), kamera + overlay tangan, tabel
  sendi, grafik 10 detik, log, status, dan tombol E-STOP. Desain: `digital-twin/app/web/DESIGN.md`.
- Cadangan: jendela OpenCV (`--ui opencv`).
- Keyboard: Space E-STOP, V sudut pandang, C kalibrasi, F layar penuh, U cabut kabel (sim), Q keluar.

### 3.7 Tools
`tools/serial_console.py` (manual, `--mock`), `tools/calibrate_servo.py` (menulis `servos.*`
ke `config.yaml` tanpa menghapus komentar).

## 4. Kriteria sukses (yang sudah terpenuhi)
- [x] `pytest`: 48 tes lulus (mapping, kinematika, servo map, firmware tiruan + sinkron konstanta,
      SerialLink dengan port palsu, server web, controller).
- [x] Mode simulasi dicek di browser pada 1920×1080 dan 1366×768: Siaga/Aktif/E-STOP/terputus.
- [x] Firmware dikompilasi dengan Arduino CLI (flash 21%, RAM 6%), dijaga oleh tes pytest.
- [ ] Firmware diunggah ke ESP32 fisik. **Belum** (hardware belum siap).
- [ ] Robot fisik mengikuti tangan dan gripper menutup saat dicubit. **Belum dites.**

## 5. Strategi tes
- Python: pytest di `digital-twin/tests/`. Logika pure dites langsung. Firmware dites lewat
  `VirtualESP32`, tes sinkron konstanta dengan `ArmRobot.ino`, dan tes kompilasi Arduino CLI
  (di-skip kalau `arduino-cli` tidak terpasang).
- JavaScript UI: **belum ada tes otomatis** (lihat §7).
- Hardware: checklist manual di README.

## 6. Batasan
- Selalu: clamp di Python dan firmware, parameter fisik lewat `config.yaml`, semua fitur jalan
  dengan `--mode sim`.
- Tanya dulu: menambah dependensi, mengubah protokol serial, mengubah geometri atau batas sudut.
- Jangan pernah: menambah sendi/servo, IK multi-link, estimasi kedalaman, memuat CDN di UI.

## 7. Celah yang diketahui (kandidat spec berikutnya)
- Logika JS UI (`hud.js`, `twin.js`, `main.js`) belum dites otomatis. Rencananya: pisahkan logika
  murni dan tes dengan `node --test` (keputusan 2026-11-14: tanpa dependensi baru).
- Firmware belum dites di hardware.
- M7 record & playback belum dikerjakan (opsional).
- Ukuran final `L`/`H0`, bentuk gripper, dan rentang sudut aman secara mekanik belum diputuskan.

## Catatan diskusi
- 2026-11-14: SDD diadopsi. Spec disimpan di `specs/NNN-nama/`, enforcement lewat CLAUDE.md
  (tanpa hook), perubahan dokumen/teks boleh tanpa spec, tes tanpa dependensi baru
  (pytest + `node --test`; firmware lewat `VirtualESP32`).
