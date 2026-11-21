# Plan 002: Servo base dan lengan MG996R

Spec: [spec.md](spec.md) (approved 2026-11-21)
Status: approved (2026-11-21)

## Riset

**Kode yang terdampak**
- `esp32/ArmRobot/ArmRobot.ino:39-40`: `SERVO_MIN_US = 500`, `SERVO_MAX_US = 2400`, satu nilai untuk
  ketiga servo. Dipakai di `:180` `servos[i].attach(PINS[i], SERVO_MIN_US, SERVO_MAX_US)`.
- `digital-twin/app/link.py:23-34` `FirmwareParams`: belum punya field pulsa.
- `digital-twin/tests/test_link.py` `test_firmware_constants_match_python`: mem-parse konstanta
  `.ino` dengan regex (`num()` untuk skalar, `arr()` untuk array `[3]`). Array pulsa baru bisa
  diparse dengan `arr()` yang sudah ada.
- `digital-twin/config/config.yaml:19-21` `geometry.L/H0` dan `digital-twin/app/config.py:36-38`
  default dataclass `GeometryCfg(L=10.0, H0=6.0)`.
  - `tests/test_mapping.py:75` membaca `config.yaml` asli (`load_config()`), dan tesnya relatif
    terhadap `L`/`H0` yang dibaca, jadi tetap valid.
  - `tests/test_kinematics.py:7` memakai `L, H0 = 10.0, 6.0` sendiri (tes matematika murni), tidak
    perlu diubah.
- `digital-twin/app/web/js/twin.js`:
  - `:221` `columnH = clamp(H0 - 3.2, 1.6, 3.0)`: tiang pedestal maksimal 3 cm, padahal servo
    base MG996R tingginya 4,29 cm dan seharusnya tersembunyi di dalam tiang.
  - `:228-231` jendela servo base berlabel "MG90S".
  - `:253-258` bracket U di `z = ±1,62` (jarak dalam sekitar 2,9 cm). MG996R yang dipasang
    menyamping (poros sejajar sumbu z) tebalnya 4,29 cm, jadi **tidak muat** di antara bracket.
  - `:260-266` servo lengan `rbox(2.3, 2.2, 1.24)` = ukuran MG90S, berlabel "MG90S".
  - `:308-315` gripper SG90: tidak berubah.
  - `:420-428` `views()`: posisi kamera dihitung dari `L`/`H0`, jadi ikut menyesuaikan.
  - Ukuran komponen tertulis langsung di kode (angka "ajaib"). Tidak ada modul data yang bisa dites.
- Teks "MG90S" juga ada di `README.md:57` dan `specs/000-baseline/spec.md:26-27`.
- `digital-twin/tests/test_docs.py`: daftar `STALE` bisa diperluas dengan `MG90S`.

**Library ESP32Servo 3.2.1** (dibaca dari sumbernya di cache Arduino CLI):
- `attach(pin, min, max)` memotong `min` ke ≥ `MIN_PULSE_WIDTH = 500` dan `max` ke
  ≤ `MAX_PULSE_WIDTH = 2500` (`ESP32Servo.cpp:126-129`). Jadi 500–2500 µs adalah rentang terlebar
  yang diizinkan library.
- `write(derajat)` memetakan 0–180° secara linear ke `min..max` (`ESP32Servo.cpp:152-165`).
- Default library 544–2400 µs (`ESP32Servo.h:89-90`).

**MG996R** (spesifikasi toko, spec Asumsi 5): rentang pulsa tidak dicantumkan. Nilai yang umum dipakai
untuk MG996R 180° adalah 500–2500 µs (0°–180°). Rentang ini aman untuk robot ini karena sudut
servo tidak pernah mencapai ujung 0°/180°: firmware membatasi base 20–160° dan lengan 30–160°
(`MIN_DEG`/`MAX_DEG`), sehingga pulsa ekstrem yang bisa menekan servo ke batas mekaniknya tidak
pernah terkirim. Dead band 5 µs ≈ 0,5° pada rentang ini.

**Perkiraan geometri dengan MG996R** (badan robot belum ada, spec 2a/i):
- Susunan vertikal model: pelat dasar 0,8 + tiang yang menampung servo base tegak (4,29 + celah
  ≈ 4,7) + turret 0,6 + ruang dari turret ke poros lengan (setengah tebal servo lengan 1,97 / 2 +
  celah + ruang ayun lengan) ≈ 2,5 → **sekitar 8,6 cm**. Dibulatkan ke **`H0` = 10 cm** supaya
  rahang gripper tidak menyentuh turret saat lengan di `pitch_range` terbawah (−30°).
- **`L` = 15 cm**: lengan dari poros MG996R ke tengah gripper SG90.
- Cek jangkauan: ujung terendah = `H0 + L·sin(−30°)` = 10 − 7,5 = **2,5 cm di atas meja** (> 0).
- Kecepatan ujung gripper pada 150°/s: 150 × π/180 × 15 ≈ **39 cm/s** (sebelumnya 26 cm/s pada
  `L` = 10). Dicatat di checklist hardware (spec 4a).

**Node.js** v24.14.0 terpasang. `node --test` bisa menjalankan modul ES murni tanpa paket npm.
`twin.js` mengimpor `three`, sehingga tidak bisa langsung dites di Node. Karena itu ukuran dan tata
letak dipisah ke modul murni tanpa import `three`.

**Alternatif yang dipertimbangkan**
| Opsi | Keputusan |
| --- | --- |
| Pulsa MG996R 544–2400 (default library) | Ditolak: kurang dari 180° untuk MG996R, sudut fisik tidak cocok dengan perintah |
| Pulsa MG996R 1000–2000 µs (standar RC) | Ditolak: biasanya hanya sekitar 90° gerak, padahal robot butuh 20–160° |
| Pulsa MG996R 500–2500 µs | **Dipakai**, batas terlebar library, dikalibrasi di hardware |
| Pulsa diatur lewat `config.yaml` + perintah serial baru | Ditolak: mengubah protokol (di luar cakupan), dan ESP32 harus aman tanpa laptop |
| Ukuran model 3D tetap angka di `twin.js`, dicek manual saja | Ditolak: tidak ada tes. Dipakai modul data murni + `node --test` |
| Tes JS dijalankan terpisah dengan `node --test` | Ditolak sebagai satu-satunya cara: mudah terlupa. Dipakai pytest yang memanggil `node --test` (skip kalau Node tidak ada), jadi tetap satu perintah `pytest` |
| Ganti default `GeometryCfg` di `config.py` juga | **Dipakai**: default dataclass dan `config.yaml` disamakan supaya `Config()` di tes mencerminkan robot MG996R |

## Pendekatan
1. **Firmware: pulsa per servo.** Ganti `SERVO_MIN_US`/`SERVO_MAX_US` skalar menjadi array
   `SERVO_MIN_US[3] = {500, 500, 500}` dan `SERVO_MAX_US[3] = {2500, 2500, 2400}`
   (base, lengan MG996R; gripper SG90 tetap 500–2400). `attach()` memakai nilai per indeks.
   Konstanta lain tidak berubah.
2. **Sinkron simulasi.** Tambah `servo_min_us` dan `servo_max_us` ke `FirmwareParams`, lalu
   perluas `test_firmware_constants_match_python`. `VirtualESP32` tidak memodelkan pulsa
   (hanya derajat), jadi perilakunya tidak berubah.
3. **Geometri.** `config.yaml` dan `GeometryCfg`: `L` 15.0, `H0` 10.0, dengan komentar
   "perkiraan untuk MG996R, ganti dengan hasil ukur".
4. **Model 3D.**
   - Modul baru `digital-twin/app/web/js/robot_dims.js` (tanpa import `three`):
     - konstanta ukuran servo dalam cm: `MG996R = {x: 4.07, y: 1.97, z: 4.29}` dan `SG90`,
     - fungsi `layout(L, H0)` yang mengembalikan kotak (posisi + ukuran) bagian statis: tiang,
       servo base, turret, bracket, servo lengan, poros.
   - `twin.js` memakai `layout()` untuk ukuran dan posisi, dan label diganti "MG996R". Tiang
     pedestal setinggi servo base, dan bracket dilebarkan agar servo lengan muat.
   - Tampilan lain (warna, material, LED status, kubah, kamera) tidak berubah.
5. **Tes JS.**
   - `digital-twin/tests/js/robot_dims.test.mjs` (`node --test`): ukuran MG996R/SG90 sesuai
     spesifikasi, servo base muat di dalam tiang, servo lengan muat di antara bracket, poros di
     tinggi `H0`, dan tidak ada kotak yang saling menembus pada `L`/`H0` default.
   - `digital-twin/tests/test_js.py`: menjalankan `node --test tests/js` dari pytest (skip kalau
     `node` tidak ada).
6. **Dokumen.**
   - Baseline §2: tabel hardware MG996R, rangkaian A+, PSU 12 V 5 A + XL4016 → 5,5 V, BOM dari
     spec, dan skematik (`git mv` `wiring.svg` ke `esp32/wiring.svg`, lalu dirujuk dari
     baseline dan README).
   - README: bagian wiring dan checklist hardware sesuai spec.
   - CLAUDE.md: perintah tes JS dan cara tes JS lewat pytest.
   - `test_docs.py`: `MG90S` ditambahkan ke daftar kata yang dilarang.
7. **Penutupan:** status `implemented`, gabungkan ke baseline (§2, §3.4, §3.6), perbarui indeks.

## Urutan & dependensi
- T1 firmware + `FirmwareParams` (tes konstanta dulu) → T2 geometri config.
- T3 modul `robot_dims.js` + tes Node → T4 `twin.js` memakai modul + cek browser.
- T5 dokumen + `test_docs` → T6 penutupan.
- T1–T2 dan T3–T4 tidak saling bergantung, tetapi dikerjakan berurutan (satu task per langkah).

## Risiko
| Risiko | Mitigasi |
| --- | --- |
| Pulsa 500–2500 tidak cocok dengan MG996R tertentu (servo menabrak ujung) | Sudut selalu di-clamp 20–160° / 30–160°, sehingga ujung pulsa tidak pernah dikirim. Dikalibrasi di hardware |
| Model 3D yang ditata ulang terlihat berbeda dari sebelumnya | Hanya ukuran dan posisi servo/tiang/bracket yang berubah. Dicek di browser 1920×1080 dan 1366×768 |
| Robot lebih besar sehingga keluar dari bingkai kamera 3D | `views()` sudah dihitung dari `L`/`H0`. Dicek di keempat sudut pandang |
| Pelat dasar (radius tetap 4,4 cm) terlihat terlalu kecil untuk robot yang lebih besar | Radius pelat ikut dihitung dari ukuran MG996R di `layout()` |
| Node tidak ada di laptop lain | Tes JS di-skip (bukan gagal), sama seperti tes Arduino CLI |
| Mengubah `GeometryCfg` mengubah hasil tes lama | `test_kinematics` memakai `L`/`H0` sendiri. Tes lain relatif terhadap config. Dibuktikan dengan pytest hijau di T2 |

## Checkpoint verifikasi
- Setelah T1: tes konstanta lulus, `arduino-cli compile esp32/ArmRobot` berhasil.
- Setelah T2: seluruh pytest hijau dengan `L` 15 / `H0` 10.
- Setelah T3: `node --test tests/js` hijau, dan pytest memanggilnya.
- Setelah T4: `--demo` di port 8766, model 3D dicek di empat sudut pandang dan dua resolusi.
- Setelah T5: `test_docs` hijau (tanpa `MG90S`).

## Perlu dicek di hardware
- Kalibrasi pulsa: pada perintah 20° dan 160°, servo base/lengan berada di sudut fisik yang sesuai
  dan tidak berdengung menekan ujung.
- Tegangan output XL4016 diatur ke 5,5 V **sebelum** servo dipasang.
- Tegangan di konektor servo tidak turun di bawah ~4,6 V saat base dan lengan bergerak bersamaan.
- XL4016 dan PSU tidak terlalu panas setelah pemakaian lama.
- Servo tidak bergetar dengan sinyal 3,3 V (kalau bergetar: cek daya dulu, baru 74AHCT125).
- Perilaku saat robot pertama dinyalakan (semua servo menuju home).
- Kecepatan ujung gripper ~39 cm/s terasa aman. Kalau tidak, turunkan `serial.speed_deg_per_tick`.
- Ukur `L`/`H0` robot asli, lalu ganti di `config.yaml`.
