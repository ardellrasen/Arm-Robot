# Spec 002: Servo base dan lengan MG996R — V1

Status: implemented (2026-11-21)
Tanggal: 2026-11-21
Modul: `servo-mg996r` ([CAPABILITY-MAP](../CAPABILITY-MAP.md))
Mengubah: [000-baseline](../000-baseline/spec.md) §2 (hardware, daya, geometri), §3.4 (pulsa servo
di firmware), §3.6 (model 3D di UI).

## Tujuan
Hardware robot berubah: servo **base dan lengan diganti dari MG90S ke MG996R**, sedangkan gripper
tetap SG90. Firmware, digital twin, dan dokumen harus menggambarkan hardware yang baru, supaya:
- firmware yang nanti di-upload langsung memberi pulsa yang benar untuk tiap jenis servo,
- model 3D di twin terlihat seperti robot yang akan dibangun (ukuran MG996R jauh lebih besar),
- orang yang merakit tahu kebutuhan daya yang aman untuk dua MG996R + satu SG90.

Pengguna: pengembang (firmware dan twin), perakit hardware, dan pengunjung pameran (model 3D).

## Asumsi yang perlu dikonfirmasi
1. Pin GPIO tidak berubah: base 13, lengan 14, gripper 27 (dikonfirmasi).
2. MG996R yang dipakai adalah versi **posisi 180°** (dikonfirmasi pemilik proyek, bukan versi
   360° continuous).
3. Batas sudut aman `MIN_DEG`/`MAX_DEG` dan `servos.*.min/max` **tidak** diubah di spec ini.
   Rentang aman secara mekanik baru bisa ditentukan setelah robot dirakit (sudah tercatat di
   baseline §7).
4. Protokol serial tidak berubah.
5. Spesifikasi MG996R yang dipakai (dari toko, 2026-11-21): 55 g; 40,7 × 19,7 × 42,9 mm; stall
   torque 9,4 kgf·cm (4,8 V) / 11 kgf·cm (6 V); maks 180°; kecepatan 0,17 s/60° (4,8 V) /
   0,14 s/60° (6 V); tegangan kerja 5–7,2 V; arus jalan 500–900 mA (6 V); stall 2,5 A (6 V);
   dead band 5 µs; suhu 0–55 °C. Rentang lebar pulsa **tidak** dicantumkan toko, jadi ditentukan di
   riset dan dikalibrasi di hardware.

## Perilaku sekarang
- Firmware memakai satu rentang pulsa untuk ketiga servo: `SERVO_MIN_US = 500`,
  `SERVO_MAX_US = 2400` (`esp32/ArmRobot/ArmRobot.ino:39-40`, komentar "MG90S / SG90").
- Baseline §2: base dan lengan MG90S, PSU 5 V ≥ 2 A.
- `config.yaml`: `geometry.L = 10.0`, `H0 = 6.0` (placeholder untuk ukuran MG90S).
- Model 3D (`digital-twin/app/web/js/twin.js:221-266`): bodi servo base dan lengan berukuran MG90S
  dengan label "MG90S".

## Perilaku baru / kebutuhan
1. **Pulsa per servo di firmware.** Rentang pulsa (min/max µs) didefinisikan per servo
   `{base, lengan, gripper}`, bukan satu nilai untuk semua.
   - Base dan lengan: nilai default MG996R dari datasheet (angka pastinya ditentukan di riset).
   - Gripper: tetap 500–2400 µs (SG90, tidak berubah).
   - Nilai ini default dan **dikalibrasi ulang di hardware** nanti.
2. **Firmware ↔ simulasi tetap sinkron.** Rentang pulsa baru ikut dicerminkan di `FirmwareParams`
   (`digital-twin/app/link.py`) dan dijaga oleh `test_firmware_constants_match_python`.
3. **Geometri sementara.** `geometry.L` dan `H0` di `config.yaml` diganti dengan **perkiraan** dari
   ukuran MG996R (sekitar `H0` 10–12 cm, `L` sekitar 15 cm; angka final dari riset). Komentar di
   config menyebutkan bahwa nilai ini perkiraan dan harus diganti dengan hasil ukur.
4. **Model 3D.** Bodi servo base dan lengan di twin memakai ukuran dan label MG996R (sekitar
   41 × 20 × 43 mm). Gripper tetap SG90. Model tetap dibangun prosedural dari `L`/`H0`, dan tidak
   boleh ada bagian yang saling menembus pada nilai `L`/`H0` default.
5. **Daya dan wiring (konfigurasi A+).** Baseline §2 dan README menuliskan rangkaian berikut
   sebagai rekomendasi untuk perakit:
   - **PSU 12 V 5 A → buck converter XL4016 (8 A, dengan heatsink) → 5,5 V** untuk ketiga servo.
     Tegangan output diatur dan diukur dengan multimeter **sebelum** servo dipasang.
     5,5 V dipilih karena di dalam rentang kerja MG996R (5–7,2 V) dan masih di bawah batas SG90 (6 V).
   - **ESP32 hanya diberi daya dari USB laptop.** 12 V dan output buck tidak disambungkan ke VIN/5V
     ESP32. GND PSU, output buck, servo, dan ESP32 disatukan.
   - Mengikuti rangkaian anti-jitter Maker 101 (Instructables "One and Multiple Servo Motor Control
     With ESP32"): kapasitor 470 µF di dekat konektor tiap servo, resistor seri 220–330 Ω di tiap
     kabel sinyal (GPIO ke servo), ditambah kapasitor 1000 µF di output buck.
   - Sinyal 3,3 V dari ESP32 langsung ke servo, **tanpa level shifter**. 74AHCT125 hanya cadangan
     kalau servo tetap bergetar padahal daya sudah benar.
   - Perkiraan arus servo: normal 1–2 A, puncak terburuk ≈ 5,7 A (2 × 2,5 A stall MG996R + SG90).
     Arus dari PSU 12 V pada puncak itu ≈ 3 A, jadi PSU 12 V 5 A cukup; batasnya ada di buck converter.
6. **Kecepatan tetap** 3°/tick (≈150°/s). Spec mencatat bahwa kecepatan ujung gripper = 150°/s × `L`,
   sehingga batas ini harus dicek ulang setelah `L` diukur (bisa diubah lewat
   `serial.speed_deg_per_tick` tanpa upload ulang firmware).
7. Dokumen (baseline §2, README, CLAUDE.md) tidak lagi menyebut MG90S untuk base/lengan.
8. **Daftar komponen dan skematik** (bagian di bawah) ikut masuk ke baseline §2 dan README saat
   penutupan. Skematik dipindah dari folder spec ini ke **`esp32/wiring.svg`** (di sebelah kode ESP32,
   di luar folder sketch), lalu tautan di spec ini ikut diperbarui.

## Daftar komponen (BOM)

| # | Komponen | Spesifikasi | Jumlah | Catatan |
| --- | --- | --- | --- | --- |
| 1 | ESP32 DevKit V1 | ESP32-WROOM-32 | 1 | Daya dari USB saja |
| 2 | Kabel USB data | Sesuai port DevKit (micro-USB / USB-C) | 1 | Bukan kabel khusus charging |
| 3 | Servo MG996R | Versi 180° | 2 | Base (GPIO 13) dan lengan (GPIO 14) |
| 4 | Servo SG90 | 180° | 1 | Gripper (GPIO 27) |
| 5 | Adaptor PSU | 12 V DC, 5 A (60 W), jack 5,5 × 2,1 mm | 1 | |
| 6 | Jack DC female | 5,5 × 2,1 mm, terminal sekrup | 1 | Input adaptor |
| 7 | Saklar daya | ≥ 5 A, di jalur +12 V sebelum XL4016 | 1 | Mematikan servo tanpa mencabut adaptor |
| 8 | Buck converter | XL4016, 8 A, dengan heatsink | 1 | Output diatur 5,5 V sebelum servo dipasang. Bukan XL6009 (boost) |
| 9 | Kapasitor elektrolit | 1000 µF, ≥ 16 V | 1 | Di output XL4016 |
| 10 | Kapasitor elektrolit | 470 µF, ≥ 16 V | 3 | Satu di dekat konektor tiap servo |
| 11 | Resistor | 330 Ω, ¼ W | 3 | Seri di tiap kabel sinyal |
| 12 | Terminal blok sekrup | 2 pin, 5 mm (atau konektor tuas) | 3–4 | Rel daya servo +5,5 V dan GND |
| 13 | Header pin male | 3 pin, 2,54 mm | 3 | Colokan servo |
| 14 | Kabel daya | 18–20 AWG, merah dan hitam | ± 1 m | Jalur 5,5 V dan GND servo |
| 15 | Kabel jumper | 22–26 AWG | secukupnya | Sinyal dan GND ESP32 |
| 16 | Breadboard | 830 titik | 1 | **Hanya untuk ESP32, resistor, dan sinyal** |
| — | 74AHCT125N (DIP-14) | Level shifter | 0 (cadangan) | Dibeli hanya kalau servo bergetar walaupun daya sudah benar |
| Alat | Multimeter | — | 1 | Mengatur dan mengukur tegangan XL4016 |

Tidak dipakai (berbeda dari video Maker 101): kapasitor 100 µF untuk daya ESP32 lewat VIN, dioda
SB560, dan regulator 7805, karena ESP32 diberi daya dari USB. Sekring tidak dipasang (keputusan
pemilik proyek).

## Skematik

![Skematik wiring](../../esp32/wiring.svg)

Aturan wiring:
- Breadboard dipakai untuk tahap awal, tetapi **arus servo tidak lewat breadboard**. Rel
  breadboard umumnya hanya kuat sekitar 1–2 A, sedangkan puncak arus servo sekitar 5,7 A. Jalur
  +5,5 V dan GND servo memakai terminal blok dan kabel 18–20 AWG langsung dari XL4016 ke servo.
- GND ESP32 disambungkan ke rel GND servo dengan satu kabel (common ground).
- Kaki + kapasitor elektrolit ke +5,5 V. Kapasitor 470 µF dipasang sedekat mungkin dengan konektor
  servo.
- Tidak ada sambungan 12 V atau +5,5 V ke pin VIN / 5V ESP32.

## Kriteria sukses
- [x] Firmware punya rentang pulsa per servo; base dan lengan memakai nilai MG996R, gripper tetap
      500–2400 µs.
- [x] `test_firmware_constants_match_python` juga memeriksa rentang pulsa per servo, dan lulus.
- [x] `arduino-cli compile esp32/ArmRobot` berhasil (`test_esp32_sketch_compiles`).
- [x] `config.yaml` berisi `L`/`H0` perkiraan untuk MG996R, dan semua tes lama tetap lulus.
- [x] Model 3D menampilkan servo MG996R (ukuran dan label) tanpa bagian yang saling menembus,
      dicek di browser pada 1920×1080 dan 1366×768.
- [x] Baseline §2 dan README berisi rangkaian daya A+ (PSU 12 V 5 A + XL4016 ke 5,5 V, kapasitor,
      resistor seri, ESP32 dari USB), dan tidak ada lagi "MG90S" untuk base/lengan di dokumen
      maupun di UI.
- [x] BOM ada di baseline §2, skematik ada di `esp32/wiring.svg`, dan keduanya dirujuk dari baseline
      §2 dan README tanpa tautan mati.
- [x] Checklist hardware di README berisi: tegangan output buck diukur sebelum servo dipasang;
      tegangan di konektor servo tidak turun di bawah ~4,6 V saat base dan lengan bergerak
      bersamaan; buck dan PSU tidak terlalu panas setelah pemakaian lama; servo tidak bergetar
      dengan sinyal 3,3 V; perilaku saat robot pertama dinyalakan (semua servo menuju home).
- [x] **Tidak berubah:** protokol serial, batas sudut, watchdog, kecepatan default, pin GPIO
      (kecuali dijawab lain), perilaku gripper.

## Strategi tes
- pytest: perluas `test_firmware_constants_match_python` dengan rentang pulsa per servo (ditulis
  dulu, gagal, lalu firmware dan `FirmwareParams` diubah).
- pytest: tes kompilasi Arduino CLI yang sudah ada.
- pytest: tes dokumen yang sudah ada diperluas agar menolak "MG90S" di README dan baseline.
- Tes JS (`node --test`): kalau ukuran servo dipisah menjadi modul data murni, tes bahwa model tidak
  saling menembus pada `L`/`H0` default (dirinci di plan).
- Manual: simulasi `--demo` dan model 3D dicek di browser pada dua resolusi.
- Hardware (nanti): kalibrasi pulsa MG996R dan ukur arus saat dua MG996R bergerak bersamaan.

## Batasan
- Selalu: clamp dua kali, firmware ↔ `FirmwareParams` sinkron, parameter fisik lewat `config.yaml`.
- Tanya dulu: mengubah batas sudut, pin, kecepatan default, atau protokol.
- Jangan pernah: menambah servo/sendi, memakai MG996R 360°.

## Di luar cakupan (ditunda)
- Nilai `L`/`H0` final: diukur setelah badan robot dibuat, lalu cukup diganti di `config.yaml`.
- Penyetelan kecepatan untuk `L` final: dicek di hardware.
- Pemilihan merek/model PSU dan buck converter: spec hanya memberi tipe dan kebutuhan minimum.
- Rentang sudut aman secara mekanik.
- `tests/test_web.py::test_mjpeg_stream` kadang timeout (race lama di `web_server.py`: klien MJPEG
  baru dihitung setelah header terkirim, sehingga frame pertama bisa terlewat). Tidak terkait
  spec ini; kandidat perbaikan lewat spec sendiri.
- Menyalakan servo bergantian saat boot untuk mengurangi lonjakan arus: hanya dikerjakan (lewat
  spec sendiri) kalau uji hardware menunjukkan masalah.

## Pertanyaan terbuka
- (tidak ada)

## Catatan diskusi
- 2026-11-14: base dan lengan jadi MG996R, gripper tetap SG90. PSU belum ditentukan. `L`/`H0`
  akan diukur. Spec ini dikerjakan sesudah 001 dan sebelum SIL.
- 2026-11-21: 1a (spec memberi kebutuhan minimum PSU), 2a (badan robot belum ada, `L`/`H0`
  diganti lewat config setelah diukur), (i) nilai sementara diperkirakan dari ukuran MG996R,
  3c (default datasheet + pulsa per servo, dikalibrasi di hardware), 4a (tetap 150°/s, dicek ulang
  setelah `L` diukur), 5a (model 3D memakai ukuran dan label MG996R), 6: servo versi 180°.
- 2026-11-21: ESP32 tetap dipakai (Raspberry Pi 4 dan Arduino Uno dipertimbangkan, lihat folder
  `pertimbangan/`). Daya: PSU 12 V 5 A + buck converter XL, sisanya mengikuti rangkaian video
  Maker 101 (konfigurasi A+, tanpa level shifter). Spesifikasi MG996R dari toko dicatat di Asumsi 5.
- 2026-11-21: pin tetap 13/14/27, buck converter XL4016. Spec **disetujui** pemilik proyek.
- 2026-11-21: revisi setelah approval: ditambah BOM dan skematik `wiring.svg`. Saklar daya dipakai,
  sekring tidak. Tahap awal memakai breadboard, tetapi arus servo lewat terminal blok, bukan rel
  breadboard.
- 2026-11-21: lokasi akhir skematik: `esp32/wiring.svg`.
- 2026-11-21: spec (dengan BOM dan skematik) dan plan **disetujui ulang** pemilik proyek.
- 2026-11-21: T1–T6 selesai. 65 tes lulus (termasuk kompilasi ESP32 dan 8 tes Node). Model 3D
  dicek di empat sudut pandang pada 1920×1080 dan 1366×768. `digital-twin/package.json` ditambah
  sebagai penanda modul ES (tanpa dependensi), karena `C:\Users\Lenovo\package.json` yang tidak
  valid membuat Node gagal memuat modul `.js`.
