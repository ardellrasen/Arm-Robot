# Tasks 004: Telemetry firmware + serial monitor

Plan: [plan.md](plan.md) (approved 2026-11-22)
Status: selesai (2026-11-22)

<!-- Tiap task: kecil, punya tes, dan diverifikasi sebelum lanjut ke task berikutnya.
     Tulis tes yang gagal dulu (RED), lalu kode (GREEN), lalu rapikan (REFACTOR).
     Perintah pytest dijalankan dari digital-twin/. -->

- [x] **T1: Firmware mengirim laporan status** (dikerjakan tanpa tes SIL baru, lihat catatan diskusi spec)
  - Diterima jika:
    - `ArmRobot.ino`: laporan `T b l g | tb tl tg | AKTIF|TAHAN|PULANG` saat berubah (≥ 100 ms antar
      laporan) dan setiap 1000 ms walaupun diam; `INFO terhubung` saat `A` diterima dari keadaan
      bukan AKTIF; `INFO terputus` saat AKTIF→TAHAN; `T 0`/`T 1` → `OK`, nilai lain → `ERR T harus 0
      atau 1`. Perintah dan perilaku lama tidak berubah.
    - `Arduino.h` tiruan menyertakan `<cstdio>`. `SilRun` dipisah: `replies` (tanpa `T`/`INFO`),
      `telemetry` (diparse, dengan waktu), `info`.
  - Tes (ditulis dulu, `tests/test_sil_firmware.py`):
    - format baris `T` dan nilai awal setelah boot (`90 90 20 | 90 90 20 | PULANG`),
    - heartbeat: diam 5 s → 5 laporan (±1),
    - laju: waving 2 Hz → tidak ada dua laporan berjarak < 100 ms, dan ≥ 8 laporan per detik,
    - posisi di `T` sama dengan laporan `POS` (sudut yang benar-benar ditulis) pada waktu yang sama,
    - target di `T` sudah di-clamp (`A 0 0 0` → target `20 30 20`),
    - status: AKTIF setelah `A`, TAHAN setelah 1 s, PULANG setelah 10 s atau `H`,
    - `INFO terhubung` sekali saat `A` pertama, `INFO terputus` saat TAHAN, `INFO terhubung` lagi
      saat `A` datang setelah TAHAN,
    - `T 0` → `OK` dan tidak ada laporan/INFO lagi; `T 1` menyalakan lagi; `T 5` → `ERR`,
    - tes lama tetap lulus (diubah memakai `replies`).
  - Verifikasi: `pytest -q tests/test_sil_firmware.py tests/test_sil_build.py` (hash firmware
    diperbarui), `pytest -q tests/test_esp32_sketch.py` (kompilasi ESP32, catat flash/RAM).
  - File: `esp32/ArmRobot/ArmRobot.ino`, `digital-twin/sil/include/Arduino.h`, `digital-twin/app/sil.py`,
    `digital-twin/tests/test_sil_firmware.py`, `digital-twin/tests/test_sil_build.py`.

- [x] **T2: Aplikasi memakai laporan firmware**
  - Diterima jika: `parse_telemetry()`; `LinkBase` menyimpan laporan terakhir; `estimated_position()`
    = posisi laporan terakhir atau `None`; controller memakai target kalau `None`; laporan basi > 2 s
    (kecuali setelah `T 0`) → `connected = False` dengan status jelas; `traffic` (500 baris, dengan
    arah dan waktu) dan `log` (tanpa `A`/`T`); `send_manual()`.
  - Tes (ditulis dulu): `tests/test_telemetry.py` (parser: baris valid, rusak, batas angka),
    `tests/test_link_telemetry.py` (link palsu tanpa hardware: posisi dari `T`, basi → terputus,
    `T 0` → tidak dianggap basi, `traffic` berisi `A` dan `T`, `log` tidak berisi `A`/`T`),
    `tests/test_serial_link.py` (port palsu mengirim `T`).
  - Verifikasi: pytest cepat hijau.
  - File: `digital-twin/app/link.py`, `digital-twin/app/controller.py`, tes di atas.

- [x] **T3: Hapus `VirtualESP32`; mode sim dan tools lewat SIL**
  - Diterima jika: `VirtualESP32`, `FirmwareParams`, `MockLink`, `shadow`, `run_virtual_script` tidak
    ada lagi (grep kosong); `make_link("sim")` → `SilLink` berlabel SIMULASI dengan fitur cabut kabel
    (`U`); `SilLink` membaca `T` dari stdout; `serial_console.py --mock` dan `calibrate_servo.py --mock`
    memakai SIL; tanpa g++ → pesan jelas.
  - Tes (ditulis dulu): `tests/test_sil_link.py` (sim: cabut/colok kabel; posisi dari `T`),
    `tests/fakes.py` `FakeLink` untuk tes controller/web, `tests/test_tools.py` (`serial_console --mock`
    menjawab `P` → `OK` lewat SIL; skip tanpa g++). `test_sil_vs_virtual.py` dan tes `VirtualESP32` /
    konstanta di `test_link.py` dihapus.
  - Verifikasi: pytest cepat hijau; `jalankan_simulasi.bat --demo` dan `jalankan_sil.bat --demo`
    jalan (dicek sebentar di browser).
  - File: `digital-twin/app/link.py`, `digital-twin/app/sil.py`, `digital-twin/app/main.py`,
    `digital-twin/tools/*.py`, tes terkait.

- [x] **T4: Port otomatis**
  - Diterima jika: `app/ports.py` `find_esp32_ports(comports)`; `SerialLink` dengan `auto` mencari
    ulang setiap mencoba menyambung dan mencatat kandidat; `config.yaml` default `serial.port: "auto"`;
    `--port` tetap memaksa port tertentu.
  - Tes (ditulis dulu): `tests/test_ports.py` (daftar port palsu: CP2102, CH340, CH9102 dikenali,
    perangkat lain diabaikan, urutan stabil, kosong → tidak ada), `tests/test_serial_link.py`
    (`auto` memakai port hasil pencarian).
  - Verifikasi: pytest cepat hijau.
  - File: `digital-twin/app/ports.py`, `digital-twin/app/link.py`, `digital-twin/config/config.yaml`,
    `digital-twin/app/config.py`, tes di atas.

- [x] **T5: Server untuk serial monitor + perintah manual**
  - Diterima jika: `WebHub.push_serial()` + SSE `/serial` (200 baris riwayat lalu baris baru + keadaan
    robot); `POST /api/cmd {"cmd": "serial", "line": …}` (≤ 63 karakter, ASCII); loop utama mengirim
    lewat `send_manual()` hanya saat IDLE/ESTOP, selain itu baris "ditolak: robot aktif" masuk
    `traffic`.
  - Tes (ditulis dulu): `tests/test_web.py` (SSE `/serial` mengirim riwayat dan baris baru; `serial`
    diterima dengan validasi panjang), `tests/test_main_mode.py` atau tes loop (perintah manual
    dikirim saat IDLE, ditolak saat LIVE).
  - Verifikasi: pytest cepat hijau.
  - File: `digital-twin/app/web_server.py`, `digital-twin/app/main.py`, tes di atas.

- [x] **T6: Jendela Serial monitor**
  - Diterima jika: tombol "Serial monitor" di bilah atas `index.html` membuka `monitor.html` di jendela
    terpisah; monitor menampilkan baris dengan waktu dan arah, jeda/lanjut gulir, bersihkan, kotak
    isian yang aktif hanya saat Siaga/Dihentikan; mengikuti `DESIGN.md`.
  - Tes (ditulis dulu): `tests/js/monitor_model.test.mjs` (format baris per arah, batas 2000 baris,
    jeda tidak menambah gulir, boleh kirim hanya IDLE/ESTOP, validasi panjang baris).
  - Verifikasi: `node --test`, lalu browser: halaman utama + jendela monitor di 1920×1080 dan
    1366×768 (`jalankan_sil.bat --demo --no-browser --web-port 8766`), kirim `P` saat Siaga → `OK`
    tampil, saat Aktif ditolak. Server tes dihentikan.
  - File: `digital-twin/app/web/index.html`, `digital-twin/app/web/monitor.html`,
    `digital-twin/app/web/js/monitor.js`, `digital-twin/app/web/js/monitor_model.js`,
    `digital-twin/app/web/css/*`, `digital-twin/tests/js/monitor_model.test.mjs`.

- [x] **T7: Dokumen dan penutupan**
  - Diterima jika: README (protokol `T`/`INFO`/`T 0/1`, Serial monitor, port otomatis, mode sim butuh
    g++, tahap uji hardware), CLAUDE.md (aturan firmware ↔ SIL tanpa `VirtualESP32`, perintah),
    SYSTEM_OVERVIEW, baseline §3.3–§3.7, indeks specs; semua kriteria sukses dicentang; status spec
    `implemented`.
  - Tes: `test_docs.py` + seluruh suite sekali.
  - Verifikasi: `.venv\Scripts\python -m pytest -q` hijau. Commit hanya kalau diminta.
  - File: `README.md`, `CLAUDE.md`, `SYSTEM_OVERVIEW.md`, `specs/000-baseline/spec.md`,
    `specs/004-firmware-telemetry/*`, `specs/README.md`.

## Perlu dicek manual di hardware (tahap 1, setelah T7)
Sesuai bagian "Perlu dicek di hardware" di [plan.md](plan.md).
