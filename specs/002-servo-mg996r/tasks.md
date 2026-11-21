# Tasks 002: Servo base dan lengan MG996R

Plan: [plan.md](plan.md) (approved 2026-11-21)
Status: selesai (2026-11-21)

<!-- Tiap task: kecil, punya tes, dan diverifikasi sebelum lanjut ke task berikutnya.
     Tulis tes yang gagal dulu (RED), lalu kode (GREEN), lalu rapikan (REFACTOR).
     Perintah pytest dijalankan dari digital-twin/. -->

- [x] **T1: Pulsa per servo di firmware + `FirmwareParams`**
  - Diterima jika:
    - `ArmRobot.ino`: `SERVO_MIN_US[3] = {500, 500, 500}` dan `SERVO_MAX_US[3] = {2500, 2500, 2400}`
      (base, lengan MG996R; gripper SG90), dan `attach()` memakai nilai per indeks.
    - Komentar "MG90S / SG90" diganti. Konstanta dan perilaku lain tidak berubah.
    - `FirmwareParams` punya `servo_min_us = (500, 500, 500)` dan `servo_max_us = (2500, 2500, 2400)`.
  - Tes (ditulis dulu): `test_firmware_constants_match_python` ditambah
    `arr("SERVO_MIN_US") == p.servo_min_us` dan `arr("SERVO_MAX_US") == p.servo_max_us`. Gagal dulu
    karena konstanta masih skalar.
  - Verifikasi: `.venv\Scripts\python -m pytest -q tests/test_link.py tests/test_esp32_sketch.py`
    (termasuk kompilasi Arduino CLI) hijau.
  - File: `esp32/ArmRobot/ArmRobot.ino`, `digital-twin/app/link.py`, `digital-twin/tests/test_link.py`.

- [x] **T2: Geometri perkiraan MG996R**
  - Diterima jika: `config.yaml` `geometry.L: 15.0`, `H0: 10.0` dengan komentar "perkiraan untuk
    MG996R, ganti dengan hasil ukur", dan default `GeometryCfg` di `config.py` sama.
  - Tes (ditulis dulu): `tests/test_mapping.py::test_default_geometry_matches_config_yaml`:
    `Config().geometry` sama dengan `load_config().geometry`, dan ujung gripper terendah
    (`height_limits(...)[0]`) > 0 cm (tidak menembus meja).
  - Verifikasi: `.venv\Scripts\python -m pytest -q -k "not compiles"` hijau.
  - File: `digital-twin/config/config.yaml`, `digital-twin/app/config.py`, `digital-twin/tests/test_mapping.py`.

- [x] **T3: Modul ukuran dan tata letak robot (`robot_dims.js`) + tes Node**
  - Diterima jika: `digital-twin/app/web/js/robot_dims.js` (tanpa import `three`) berisi:
    - `SERVO.MG996R = {x: 4.07, y: 1.97, z: 4.29}` dan `SERVO.SG90` (cm),
    - `layout(L, H0)` yang mengembalikan kotak `{center, size}` untuk pelat, tiang, servo base,
      turret, dua bracket, servo lengan, dan poros, ditambah angka turunan (tinggi tiang, jarak
      bracket, radius pelat).
  - Tes (ditulis dulu): `digital-twin/tests/js/robot_dims.test.mjs` (`node --test`):
    - ukuran MG996R sesuai spesifikasi toko,
    - servo base muat di dalam tiang,
    - servo lengan muat di antara bracket,
    - poros di tinggi `H0`,
    - tidak ada pasangan kotak yang saling menembus pada `L` 15 / `H0` 10,
    - `layout()` menolak `H0` yang terlalu kecil untuk MG996R (melempar error yang jelas).
  - Tes (ditulis dulu): `digital-twin/tests/test_js.py::test_node_unit_tests` menjalankan
    `node --test tests/js` dan lulus kalau exit code 0. Skip kalau `node` tidak ada.
  - Verifikasi: `node --test tests/js` dan pytest hijau.
  - File: `digital-twin/app/web/js/robot_dims.js`, `digital-twin/tests/js/robot_dims.test.mjs`,
    `digital-twin/tests/test_js.py`.

- [x] **T4: Model 3D memakai `robot_dims.js`**
  - Diterima jika: `twin.js` mengambil ukuran dan posisi tiang, servo base, turret, bracket, servo
    lengan, dan poros dari `layout(L, H0)`. Label servo base dan lengan "MG996R", gripper tetap
    "SG90". Warna, material, LED status, kubah, dan kamera tidak berubah.
  - Tes: tes Node dari T3 (logika ukuran). Tampilan dicek manual.
  - Verifikasi:
    - `jalankan_simulasi.bat --demo --no-browser --web-port 8766`.
    - Model dicek di browser pada 1920×1080 dan 1366×768, di keempat sudut pandang (ISO, operator,
      atas, samping): servo MG996R terlihat, tidak ada bagian yang saling menembus, robot tidak
      keluar bingkai, dan tidak ada error di console.
    - Server tes dihentikan setelahnya.
  - File: `digital-twin/app/web/js/twin.js`.

- [x] **T5: Dokumen, BOM, dan skematik**
  - Diterima jika:
    - `wiring.svg` dipindah dari `specs/002-servo-mg996r/` ke `esp32/wiring.svg`, dan tautan di
      spec 002 diperbarui.
    - Baseline §2: tabel hardware MG996R, rangkaian A+ (PSU 12 V 5 A + saklar + XL4016 → 5,5 V),
      BOM, aturan wiring, dan tautan ke `../../esp32/wiring.svg`.
    - README: bagian firmware/wiring merujuk skematik dan BOM, checklist hardware sesuai spec
      (termasuk kalibrasi pulsa, tegangan ≥ 4,6 V, suhu, getaran 3,3 V, saat dinyalakan, kecepatan
      ~39 cm/s, ukur `L`/`H0`), dan deskripsi model 3D tidak lagi menyebut MG90S.
    - CLAUDE.md: perintah tes JS (`node --test tests/js`) dan catatan bahwa pytest ikut menjalankannya.
  - Tes (ditulis dulu): `test_docs.py`: `MG90S` ditambahkan ke daftar kata yang dilarang, dan
    `esp32/wiring.svg` harus ada dan dirujuk dari README serta baseline.
  - Verifikasi: `.venv\Scripts\python -m pytest -q -k "not compiles"` hijau.
  - File: `esp32/wiring.svg`, `specs/000-baseline/spec.md`, `README.md`, `CLAUDE.md`,
    `specs/002-servo-mg996r/spec.md`, `digital-twin/tests/test_docs.py`.

- [x] **T6: Penutupan**
  - Diterima jika: semua kriteria sukses spec dicentang; status spec `implemented`; baseline §3.4
    (pulsa per servo) dan §3.6 (model MG996R) diperbarui; indeks `specs/README.md` diperbarui.
    Commit hanya kalau diminta pemilik proyek.
  - Tes: seluruh suite sekali, termasuk kompilasi Arduino CLI dan tes Node.
  - Verifikasi: `.venv\Scripts\python -m pytest -q` hijau.
  - File: `specs/002-servo-mg996r/spec.md`, `specs/000-baseline/spec.md`, `specs/README.md`.

## Hasil
- 65 tes lulus: 61 lama (dengan `test_link`, `test_web` disesuaikan), +1 geometri, +1 pytest→Node,
  +2 skematik di `test_docs`. Tes Node: 8.
- Tambahan di luar rencana: `digital-twin/package.json` (penanda modul ES, tanpa dependensi) dan
  pelat pergelangan di model 3D yang menyatukan kedua pelat lengan yang kini lebih lebar.
- `test_web.py::test_mjpeg_stream` kadang timeout (race lama, dicatat di spec "Di luar cakupan").

## Perlu dicek manual di hardware (setelah T6)
Sesuai bagian "Perlu dicek di hardware" di [plan.md](plan.md): kalibrasi pulsa, tegangan XL4016
diatur sebelum servo dipasang, tegangan di konektor servo ≥ ~4,6 V saat bergerak bersamaan, suhu
XL4016/PSU, getaran pada sinyal 3,3 V, perilaku saat dinyalakan, kecepatan ujung gripper, dan
pengukuran `L`/`H0` asli.
