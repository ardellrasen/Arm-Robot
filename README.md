# Robot Arm ITB Insight — Hand-Tracking Robot Arm

Gerakkan tangan di depan webcam dan robot 3 servo (base, lengan, gripper) mengikutinya.
Spesifikasi sistem ada di [specs/000-baseline/spec.md](specs/000-baseline/spec.md).

Repo ini berisi dua bagian:

| Folder | Isi | Build / jalankan |
| --- | --- | --- |
| [`esp32/ArmRobot/`](esp32/ArmRobot/) | Kode ESP32 (sketch Arduino) + `sketch.yaml` | `arduino-cli compile esp32/ArmRobot` |
| [`digital-twin/`](digital-twin/) | Aplikasi laptop: hand tracking, simulasi, UI 3D, tools, tes | `jalankan_simulasi.bat` |

## Dua mode

| Mode | Perintah | Butuh ESP32? |
| --- | --- | --- |
| **SIMULASI** | `python -m app.main --mode sim` | Tidak. ESP32 ditiru oleh `VirtualESP32` (rate limiter 50 Hz, watchdog, clamp — persis firmware) |
| **ASLI** | `python -m app.main --mode real --port COM5` | Ya, lewat USB |

Perintah `python -m app.main` dijalankan dari folder `digital-twin/`.
Kalau `--mode` tidak diberikan, mode dipilih dari `serial.mock` di `digital-twin/config/config.yaml`
(`true` = simulasi). Tampilan, mapping, dan state machine **sama persis** di kedua mode. Yang
berbeda hanya objek link (`MockLink` atau `SerialLink`), jadi kalau robot sudah jadi kamu cukup
ganti mode.

Sumber input (bisa dipakai di kedua mode):

- *(default)* webcam + MediaPipe Hands
- `--mouse`: tangan virtual. Posisi mouse = tangan, tahan klik kiri = cubit. Tidak perlu kamera.
- `--demo`: tangan virtual bergerak sendiri (untuk mengecek tampilan)
- `--video file.mp4`: input dari file video

Shortcut Windows: `jalankan_simulasi.bat` dan `jalankan_asli.bat` (argumen tambahan diteruskan,
mis. `jalankan_simulasi.bat --mouse`).

## Setup laptop (sekali saja)

MediaPipe butuh Python 3.10–3.12. Di laptop ini sudah ada Python 3.11. Venv ada di
`digital-twin/.venv`:

```bash
cd digital-twin
py -3.11 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m pytest -q
```

## Tampilan: digital twin 3D (default)

Saat aplikasi dijalankan, Python membuka server lokal di `http://localhost:8765` dan jendela
aplikasi Edge/Chrome (tanpa address bar). Semua file UI (Three.js r160, font IBM Plex Sans/Mono)
ada di `digital-twin/app/web/`, jadi UI **tetap jalan tanpa internet** di lokasi pameran. Konsep
visual, token warna/tipe, dan alasan desainnya dicatat di
[digital-twin/app/web/DESIGN.md](digital-twin/app/web/DESIGN.md).

- **Digital twin 3D.** Model robot dibuat prosedural dari `geometry.L` / `H0`: pedestal, servo
  base & lengan MG996R, lengan, dan gripper SG90 dengan 2 rahang. Ukuran dan tata letaknya dihitung
  oleh `app/web/js/robot_dims.js`. Pose model mengikuti posisi servo
  (hasil simulasi, atau perkiraan dari model firmware di mode asli). Selain itu ada kubah ruang kerja,
  sektor jangkauan di lantai, ghost target (garis putus-putus), jejak ujung gripper, dan label sudut
  tiap sendi. Sudut pandang: ISO, OPERATOR, ATAS, SAMPING (klik, atau tekan `V`). Kamera 3D bisa
  diputar/zoom dengan mouse.
- **Vision.** Video kamera dengan kerangka tangan, area interaksi, reticle, dan meter cubit.
  Pada `--mouse`, panel ini menjadi area tangan virtual: gerakkan pointer, tahan klik = cubit.
- **Telemetri.** Tabel sendi dengan bar rentang (posisi nyata + penanda target + sudut servo), grafik
  riwayat 10 detik (hover untuk melihat nilai), dan log sistem (state, TX/RX serial).
- **State visual.** Siaga (netral, robot berputar pelan + ajakan "Angkat tanganmu"), Aktif (hijau),
  Dihentikan (merah), dan robot terputus (kuning). Warnanya juga tampil di cincin LED status pada base
  model 3D.
- UI dirancang untuk layar 1920×1080 dan 1366×768. Untuk pameran, set `ui.fullscreen: true` atau
  tekan `F`.

UI jendela OpenCV lama masih ada sebagai cadangan: `--ui opencv` (atau `ui.backend: opencv`).

## Kontrol di aplikasi

| Tombol | Fungsi |
| --- | --- |
| `Space` / klik tombol merah | E-STOP (robot menahan posisi). Tekan lagi untuk **LANJUT** |
| `V` | Ganti sudut pandang 3D |
| `C` | Overlay kalibrasi: nilai x/y/pinch mentah, ambang cubit, perintah yang dikirim |
| `F` | Layar penuh on/off |
| `U` | (hanya simulasi) pura-pura cabut/colok kabel USB |
| `Q` | Keluar (dengan konfirmasi; robot dikirim ke home). Bisa juga `Ctrl+C` di terminal |

State: **SIAGA/IDLE** (robot di home, menunggu tangan) → **AKTIF/LIVE** (mengikuti tangan; kalau
tangan hilang sebentar, posisi ditahan) → kembali SIAGA setelah `ui.idle_timeout_s` detik tanpa tangan.

## Firmware ESP32 (saat hardware siap)

1. Rangkai sesuai skematik [esp32/wiring.svg](esp32/wiring.svg). Daftar komponen (BOM) dan aturan
   wiring ada di [baseline spec §2](specs/000-baseline/spec.md). Ringkasnya:
   - Base MG996R di GPIO 13, lengan MG996R di GPIO 14, gripper SG90 di GPIO 27, masing-masing lewat
     resistor 330 Ω.
   - Daya servo: adaptor 12 V 5 A → saklar → buck **XL4016** yang diatur ke **5,5 V** (ukur dengan
     multimeter **sebelum** servo dipasang). Kapasitor 1000 µF di output XL4016, 470 µF di dekat
     tiap servo.
   - ESP32 **hanya** diberi daya dari USB laptop. Jangan sambungkan 12 V atau 5,5 V ke VIN/5V ESP32.
     **Satukan GND** ESP32 dengan GND servo.
   - Breadboard hanya untuk ESP32, resistor, dan sinyal. Arus servo lewat terminal blok dan kabel
     18–20 AWG.
2. Build dan upload dengan [Arduino CLI](https://arduino.github.io/arduino-cli/) dari root repo.
   Board (`esp32:esp32:esp32`), core esp32 3.3.12, dan library ESP32Servo 3.2.1 dikunci di
   `esp32/ArmRobot/sketch.yaml`, jadi tidak perlu memasang core atau library secara manual.
   ```bash
   arduino-cli compile esp32/ArmRobot
   arduino-cli upload -p COM5 esp32/ArmRobot
   ```
   Build pertama di laptop baru butuh sekitar 12 menit karena Arduino CLI mengunduh core dan
   toolchain. Build berikutnya sekitar 20 detik.
3. Cek dengan console (dari folder `digital-twin/`):
   ```bash
   .venv\Scripts\python tools\serial_console.py --port COM5
   ```
   Coba `P` → `OK`, `A 90 90 0`, `A 120 60 1`, lalu `H`. Port COM bisa dilihat di Device Manager.
   Console ini juga bisa dijalankan tanpa hardware dengan `--mock`.
4. Kalibrasi (mode asli, bisa dilatih dulu dengan `--mock`):
   ```bash
   .venv\Scripts\python tools\calibrate_servo.py --port COM5
   ```
   Cari `center`, `min`, `max`, dan `sign` untuk base dan lengan, lalu `open` dan `close` untuk
   gripper. Setelah itu ketik `save`, dan hasilnya ditulis ke `config/config.yaml`.
5. Ubah `serial.port` di config (atau pakai `--port`), lalu jalankan `jalankan_asli.bat`.

### Protokol serial

Sesuai [baseline spec §3.3](specs/000-baseline/spec.md), termasuk satu perintah: `G <open> <close>` untuk mengatur sudut buka/tutup
gripper. Aplikasi mengirim perintah ini otomatis saat terhubung, sehingga `config.yaml` tetap jadi
satu-satunya sumber nilai kalibrasi. Setelah menerima `READY` (atau `OK` dari ping), aplikasi
mengirim `S` dan `G`. Kalau kabel dicabut, aplikasi otomatis mencoba menyambung lagi tiap 1 detik.

### Keselamatan

- Sudut di-clamp dua kali: di Python (`servos.*.min/max`) **dan** di firmware (`MIN_DEG`/`MAX_DEG`).
- Kecepatan dibatasi firmware: 3°/tick (≈150°/s), pulang ke home 1°/tick.
- Watchdog firmware: kalau tidak ada perintah `A` selama 1 detik, robot menahan posisi. Setelah
  10 detik, robot pulang pelan ke home.
- Kalau batas di `esp32/ArmRobot/ArmRobot.ino` diubah, ubah juga `FirmwareParams` di
  `digital-twin/app/link.py`. `digital-twin/tests/test_link.py` akan gagal kalau keduanya tidak sama.

## Yang perlu dicek manual di hardware

- [ ] Output XL4016 sudah diatur ke 5,5 V dengan multimeter **sebelum** servo dipasang
- [ ] `A 90 90 0` / `A 120 60 1` / `H` / `P` dari console; servo bergerak halus, tanpa jitter
      dengan sinyal 3,3 V (kalau bergetar: cek daya dan kapasitor dulu, baru pasang 74AHCT125)
- [ ] Kalibrasi pulsa MG996R: pada sudut 20° dan 160°, posisi fisik base/lengan sesuai dan servo
      tidak berdengung menekan ujung
- [ ] Tegangan di konektor servo tidak turun di bawah ~4,6 V saat base dan lengan bergerak bersamaan
- [ ] Tidak ada brown-out (ESP32 reboot) saat 3 servo bergerak bersamaan
- [ ] XL4016 dan adaptor tidak terlalu panas setelah dipakai lama
- [ ] Saat robot pertama dinyalakan, semua servo menuju home tanpa lonjakan yang membuat servo lemas
- [ ] Kecepatan ujung gripper (~39 cm/s untuk `L` 15 cm) terasa aman. Kalau tidak, turunkan
      `serial.speed_deg_per_tick`
- [ ] Ukur `L` dan `H0` robot asli, lalu ganti nilai perkiraan di `config/config.yaml`
- [ ] Arah base dan lengan benar (tangan ke kiri → base ke kiri, tangan naik → lengan naik). Kalau
      terbalik, ubah `sign`
- [ ] Batas min/max aman secara mekanik (tidak menabrak)
- [ ] Gripper menutup saat dicubit, dan tidak berkedip di ambang
- [ ] Cabut USB saat LIVE → robot menahan posisi, lalu pulang ke home setelah 10 detik. Colok lagi →
      aplikasi tersambung otomatis

## Cara mengembangkan (Spec Driven Development)

Setiap perubahan perilaku dimulai dari dokumen spec di [specs/](specs/README.md): diskusi →
spec disetujui → riset + plan → tasks → implementasi dengan tes lebih dulu. Spec sistem saat ini
ada di [specs/000-baseline/spec.md](specs/000-baseline/spec.md). Skill SDD untuk Claude Code ada
di `.claude/skills/`. Untuk memasangnya ulang dari `skills-lock.json`, jalankan
`npx skills experimental_install`.

## Struktur

```
esp32/ArmRobot/       ArmRobot.ino (firmware), sketch.yaml (board + versi core/library)
esp32/wiring.svg      skematik wiring (ESP32, 2× MG996R, SG90, XL4016)
digital-twin/
  app/                main.py, controller.py, config.py, tracker.py, sources.py, filters.py,
                      mapping.py, kinematics.py, servo_map.py, link.py, state.py, web_server.py,
                      ui.py (OpenCV lama)
  app/web/            index.html, css/, js/twin.js (model 3D), js/robot_dims.js (ukuran + tata
                      letak model), js/hud.js, js/main.js, vendor/three, fonts/
  tools/              serial_console.py, calibrate_servo.py
  tests/              unit test (pytest): logika, firmware sim, SerialLink port palsu, server web,
                      kompilasi sketch ESP32 (di-skip kalau arduino-cli tidak ada), dokumen
  tests/js/           tes Node (`node --test`) untuk logika JS murni, juga dijalankan oleh pytest
  package.json        hanya penanda modul ES untuk Node, tanpa dependensi npm
  config/config.yaml
  requirements.txt
specs/                dokumen spec per fitur (spec.md, plan.md, tasks.md) + template
.claude/skills/       skill SDD (spec, planning, TDD, incremental)
jalankan_*.bat        shortcut Windows (menjalankan digital-twin)
```

Menjalankan semua tes (dari `digital-twin/`): `.venv\Scripts\python -m pytest -q`. Tes kompilasi
ESP32 memakan waktu sekitar 2–3 menit. Untuk tes cepat, lewati dengan `-k "not compiles"`.

Status milestone: M1–M6 sudah diimplementasikan dan dites di simulasi, tetapi belum diuji di
hardware. M7 (record & playback) opsional dan belum dikerjakan.
