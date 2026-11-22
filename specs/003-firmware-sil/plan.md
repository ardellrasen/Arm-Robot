# Plan 003: Firmware ESP32 asli di laptop (SIL)

Spec: [spec.md](spec.md) (approved 2026-11-22)
Status: approved (2026-11-22)

## Riset

**Firmware** (`esp32/ArmRobot/ArmRobot.ino`, 200 baris), API yang harus ditiru:
- `Serial.begin`, `Serial.available`, `Serial.read`, `Serial.println` (13×) — `:173`, `:136-137`.
- `millis()` (`:101`, `:186-187`, `:194`), `delay(200)` di `setup()` (`:188`).
- `constrain` (`:63`), `abs` (`:122`, `:165-166`), `toupper` (`:88`), `strtok` (`:86`), `strtol` (`:76`).
- `ESP32PWM::allocateTimer` (`:174-175`), `Servo.setPeriodHertz/attach/write` (`:182-184`, `:168`).
- `loop()` (`:192-200`) adalah busy loop: membaca serial, lalu tick 20 ms dengan pengejaran maksimal
  10 tick. `servoTick()` menulis **ketiga servo setiap tick** (`:168`), jadi laporan posisi harus
  diringkas (hanya saat berubah), bukan per `write()`.
- Semua fungsi didefinisikan sebelum dipakai, sehingga `.ino` bisa langsung di-`#include` dari file
  C++ biasa tanpa pembuatan prototipe otomatis ala Arduino.

**`VirtualESP32`** (`digital-twin/app/link.py:47-146`), perbedaan yang sudah terlihat dari membaca kode
(akan dibuktikan oleh tes pembanding, lalu `VirtualESP32` yang disesuaikan):
- Pesan perintah tak dikenal: firmware `ERR perintah tidak dikenal`, tiruan menambahkan
  `: <baris>` (`link.py:118` vs `.ino:131`).
- Baris lebih dari 63 karakter: firmware membalas `ERR baris terlalu panjang` (`.ino:139-140`),
  tiruan tidak punya batas.
- Waktu tick: firmware memakai `lastTickMs += 20` dari waktu `setup()` dan batas kejar 10 tick
  (`.ino:195-197`); tiruan memakai `_next_tick` dan batas kejar 2 s (`link.py:136-142`).
  Firmware juga `delay(200)` sebelum `READY`, sehingga tick pertama dikejar sekaligus.
- Tiruan memakai `float`, firmware `int`. Untuk input bilangan bulat hasilnya sama.

**Link yang ada** (`link.py:150-419`): `LinkBase` menangani keep-alive, `S`/`G` setelah READY, log,
dan `estimated_position()` (dipakai `controller.py:109,117`). `SerialLink` memakai thread baca +
`_inbox`. `make_link()` (`link.py:421`) hanya mengenal sim/real, dan `main.py:166-169` memilih mode
dari `--mode`/`--mock`/`serial.mock`.

**Toolchain:**
- `winget search` menemukan `BrechtSanders.WinLibs.POSIX.UCRT` versi 16.2.0 (GCC 16, MinGW-w64 14,
  runtime UCRT, thread POSIX untuk `std::thread`). Varian UCRT cocok dengan Windows 10/11.
- Laptop ini belum punya `g++`, `gcc`, `clang`, MSYS2, atau MinGW.
- Lokasi pasang winget dan apakah `g++` otomatis masuk PATH dicek saat pemasangan (T1). Kalau tidak,
  `digital-twin/app/sil.py` juga mencari di folder paket WinGet.

**Pola tes yang ada:** tes Arduino CLI dan Node di-skip kalau tool tidak ada (`shutil.which`), dan
memakai folder sementara pytest untuk hasil build.

**Alternatif yang dipertimbangkan**
| Opsi | Keputusan |
| --- | --- |
| Komunikasi lewat port COM virtual (com0com) agar memakai `SerialLink` apa adanya | Ditolak: butuh driver kernel + izin admin. stdin/stdout cukup dan protokolnya sama |
| Komunikasi lewat TCP | Ditolak: lebih rumit dari stdin/stdout tanpa manfaat tambahan |
| Laporan posisi lewat stdout bercampur balasan firmware | Ditolak: balasan firmware harus persis seperti di ESP32. Dipakai stderr (spec 4a) |
| Lapor setiap `servo.write()` | Ditolak: 150 baris/detik walau robot diam. Dipakai: lapor saat sudut berubah |
| `.ino` disalin ke `.cpp` saat build | Ditolak oleh spec ("jangan menyalin"). Dipakai `#include` langsung |
| Build dengan Makefile/CMake | Ditolak: menambah tool. Build dipanggil dari Python (`subprocess` + g++) |
| Jam terkendali lewat argumen waktu per baris | Ditolak: mengubah format baris. Dipakai baris khusus `#ADV <ms>` yang ditangkap pembungkus SIL sebelum sampai ke firmware |

## Pendekatan

1. **Pasang compiler** (manual, perlu persetujuan pemilik saat dijalankan):
   `winget install BrechtSanders.WinLibs.POSIX.UCRT`, lalu cek `g++ --version`.
2. **Lapisan tiruan** di `digital-twin/sil/`:
   - `include/Arduino.h`: `uint32_t`, `millis()`, `delay()`, `constrain`, `abs`, `toupper`, `strtok`,
     `strtol`, dan objek `Serial` (`begin` no-op, `available/read` dari antrean input,
     `println` ke stdout + `fflush`).
   - `include/ESP32Servo.h`: `class Servo` (`attach`, `setPeriodHertz`, `write` menyimpan sudut) dan
     `ESP32PWM::allocateTimer` (no-op).
   - `sil_main.cpp`: `#include "../../esp32/ArmRobot/ArmRobot.ino"`, lalu `main()` yang memanggil
     `setup()` sekali dan `loop()` berulang.
3. **Dua jam** di `sil_main.cpp`:
   - `--clock real` (default): `millis()` = waktu nyata sejak program mulai. Thread pembaca stdin
     mengisi antrean input. `main()` memanggil `loop()` lalu tidur 1 ms supaya CPU tidak 100%.
   - `--clock manual`: waktu hanya maju lewat baris `#ADV <ms>`, yang menjalankan `loop()` sekali
     per 1 ms waktu simulasi. Baris lain diteruskan ke `Serial` lalu `loop()` dipanggil sekali.
     `delay()` memajukan jam simulasi. Baris `#...` tidak pernah sampai ke firmware.
4. **Laporan posisi** ke stderr: `POS <ms> <base> <lengan> <grip>` setiap kali sudut yang ditulis
   ke `Servo` berubah setelah `loop()` (dan sekali setelah `setup()`).
5. **Build** (`digital-twin/app/sil.py`):
   - `find_gxx()`: `shutil.which("g++")`, lalu folder paket WinGet.
   - `build_sil(force=False)`: kompilasi ke `digital-twin/build/sil/arm_robot_sil.exe` dengan
     `-std=c++17 -O2 -static -Isil/include`, hanya kalau `.ino`, file di `sil/`, atau flag lebih
     baru/berbeda dari build terakhir (stempel di `build/sil/stamp.txt`).
   - `build/` masuk `.gitignore`.
6. **`SilLink`** (`link.py`):
   - Menjalankan exe dengan `--clock real`. Thread membaca stdout (balasan → `_inbox`) dan stderr
     (`POS` → posisi terakhir).
   - Siap setelah `READY`, sehingga `S`/`G` dikirim lewat alur `LinkBase` yang sudah ada.
   - `estimated_position()` mengembalikan posisi `POS` terakhir dari firmware asli. `shadow`
     (`VirtualESP32`) tetap diperbarui seperti di mode asli, tapi tidak dipakai untuk tampilan.
   - Proses SIL berhenti → status "SIL berhenti" di UI. `close()` mematikan proses anak.
   - `mode_name = "SIL"`.
7. **Aplikasi:** `--mode sil` di `main.py` + `make_link()`. Kalau g++ tidak ada, keluar dengan pesan
   jelas dan langkah pemasangan. `jalankan_sil.bat` di root (pola sama dengan dua `.bat` lain).
8. **Tes** (`digital-twin/tests/`):
   - `test_sil_build.py`: build terjadi sekali, build kedua dilewati kalau sumber tidak berubah,
     `ArmRobot.ino` tidak berubah (hash), skip tanpa g++.
   - `test_sil_firmware.py` (jam manual, satu proses per skenario): boot → `READY`; `P` → `OK`;
     rate limit 3°/tick; watchdog 1 s tahan dan 10 s pulang; baris rusak → `ERR`; baris > 63 karakter;
     clamp `MIN_DEG/MAX_DEG`; `S` dan `G`; waving 2 Hz selama 10 s (posisi mengikuti target dengan
     tertinggal paling banyak sebatas rate limit, tanpa `ERR`, watchdog tidak aktif).
   - `test_sil_vs_virtual.py`: skenario yang sama dijalankan di SIL dan `VirtualESP32`, lalu balasan
     dan posisi dibandingkan pada setiap tick. Perbedaan diperbaiki di `VirtualESP32`.
   - `test_sil_link.py`: `SilLink` nyata (jam nyata): READY → `S`/`G` → `A`, dan posisi `POS`
     mengikuti.
9. **Dokumen:** README (pasang g++, `jalankan_sil.bat`, mode SIL), CLAUDE.md (perintah, arsitektur),
   baseline §3.5 dan §5 saat penutupan.

## Urutan & dependensi
T1 compiler → T2 lapisan tiruan + build (tes build) → T3 jam manual + tes skenario →
T4 tes pembanding + perbaikan `VirtualESP32` → T5 `SilLink` + `--mode sil` + `.bat` (tes link,
cek browser) → T6 dokumen + penutupan. Setiap langkah butuh langkah sebelumnya.

## Risiko
| Risiko | Mitigasi |
| --- | --- |
| winget butuh persetujuan/admin, atau `g++` tidak masuk PATH | Dilakukan di T1 dengan izin pemilik. `find_gxx()` juga mencari folder paket WinGet |
| Header asli tertarik masuk (mis. `abs` bentrok dengan `<cstdlib>`) | `Arduino.h` tiruan memakai fungsi bawaan C++ dan tes build menangkap error kompilasi |
| Busy loop membuat CPU 100% di jam nyata | `main()` tidur 1 ms per putaran. Tick 20 ms tetap tepat |
| stdout Windows mengubah `\n` jadi `\r\n` | Pembaca Python membuang `\r` (sama seperti `SerialLink`) |
| Tes pembanding menemukan banyak perbedaan | Memang tujuannya. Firmware acuan, `VirtualESP32` disesuaikan dan dicatat di spec |
| Proses SIL tertinggal setelah aplikasi ditutup | `close()` mematikan proses anak, dan tes memastikan proses berhenti |
| Antivirus menahan `.exe` hasil build | Dicatat di README. Build di folder repo, bukan folder sistem |

## Checkpoint verifikasi
- T1: `g++ --version`.
- T2: build sekali, build ulang dilewati; `ArmRobot.ino` tidak berubah.
- T3: tes skenario hijau dan cepat (jam manual).
- T4: tes pembanding hijau setelah `VirtualESP32` disesuaikan; semua tes lama tetap hijau.
- T5: `jalankan_sil.bat --demo --no-browser --web-port 8766`, model 3D bergerak dari laporan
  firmware asli, dicek di 1920×1080 dan 1366×768.
- T6: seluruh pytest hijau (termasuk kompilasi ESP32 dan Node).

## Perlu dicek di hardware
- Tidak ada (spec ini pengganti hardware selama pengembangan). Hal yang tidak bisa ditiru SIL
  (listrik, jitter, waktu PWM nyata) tetap ada di checklist README.
