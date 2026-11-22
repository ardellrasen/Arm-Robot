# Spec 003: Firmware ESP32 asli di laptop (SIL) — V1

Status: implemented (2026-11-22)
Tanggal: 2026-11-22
Modul: `firmware-sil` ([CAPABILITY-MAP](../CAPABILITY-MAP.md))
Mengubah: [000-baseline](../000-baseline/spec.md) §3.5 (mode), §5 (strategi tes). Fitur baru: mode
`sil`.

## Tujuan
Sebelum hardware siap, kode ESP32 yang **asli** (`esp32/ArmRobot/ArmRobot.ino`) harus bisa dijalankan
dan dites bersama digital twin. Sekarang mode simulasi memakai `VirtualESP32`, yaitu tiruan firmware
dalam Python, sehingga bug yang hanya ada di `.ino` tidak terdeteksi.

Dengan SIL (software-in-the-loop), `.ino` dikompilasi untuk Windows dengan g++ dan lapisan
Arduino/ESP32Servo tiruan, lalu dijalankan oleh digital twin sebagai "ESP32 virtual" dengan
protokol serial yang sama persis. Saat tangan digerakkan di depan kamera, firmware asli yang menerima
perintah `A`, menjalankan rate limit dan watchdog, lalu menulis sudut servo.

Pengguna: pengembang (memberi feedback ke kode ESP32 lewat twin dan tes otomatis).

Penjelasan dengan bahasa sederhana: [SIL Explanation](sil-explanation.md).

## Asumsi yang perlu dikonfirmasi
1. API Arduino yang dipakai firmware sedikit (`Serial.begin/available/read/println`, `millis`,
   `delay`, `constrain`, `abs`, `strtok`, `strtol`, `ESP32PWM::allocateTimer`,
   `Servo.attach/setPeriodHertz/write`), sehingga lapisan tiruan cukup kecil.
2. Protokol serial (baseline §3.3) dan semua konstanta firmware tidak berubah.
3. Di laptop tanpa g++, SIL tidak tersedia, tetapi aplikasi dan tes lain tetap jalan.

## Perilaku sekarang
- `--mode sim` → `MockLink` + `VirtualESP32` (Python). `--mode real` → `SerialLink` ke ESP32 fisik,
  dengan `VirtualESP32` sebagai bayangan posisi (`digital-twin/app/link.py`, `app/main.py:28`).
- Firmware hanya dikompilasi untuk ESP32 (Arduino CLI). Perilakunya tidak pernah dijalankan dalam tes.
- Belum ada compiler C++ untuk PC di laptop ini.

## Perilaku baru / kebutuhan
1. **Compiler.** g++ dari **WinLibs MinGW-w64** dipasang lewat winget. Langkah pemasangan dan cara
   mengeceknya ditulis di README.
2. **Program SIL** (kode di `digital-twin/sil/`). `ArmRobot.ino` dikompilasi **tanpa diubah** bersama lapisan tiruan:
   - `Arduino.h` tiruan: `Serial` (lewat stdin/stdout), `millis`, `delay`, `constrain`, `abs`.
   - `ESP32Servo.h` tiruan: `Servo.attach/setPeriodHertz/write` dan `ESP32PWM::allocateTimer`.
     Setiap `servo.write()` dilaporkan lewat **jalur terpisah** (stderr) dengan format yang
     ditentukan di plan, supaya twin tahu sudut yang benar-benar ditulis firmware.
   - Program utama memanggil `setup()` sekali lalu `loop()` berulang.
3. **Dua jenis jam.**
   - **Jam nyata** saat dipakai twin: `millis()` mengikuti waktu sebenarnya.
   - **Jam terkendali** di pytest: waktu hanya maju lewat perintah dari tes, sehingga hasilnya
     selalu sama dan skenario watchdog 10 detik selesai dalam sekejap. Perintah pengendali jam hanya
     ada di program SIL, bukan bagian protokol ESP32.
4. **Build otomatis.** Program SIL dikompilasi ulang saat aplikasi `--mode sil` dimulai atau saat
   pytest berjalan, **hanya kalau** `.ino` atau lapisan tiruannya lebih baru dari hasil build. Hasil
   build tidak masuk git.
5. **Mode baru `--mode sil`.** Link baru menjalankan program SIL sebagai proses anak dan berbicara
   lewat stdin/stdout, dengan protokol yang sama seperti `SerialLink` (READY, `S`/`G` saat
   terhubung, `A` + keep-alive, ERR di log). Model 3D digerakkan oleh sudut yang dilaporkan lapisan
   Servo tiruan. `--mode sim` (VirtualESP32) dan `--mode real` tidak berubah.
6. **Tanpa g++:** `--mode sil` berhenti dengan pesan jelas (cara memasang g++). Tes SIL di-skip,
   bukan gagal.
7. **Tes otomatis terhadap firmware asli** (pytest, jam terkendali):
   - Skenario: boot → `READY`; `P` → `OK`; waving (tangan bolak-balik) 2 Hz selama 10 detik;
     rate limit 3°/tick; watchdog 1 s (tahan) dan 10 s (pulang ke home); baris rusak → `ERR`;
     clamp `MIN_DEG/MAX_DEG`; perintah `S` dan `G`.
   - Pembanding: urutan perintah dan waktu yang sama dikirim ke SIL dan ke `VirtualESP32`, lalu
     posisi servo dan balasan harus sama. Kalau berbeda, yang diperbaiki adalah `VirtualESP32`
     (firmware dianggap acuan), dan perbedaannya dicatat.

## Kriteria sukses
- [x] `g++ --version` jalan setelah langkah pemasangan di README.
- [x] Program SIL terbentuk dari `ArmRobot.ino` yang tidak diubah (hash file sama sebelum dan
      sesudah spec ini).
- [x] Tes skenario SIL dan tes pembanding SIL vs `VirtualESP32` lulus.
- [x] `--mode sil --demo` (dan dengan webcam) berjalan: model 3D mengikuti sudut dari firmware asli,
      log menampilkan READY/OK/ERR dari firmware. Dicek di browser pada 1920×1080 dan 1366×768.
- [x] Tanpa g++ di PATH: `--mode sil` memberi pesan jelas, tes SIL di-skip, tes lain tetap lulus.
- [x] **Tidak berubah:** protokol serial, `ArmRobot.ino`, `--mode sim`, `--mode real`,
      `jalankan_simulasi.bat`, `jalankan_asli.bat`. Shortcut baru `jalankan_sil.bat` di root.

## Strategi tes
- pytest: tes skenario SIL, tes pembanding SIL vs `VirtualESP32`, tes build ulang (hanya kalau sumber
  berubah), tes skip tanpa g++, tes link `sil` (READY → `S`/`G` → `A`).
- Manual: `--mode sil --demo` dan webcam di browser.
- Hardware: tidak ada (spec ini justru pengganti hardware selama pengembangan).

## Batasan
- Selalu: `ArmRobot.ino` tidak diubah. Kalau ternyata perlu diubah, berhenti dan tanya dulu.
- Tanya dulu: menambah dependensi selain g++ (WinLibs), mengubah protokol.
- Jangan pernah: menyalin isi `.ino` ke file lain, memasukkan hasil build ke git.

## Di luar cakupan (ditunda)
- Angka real-time (perintah/detik, latensi, posisi tertinggal dari target) → spec 005.
- Telemetry posisi dari firmware lewat protokol, dan penghapusan `VirtualESP32` → spec 004.
- Mode `sim` diganti SIL → spec 004.
- Simulasi listrik (arus, tegangan, jitter servo): tidak bisa ditiru di SIL, tetap dicek di hardware.
- Lompatan servo setelah ESP32 reset di tengah jalan (lihat Hasil). Perbaikan firmware lewat spec
  sendiri, karena spec ini tidak boleh mengubah firmware.

## Hasil (2026-11-22)
- g++ 16.2 (WinLibs POSIX UCRT) dipasang lewat winget di
  `%LOCALAPPDATA%\Microsoft\WinGet\Packages\BrechtSanders.WinLibs.POSIX.UCRT_…\mingw64in`.
  PATH user diperbarui untuk shell baru; `app/sil.py` juga mencari di folder itu.
- `ArmRobot.ino` tidak berubah (hash dijaga `tests/test_sil_build.py`), dan kompilasi untuk PC tanpa
  peringatan (`-Wall -Wextra`).
- Program SIL memanggil `loop()` 20× per milidetik dan sekali tepat setelah `READY`, supaya
  pengejaran tick setelah `delay(200)` selesai sebelum perintah pertama, seperti di ESP32 asli.
- **Perbedaan `VirtualESP32` vs firmware yang ditemukan tes pembanding dan sudah diperbaiki
  di `VirtualESP32`:**
  1. Waktu tick: tiruan menumpuk galat pembulatan detik pecahan, sehingga tick bergeser 1 ms dan
     respons `A` bisa telat satu tick. Sekarang memakai milidetik bulat dan jadwal tick dari waktu
     boot (READY − 200 ms).
  2. Pesan `ERR perintah tidak dikenal` (tiruan menambahkan isi baris).
  3. Batas 63 karakter per baris (`ERR baris terlalu panjang`) belum ada di tiruan.
  4. Validasi angka: firmware menolak format selain digit (mis. `1_000`) dan nilai di luar ±10000.
  Dua tes lama di `tests/test_link.py` disesuaikan karena mengandalkan tick di t=0.
- **Temuan firmware (tidak diubah):** kalau ESP32 reset sementara laptop terus mengirim `A`, perintah
  yang menumpuk saat `delay(200)` diproses dulu, lalu pengejaran ±10 tick langsung menggerakkan
  servo beberapa langkah sekaligus. Dicatat di baseline §7.
- UI: teks per mode dipisah ke `app/web/js/mode_text.js` (dites `node --test`), sehingga mode SIL
  tampil sebagai "Firmware asli (SIL)", dan kontrol khusus simulasi (cabut kabel) disembunyikan.
- `tools/calibrate_servo.py` disesuaikan dengan `make_link(cfg, mode, …)` yang baru.

## Pertanyaan terbuka
- (tidak ada)

## Catatan diskusi
- 2026-11-22: pengguna ingin menguji kode ESP32 asli bersama twin (misalnya waving) sebelum
  integrasi fisik. Jawaban: 1a (WinLibs lewat winget), 2c (jam nyata + jam terkendali),
  3a (`--mode sil` baru), 4a (lapisan Servo tiruan melaporkan sudut ke twin), 5a (build otomatis
  kalau sumber berubah), 6a (tes skenario + pembanding), 7a (angka real-time di 005),
  8a (`.ino` tidak diubah). Semua sesuai rekomendasi.
- 2026-11-22: 1b (kode SIL di `digital-twin/sil/`), 2a (tambah `jalankan_sil.bat`). Spec **disetujui**
  pemilik proyek.
