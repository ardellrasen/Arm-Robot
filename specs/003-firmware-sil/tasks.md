# Tasks 003: Firmware ESP32 asli di laptop (SIL)

Plan: [plan.md](plan.md) (approved 2026-11-22)
Status: selesai (2026-11-22)

<!-- Tiap task: kecil, punya tes, dan diverifikasi sebelum lanjut ke task berikutnya.
     Tulis tes yang gagal dulu (RED), lalu kode (GREEN), lalu rapikan (REFACTOR).
     Perintah pytest dijalankan dari digital-twin/. -->

- [x] **T1: Pasang compiler g++ (WinLibs)**
  - Diterima jika: `winget install BrechtSanders.WinLibs.POSIX.UCRT` berhasil **setelah pemilik
    proyek menyetujui pemasangan**, dan `g++ --version` jalan (dari PATH, atau dari folder paket
    WinGet kalau PATH tidak diperbarui). Lokasi `g++.exe` dicatat di spec.
  - Tes: belum ada kode. Verifikasi manual `g++ --version` dan kompilasi program C++ "halo" kecil di
    folder sementara.
  - File: tidak ada (instalasi di laptop).

- [x] **T2: Lapisan Arduino tiruan + build otomatis**
  - Diterima jika:
    - `digital-twin/sil/include/Arduino.h`, `digital-twin/sil/include/ESP32Servo.h`, dan
      `digital-twin/sil/sil_main.cpp` (`#include` `ArmRobot.ino` asli; `setup()` lalu `loop()`).
    - `digital-twin/app/sil.py`: `find_gxx()` dan `build_sil(force=False)` ke
      `digital-twin/build/sil/arm_robot_sil.exe`, dengan stempel sumber + flag supaya build ulang hanya
      kalau ada perubahan.
    - `build/` masuk `.gitignore`.
  - Tes (ditulis dulu): `tests/test_sil_build.py`
    - `test_build_creates_exe` (build dari nol ke folder sementara),
    - `test_second_build_is_skipped` (tanpa perubahan, tidak dikompilasi ulang),
    - `test_rebuild_when_source_changes` (stempel berubah → build ulang),
    - `test_firmware_not_modified` (hash `ArmRobot.ino` sama dengan yang tercatat di tes),
    - semua di-skip kalau `find_gxx()` tidak menemukan g++.
  - Verifikasi: `.venv\Scripts\python -m pytest -q tests/test_sil_build.py`.
  - File: `digital-twin/sil/**`, `digital-twin/app/sil.py`, `digital-twin/tests/test_sil_build.py`,
    `.gitignore`.

- [x] **T3: Jam manual, laporan posisi, dan tes skenario firmware asli**
  - Diterima jika:
    - `--clock manual`: baris `#ADV <ms>` memajukan waktu dan menjalankan `loop()` tiap 1 ms; baris
      lain diteruskan ke `Serial`; `delay()` memajukan jam simulasi.
    - `--clock real` (default): `millis()` waktu nyata, thread pembaca stdin, tidur 1 ms per putaran.
    - stderr: `POS <ms> <base> <lengan> <grip>` setiap kali sudut berubah (dan sekali setelah
      `setup()`).
    - Helper Python `run_sil_script(lines) -> (stdout_lines, pos_events)` di `app/sil.py`.
  - Tes (ditulis dulu): `tests/test_sil_firmware.py` (jam manual)
    - boot → `READY`, posisi awal home (90, 90, 20),
    - `P` → `OK`,
    - rate limit: `A 150 90 0` → base naik 3° per 20 ms,
    - watchdog: tanpa `A` > 1 s → tahan; > 10 s → pulang 1°/tick ke home,
    - baris rusak (`A 1 2`, `X`, `A a b c`) → `ERR`, baris > 63 karakter → `ERR baris terlalu panjang`,
    - clamp: `A 0 0 0` → base 20, lengan 30,
    - `S 5` → `OK` dan langkah 5°/tick; `S 0` → `ERR`; `G 10 70` → `OK`,
    - waving 2 Hz selama 10 s (target base bolak-balik 60↔120, `A` tiap 33 ms): tanpa `ERR`, watchdog
      tidak aktif, dan posisi selalu dalam rentang serta bergerak bolak-balik.
  - Verifikasi: `.venv\Scripts\python -m pytest -q tests/test_sil_firmware.py` (cepat, < 10 s).
  - File: `digital-twin/sil/sil_main.cpp`, `digital-twin/sil/include/*.h`, `digital-twin/app/sil.py`,
    `digital-twin/tests/test_sil_firmware.py`.

- [x] **T4: Tes pembanding SIL vs `VirtualESP32` + perbaikan tiruan**
  - Diterima jika: skenario yang sama (boot, rate limit, watchdog, ERR, baris panjang, `S`/`G`,
    waving) menghasilkan balasan dan posisi yang **sama** di SIL dan `VirtualESP32` pada setiap tick.
    Perbedaan diperbaiki di `VirtualESP32` (firmware acuan) dan dicatat di spec.
  - Tes (ditulis dulu): `tests/test_sil_vs_virtual.py`, satu tes per skenario. Diharapkan gagal dulu
    (perbedaan pesan ERR, baris panjang, waktu tick).
  - Verifikasi: tes pembanding hijau, dan semua tes lama (`test_link.py`, `test_serial_link.py`,
    `test_web.py`, dst.) tetap hijau.
  - File: `digital-twin/app/link.py`, `digital-twin/tests/test_sil_vs_virtual.py`,
    `specs/003-firmware-sil/spec.md`.

- [x] **T5: `SilLink`, `--mode sil`, dan `jalankan_sil.bat`**
  - Diterima jika:
    - `SilLink(LinkBase)` menjalankan exe (`--clock real`), membaca stdout (balasan) dan stderr
      (`POS`), siap setelah `READY` (`S`/`G` lewat alur `LinkBase`), `estimated_position()` dari
      `POS`, status jelas kalau proses berhenti, dan `close()` mematikan proses.
    - `--mode sil` di `main.py` dan `make_link()`. Tanpa g++: keluar dengan pesan dan langkah pasang.
    - `jalankan_sil.bat` di root (CRLF, `cd /d "%~dp0digital-twin"`, `--mode sil %*`).
  - Tes (ditulis dulu):
    - `tests/test_sil_link.py`: READY → `S`/`G` terkirim → `A` → posisi `POS` mengikuti; `close()`
      menghentikan proses; tanpa g++ di-skip.
    - `tests/test_launchers.py`: ditambah `jalankan_sil.bat`.
    - `tests/test_main.py` (atau tes yang ada): `--mode sil` diterima argparse; tanpa g++ → pesan jelas.
  - Verifikasi:
    - pytest hijau.
    - `jalankan_sil.bat --demo --no-browser --web-port 8766`: model 3D bergerak dari laporan firmware,
      log menampilkan READY/OK dari firmware, dicek di browser 1920×1080 dan 1366×768, tanpa error
      console. Server tes dihentikan dan proses SIL ikut berhenti.
  - File: `digital-twin/app/link.py`, `digital-twin/app/main.py`, `jalankan_sil.bat`,
    `digital-twin/tests/test_sil_link.py`, `digital-twin/tests/test_launchers.py`.

- [x] **T6: Dokumen dan penutupan**
  - Diterima jika:
    - README: cara pasang g++, mode SIL dan `jalankan_sil.bat`, struktur folder (`sil/`, `build/`).
    - CLAUDE.md: perintah SIL, arsitektur (link `SilLink`), aturan firmware ↔ SIL.
    - SYSTEM_OVERVIEW.md dan `sil-explanation.md`: status "sudah ada" untuk bagian SIL.
    - Baseline §3.5 (mode `sil`) dan §5 (tes SIL); indeks `specs/README.md`; semua kriteria sukses
      dicentang; status spec `implemented`.
  - Tes: `test_docs.py` (tautan dan kata lama) + seluruh suite sekali.
  - Verifikasi: `.venv\Scripts\python -m pytest -q` hijau (termasuk kompilasi ESP32, Node, dan SIL).
    Commit hanya kalau diminta pemilik proyek.
  - File: `README.md`, `CLAUDE.md`, `SYSTEM_OVERVIEW.md`, `specs/003-firmware-sil/*`,
    `specs/000-baseline/spec.md`, `specs/README.md`.

## Hasil
- Tes baru: `test_sil_build.py` (6), `test_sil_firmware.py` (14), `test_sil_vs_virtual.py` (11),
  `test_sil_link.py` (4), `test_main_mode.py` (8), `tests/js/mode_text.test.mjs` (4 tes Node),
  `test_launchers.py` (+1 untuk `jalankan_sil.bat`).
- Tambahan di luar rencana: `app/web/js/mode_text.js` + CSS (teks UI mode SIL), `select_mode()` di
  `main.py`, dan penyesuaian `tools/calibrate_servo.py`.

## Perlu dicek manual di hardware (setelah T6)
Tidak ada (SIL pengganti hardware selama pengembangan). Hal yang tidak bisa ditiru SIL (listrik,
jitter, waktu PWM nyata) tetap ada di checklist hardware README.
