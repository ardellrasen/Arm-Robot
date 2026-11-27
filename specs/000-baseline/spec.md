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
Robot ini punya **3 sendi dan 4 servo**: base, lengan, dan gripper. Sendi lengan digerakkan dua MG996R
yang berhadapan (spec 005). Jangan menambah sendi.
Diperbarui oleh [spec 002](../002-servo-mg996r/spec.md) (MG996R) dan [spec 005](../005-dual-arm-servo/spec.md)
(lengan dua servo).

| Komponen | Detail |
| --- | --- |
| Kontroler | ESP32 DevKit V1 (WROOM-32, Arduino core), daya dan serial lewat USB laptop |
| Servo base | 1× MG996R (180°), putaran horizontal (yaw), GPIO 13 |
| Servo lengan | 2× MG996R (180°), angkat/turun lengan (pitch) di atas base. Dilihat dari depan: kiri GPIO 14, kanan GPIO 26. Keduanya memegang poros yang sama dan berhadapan; firmware menulis kanan = 180 − kiri + trim |
| Servo gripper | 1× SG90, buka/tutup capit di ujung lengan, GPIO 27 |
| Daya servo | Adaptor 12 V 5 A → saklar → buck XL4016 (8 A) diatur **5,5 V**. GND disatukan dengan ESP32 |
| Kamera | Webcam USB 720p 30 fps, posisi tetap menghadap area interaksi |
| Komputer | Laptop Windows/Linux/macOS |

Spesifikasi MG996R (toko): 55 g; 40,7 × 19,7 × 42,9 mm; stall torque 9,4 kgf·cm (4,8 V) /
11 kgf·cm (6 V); 0,17 s/60° (4,8 V) / 0,14 s/60° (6 V); tegangan kerja 5–7,2 V; arus jalan
500–900 mA, stall 2,5 A (6 V); dead band 5 µs. Perkiraan arus keempat servo: normal 1–3 A, puncak
terburuk ≈ 8 A (3 MG996R stall + SG90), di atas kemampuan praktis adaptor 12 V 5 A + XL4016.
**Risiko (diterima di spec 005):** kalau trim salah, dua servo lengan saling melawan dan terus menarik
arus walau diam. Tanda: XL4016/servo panas, tegangan turun, ESP32 reset. Kalibrasi trim dulu.

Geometri (**perkiraan** untuk MG996R, diatur lewat config dan tidak di-hardcode; ganti dengan hasil
ukur setelah badan robot dibuat):
- `L` panjang lengan dari sumbu servo lengan ke titik tengah gripper: 15.0 cm
- `H0` tinggi sumbu servo lengan dari meja: 10.0 cm

Konsekuensi desain 2 sendi: panjang lengan tetap, jadi ujung gripper bergerak di permukaan
"kubah" berjari-jari `L`. Tidak ada gerak maju–mundur terpisah, dan tidak perlu estimasi jarak
tangan ke kamera.

### 2.1 Wiring (konfigurasi A+)
Skematik: [esp32/wiring.svg](../../esp32/wiring.svg). Mengikuti rangkaian anti-jitter Maker 101
(Instructables "One and Multiple Servo Motor Control With ESP32"), dengan ESP32 diberi daya dari USB.
- ESP32 **hanya** diberi daya dari USB laptop. Tidak ada sambungan 12 V atau +5,5 V ke VIN/5V ESP32.
- Sinyal 3,3 V dari GPIO langsung ke servo lewat resistor seri 330 Ω, **tanpa level shifter**.
  74AHCT125 hanya cadangan kalau servo tetap bergetar padahal daya sudah benar.
- Kapasitor 470 µF di dekat konektor servo (kaki + ke +5,5 V). Kapasitor 1000 µF di output XL4016
  **tidak dipakai** (pemilik proyek sudah menguji aman tanpanya).
- Breadboard hanya untuk ESP32, resistor, dan sinyal. Arus servo lewat terminal blok dan kabel
  18–20 AWG langsung dari XL4016 (rel breadboard hanya kuat sekitar 1–2 A).
- Output XL4016 diatur dan diukur dengan multimeter **sebelum** servo dipasang.

### 2.2 Daftar komponen (BOM)
| # | Komponen | Spesifikasi | Jumlah | Catatan |
| --- | --- | --- | --- | --- |
| 1 | ESP32 DevKit V1 | ESP32-WROOM-32 | 1 | Daya dari USB saja |
| 2 | Kabel USB data | Sesuai port DevKit (micro-USB / USB-C) | 1 | Bukan kabel khusus charging |
| 3 | Servo MG996R | Versi 180° | 3 | Base (GPIO 13), lengan kiri (GPIO 14), lengan kanan (GPIO 26) |
| 4 | Servo SG90 | 180° | 1 | Gripper (GPIO 27) |
| 5 | Adaptor PSU | 12 V DC, 5 A (60 W), jack 5,5 × 2,1 mm | 1 | |
| 6 | Jack DC female | 5,5 × 2,1 mm, terminal sekrup | 1 | Input adaptor |
| 7 | Saklar daya | ≥ 5 A, di jalur +12 V sebelum XL4016 | 1 | Mematikan servo tanpa mencabut adaptor |
| 8 | Buck converter | XL4016, 8 A, dengan heatsink | 1 | Output 5,5 V. Bukan XL6009 (boost) |
| 9 | ~~Kapasitor elektrolit 1000 µF~~ | — | 0 | Tidak dipakai (sudah diuji aman tanpanya) |
| 10 | Kapasitor elektrolit | 470 µF, ≥ 16 V | 4 | Di dekat konektor servo (PCB: baris 5, 9, 13, 23) |
| 11 | Resistor | 330 Ω, ¼ W | 4 | Seri di tiap kabel sinyal (GPIO 13, 14, 26, 27) |
| 12 | Terminal blok sekrup | 2 pin, 5 mm (atau konektor tuas) | 3–4 | Rel daya servo +5,5 V dan GND |
| 13 | Header pin male | 3 pin, 2,54 mm | 4 | Colokan servo |
| 14 | Kabel daya | 18–20 AWG, merah dan hitam | ± 1 m | Jalur 5,5 V dan GND servo |
| 15 | Kabel jumper | 22–26 AWG | secukupnya | Sinyal dan GND ESP32 |
| 16 | Breadboard **atau** PCB matrix | Breadboard 830 titik, atau PCB matrix 5 × 7 cm (18 × 24 lubang) | 1 | PCB matrix: layout di [esp32/pcb-matrix-layout.svg](../../esp32/pcb-matrix-layout.svg) |
| 17 | Header female | 1 × 19 (atau 1 × 20 dipotong), 2,54 mm | 2 | Dudukan ESP32 di PCB matrix (kolom 8 dan 18) |
| 18 | Kawat tembaga tebal | 18–20 AWG / 0,8–1 mm | ± 30 cm | Bus GND dan +5,5 V di sisi solder PCB matrix |
| — | 74AHCT125N (DIP-14) | Level shifter | 0 (cadangan) | Hanya kalau servo bergetar walaupun daya sudah benar |
| Alat | Multimeter | — | 1 | Mengatur dan mengukur tegangan XL4016 |

Tidak dipakai: sekring (keputusan pemilik proyek), serta kapasitor 100 µF, dioda SB560, dan
regulator 7805 dari video (untuk daya ESP32 lewat VIN, padahal ESP32 diberi daya dari USB).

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
`A <base> <lengan> <grip01>` (tanpa balasan), `H`, `S <1..30>`, `G <open> <close>`, `P`,
`K <trim>` (−15..15, spec 005) → `OK`.
Baris yang tidak valid → `ERR <pesan>`. Saat boot → `READY`. `A` dikirim hanya kalau nilainya
berubah, atau minimal tiap `keepalive_ms` (200 ms). Setelah `READY` (atau `OK` dari ping, atau
laporan `T` kalau firmware sudah berjalan), aplikasi mengirim `S`, `G`, lalu `K` dari config.

Laporan firmware ([spec 004](../004-firmware-telemetry/spec.md)):
- `T <posisi b l g l2> | <target b l g l2> | <AKTIF|TAHAN|PULANG>` (`l2` = servo lengan kanan,
  spec 005; aplikasi tetap bisa membaca format lama 3 sudut): saat posisi/target/status berubah
  (paling sering 10×/detik) dan 1×/detik walau diam. Laporan pertama langsung setelah `READY`.
- `INFO terhubung` (perintah `A` pertama, atau setelah TAHAN/PULANG), `INFO terputus` (AKTIF→TAHAN).
- `T 0` / `T 1` → `OK`: mematikan/menyalakan laporan `T` dan `INFO`. Nilai lain → `ERR T harus 0 atau 1`.
- Aplikasi: laporan basi > 2 s (kecuali setelah `T 0`) → ESP32 dianggap terputus.

### 3.4 Firmware ESP32
Lokasi: `esp32/ArmRobot/ArmRobot.ino`. Build dengan Arduino CLI (`arduino-cli compile
esp32/ArmRobot`). `sketch.yaml` mengunci FQBN `esp32:esp32:esp32`, core esp32 3.3.12, dan
ESP32Servo 3.2.1. Port upload diberikan saat upload (`-p COMx`).
Loop 50 Hz, tiap tick maksimal `MAX_STEP` (3°). Ke home pakai 1°/tick. Clamp `MIN_DEG/MAX_DEG`.
Watchdog: 1 s tanpa `A` → tahan posisi, 10 s → pulang pelan ke home. Parsing tanpa blocking.
Lebar pulsa per servo `SERVO_MIN_US`/`SERVO_MAX_US` {base, lengan, gripper} = {500, 500, 500} /
{2500, 2500, 2400} µs untuk 0–180° (MG996R / SG90; default, dikalibrasi di hardware).
Laporan status: `TELEMETRY_MIN_MS = 100`, `TELEMETRY_HEARTBEAT_MS = 1000` (flash 21%, RAM 6%).
Servo lengan kanan (spec 005): objek `servoArm2` di GPIO 26, di-attach tepat setelah lengan kiri.
Sudutnya selalu dihitung `arm2Deg = constrain(180 − currentDeg[lengan] + trimNow, 0, 180)` di tick
yang sama, jadi ikut langkah, TAHAN, PULANG, dan home. `K <trim>` mengatur `trimTarget`;
`trimNow` bergerak 1°/tick. Sebelum `K` diterima (termasuk saat boot), trim = 0.

### 3.5 Mode
- **Simulasi** (`--mode sim`) dan **SIL** (`--mode sil`, [spec 003](../003-firmware-sil/spec.md)):
  `SilLink` menjalankan `ArmRobot.ino` asli yang dikompilasi g++ bersama lapisan tiruan
  `digital-twin/sil/` (Serial lewat stdin/stdout). Build otomatis ke `digital-twin/build/sil/` hanya
  kalau sumber berubah. Tanpa g++: pesan jelas. Mode sim punya cabut kabel virtual (`U`). Tiruan
  Python `VirtualESP32` dihapus di spec 004.
- **Asli** (`--mode real`): `SerialLink`: thread baca, reconnect tiap 1 s. `serial.port: auto`
  (default) mencari port ESP32 dari VID:PID chip USB (CP2102 / CH340 / CH9102), mencatat kandidat,
  dan mencari ulang setiap mencoba menyambung. `--port` memaksa port tertentu.
- Di semua mode, posisi model 3D = posisi di laporan `T` terakhir. Sebelum ada laporan, dipakai
  target terakhir.

### 3.6 UI
- Utama: web lokal (`http://localhost:8765`, hanya 127.0.0.1, dibuka sebagai jendela app
  Edge/Chrome). Isinya model 3D prosedural (Three.js, offline), kamera + overlay tangan, tabel
  sendi, grafik 10 detik, log, status, dan tombol E-STOP. Desain: `digital-twin/app/web/DESIGN.md`.
- Model 3D: servo base MG996R, dua servo lengan MG996R berhadapan di luar pelat lengan (kiri dari
  depan = +z three, spec 005), gripper SG90. Ukuran servo dan tata letak bagian statis
  (pelat, tiang, turret, bracket, servo lengan, poros) dihitung dari `L`/`H0` oleh modul murni
  `app/web/js/robot_dims.js`, yang menolak `H0` terlalu kecil untuk MG996R (minimal ≈ 8,3 cm).
- **Serial monitor** (spec 004): tombol di bilah atas membuka `monitor.html` di jendela terpisah.
  Menampilkan semua baris laptop ↔ ESP32 (waktu, arah, isi; riwayat 200 baris saat dibuka, simpan
  maks 2000), jeda gulir, bersihkan, filter laporan `T`. Kotak isian mengirim satu baris (≤ 63
  karakter ASCII) lewat `POST /api/cmd {"cmd":"serial"}`, hanya saat IDLE/ESTOP (dicek di server).
  Data lewat SSE `/serial`. Log halaman utama tidak memuat `A` dan `T`.
- Teks posisi firmware: `servo b, l, g, kanan l2` (`app/web/js/fw_text.js`, spec 005).
- Cadangan: jendela OpenCV (`--ui opencv`).
- Keyboard: Space E-STOP, V sudut pandang, C kalibrasi, F layar penuh, U cabut kabel (sim), Q keluar.

### 3.7 Tools
`tools/serial_console.py` (manual; port otomatis, `--port`, atau `--mock` = firmware asli lewat
SIL), `tools/calibrate_servo.py` (menulis `servos.*` ke `config.yaml` tanpa menghapus komentar;
menampilkan posisi dari laporan `T`; perintah `trim =N|+N|-N` untuk `servos.lengan2.trim`, spec 005).

## 4. Kriteria sukses (yang sudah terpenuhi)
- [x] `pytest`: 48 tes lulus (mapping, kinematika, servo map, firmware tiruan + sinkron konstanta,
      SerialLink dengan port palsu, server web, controller).
- [x] Mode simulasi dicek di browser pada 1920×1080 dan 1366×768: Siaga/Aktif/E-STOP/terputus.
- [x] Firmware dikompilasi dengan Arduino CLI (flash 21%, RAM 6%), dijaga oleh tes pytest.
- [ ] Firmware diunggah ke ESP32 fisik. **Belum** (hardware belum siap).
- [ ] Robot fisik mengikuti tangan dan gripper menutup saat dicubit. **Belum dites.**

## 5. Strategi tes
- Python: pytest di `digital-twin/tests/`. Logika pure dites langsung. Link/controller/web tanpa
  hardware memakai `tests/fakes.py::FakeLink`; `SerialLink` dengan port serial palsu; port otomatis
  dengan daftar port palsu.
- Firmware: **firmware asli dites lewat SIL** dengan jam manual (`tests/test_sil_firmware.py`:
  boot, ping, rate limit, watchdog, ERR, clamp, `S`/`G`, waving 2 Hz 10 s) dan tes kompilasi
  Arduino CLI. Laporan `T`/`INFO` belum punya tes SIL sendiri (spec 004 dikerjakan langsung atas
  permintaan pemilik proyek; dicek manual dan lewat jendela monitor). Tes SIL di-skip kalau g++ tidak ada, tes kompilasi di-skip kalau `arduino-cli`
  tidak ada.
- JavaScript UI: logika murni dites dengan `node --test` di `digital-twin/tests/js/` (saat ini
  `robot_dims.js`, `mode_text.js`, `monitor_model.js`), dijalankan juga oleh pytest (`tests/test_js.py`, di-skip kalau Node tidak ada).
  `digital-twin/package.json` hanya penanda modul ES, tanpa dependensi npm. Sisa logika UI belum
  dites (lihat §7).
- Hardware: checklist manual di README.

## 6. Batasan
- Selalu: clamp di Python dan firmware, parameter fisik lewat `config.yaml`, semua fitur jalan
  dengan `--mode sim` (dan `--mode sil` kalau g++ ada).
- Tanya dulu: menambah dependensi, mengubah protokol serial, mengubah geometri atau batas sudut.
- Jangan pernah: menambah sendi/servo, IK multi-link, estimasi kedalaman, memuat CDN di UI.

## 7. Celah yang diketahui (kandidat spec berikutnya)
- Logika JS UI (`hud.js`, `main.js`, sisa `twin.js`) belum dites otomatis. Polanya sudah ada:
  pisahkan logika murni lalu tes dengan `node --test` (seperti `robot_dims.js`).
- Firmware dan wiring A+ belum dites di hardware (checklist di README).
- M7 record & playback belum dikerjakan (opsional).
- Firmware: kalau ESP32 reset di tengah jalan (misalnya brown-out) sementara laptop masih mengirim
  `A`, perintah yang menumpuk selama `delay(200)` diproses sebelum pengejaran tick, sehingga servo
  bisa melompat beberapa langkah sekaligus (ditemukan lewat SIL, spec 003). Kandidat perbaikan
  firmware lewat spec sendiri.
- `tests/test_web.py::test_mjpeg_stream` kadang timeout (race di `web_server.py`, lihat spec 002).
- `L`/`H0` masih perkiraan untuk MG996R (15 / 10 cm). Ukuran final, bentuk gripper, dan rentang
  sudut aman secara mekanik belum diputuskan.
- Firmware spec 005 (servo lengan kanan, `K`, `T` 4 sudut) tidak punya skenario SIL baru (keputusan
  pemilik proyek: dites langsung di hardware). Tes SIL lama tetap lulus.

## Catatan diskusi
- 2026-11-14: SDD diadopsi. Spec disimpan di `specs/NNN-nama/`, enforcement lewat CLAUDE.md
  (tanpa hook), perubahan dokumen/teks boleh tanpa spec, tes tanpa dependensi baru
  (pytest + `node --test`; firmware lewat `VirtualESP32`).
- 2026-11-23: Spec 005: sendi lengan digerakkan dua MG996R berhadapan (GPIO 14 kiri, GPIO 26 kanan
  dari depan), cermin dihitung di firmware, trim `servos.lengan2.trim` lewat `K`, laporan `T` 4 sudut.
