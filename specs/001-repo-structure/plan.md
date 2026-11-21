# Plan 001: Struktur repo ESP32 + digital twin

Spec: [spec.md](spec.md) (approved 2026-11-14)
Status: approved (2026-11-15)

## Riset

**Kode yang bergantung pada lokasi** (hasil grep di seluruh repo):
- `tests/test_link.py:96`: membaca `parent.parent / "firmware" / "src" / "main.cpp"`. **Harus diubah**
  ke `<root repo>/esp32/ArmRobot/ArmRobot.ino`.
- `app/config.py:10-11`, `tools/serial_console.py:17`, `tools/calibrate_servo.py:29`,
  `tests/test_servo_map.py:48,50`: semuanya relatif `parent.parent`, jadi **tetap valid** kalau `app/`,
  `tools/`, `tests/`, dan `config/` dipindah bersama ke `digital-twin/`.
- `jalankan_simulasi.bat:3`, `jalankan_asli.bat:3`: memanggil `.venv\Scripts\python -m app.main`
  dari root. Harus diarahkan ke `digital-twin\.venv` dan `cd` ke `digital-twin`.
- `.gitignore:1,5`: `.venv/` (pola ini juga cocok untuk `digital-twin/.venv`) dan `firmware/.pio/`
  (dihapus karena PlatformIO tidak dipakai lagi).
- Dokumen: CLAUDE.md (bagian Perintah, Aturan, Status), README (Dua mode, Setup, Firmware, Struktur),
  `specs/000-baseline/spec.md` (§2 merujuk PANDUAN §2, §3.4), `app/link.py:4,26` (komentar path
  firmware).
- `PANDUAN_ARM_ROBOT.md` dirujuk di `CLAUDE.md:8`, `README.md:4`, `specs/000-baseline/spec.md:5,21`.

**Arduino CLI** ([dokumentasi sketch project file](https://arduino.github.io/arduino-cli/1.5/sketch-project-file/)):
- `sketch.yaml` mendukung `profiles` (fqbn, platforms + versi + `platform_index_url`, libraries +
  versi) dan `default_profile`. Kalau ada `default_profile`, `arduino-cli compile <folder>` langsung
  memakai profil itu.
- Build dengan profil **terisolasi**: core dan library diunduh ke cache sendiri, bukan memakai yang
  terpasang global. Hasilnya, build identik di laptop mana pun.
- **Diuji di folder sementara** (Arduino CLI 1.5.1, profil esp32 3.3.12 + ESP32Servo 3.2.1):
  - build pertama **12 menit 16 detik** (mengunduh core dan toolchain, hanya sekali per laptop),
  - build berikutnya **21 detik**,
  - hasil: flash 285.583 byte (21%), RAM 22.784 byte (6%). Berhasil tanpa mengubah kode.
- Nama folder harus sama dengan nama `.ino` (`ArmRobot/ArmRobot.ino`), sama seperti pola di
  RACING LED (`LED_Strip_RacingGame/LED_Strip_RacingGame.ino`).

**Virtualenv:** venv Python menyimpan path absolut, jadi tidak bisa dipindah. Harus dibuat ulang
dengan `py -3.11 -m venv digital-twin\.venv` lalu `pip install -r requirements.txt`
(sebelumnya sekitar 5 menit). Python 3.11 tersedia (`py -0`).

**Git:** `git mv` mempertahankan riwayat per file (`git log --follow`). Repo bersih di `main`.

**Alternatif yang dipertimbangkan**
| Opsi | Keputusan |
| --- | --- |
| `sketch.yaml` hanya `default_fqbn` (memakai core global) | Ditolak: versi tidak terkunci, sehingga build bisa berbeda antar laptop (keputusan 3A di spec) |
| Tes kompilasi memakai `--build-path` di folder tmp pytest | **Dipakai**, supaya tidak ada file build yang tertinggal di repo |
| Pindahkan repo dengan menyalin lalu menghapus | Ditolak: riwayat git putus. Dipakai `git mv` |
| Venv tetap di root | Ditolak oleh pemilik proyek (1b) |

## Pendekatan
1. Pindahkan firmware dengan `git mv firmware/src/main.cpp esp32/ArmRobot/ArmRobot.ino`, hapus
   `firmware/platformio.ini`, lalu tambahkan `esp32/ArmRobot/sketch.yaml` (profil `esp32dev`,
   isinya sama dengan yang sudah dites).
2. Pindahkan twin dengan `git mv app tests tools config requirements.txt digital-twin/`.
3. Perbaiki path firmware di tes, dan tambahkan tes kompilasi Arduino CLI.
4. Buat ulang venv di `digital-twin/.venv`, lalu jalankan semua tes.
5. Arahkan `.bat` di root ke folder baru.
6. Hapus `PANDUAN_ARM_ROBOT.md`, pindahkan tabel hardware §2 ke baseline, lalu perbarui semua
   dokumen.
7. Penutupan: baseline + indeks + README, status `implemented`, venv lama di root dihapus.

## Tes kompilasi (desain)
`digital-twin/tests/test_esp32_sketch.py`:
- `test_esp32_sketch_compiles`: menjalankan `arduino-cli compile <repo>/esp32/ArmRobot
  --build-path <tmp>` (memakai `default_profile`). Lulus kalau exit code 0. Kalau gagal, pesan
  error compiler ditampilkan di output tes.
- Di-**skip** kalau `arduino-cli` tidak ada di PATH (`shutil.which`).
- Timeout 20 menit, untuk menampung build pertama di laptop baru. Di laptop ini sekitar 21 detik.
- `test_firmware_constants_match_python` (sudah ada) dipindah dan membaca `ArmRobot.ino`.
- Satu tes kecil memastikan `sketch.yaml` mengunci FQBN `esp32:esp32:esp32`, core `3.3.12`, dan
  `ESP32Servo (3.2.1)`. Tes ini cepat dan tidak butuh Arduino CLI.

## Urutan & dependensi
T1 (firmware) → T2 (tes firmware) → T3 (pindah twin) → T4 (venv + tes hijau) → T5 (.bat) →
T6 (dokumen + PANDUAN) → T7 (penutupan). T1–T2 bisa dites sebelum twin dipindah. T3–T4 harus
berurutan karena venv lama berhenti berfungsi untuk path baru.

## Risiko
| Risiko | Mitigasi |
| --- | --- |
| Venv baru gagal instal (mediapipe/opencv) | Venv lama di root baru dihapus di T7, setelah venv baru lulus semua tes |
| Aplikasimu sedang berjalan dari folder lama saat file dipindah | Aku cek dulu port 8765. Kalau ada proses, aku minta kamu menutupnya dulu (tidak aku matikan sendiri) |
| Build pertama Arduino CLI 12 menit di laptop lain | Dicatat di README. Tes memakai timeout panjang dan di-skip kalau Arduino CLI tidak ada |
| Tautan mati setelah PANDUAN dihapus | Kriteria sukses: grep `PANDUAN` dan `firmware/` hanya tersisa di catatan riwayat specs |
| `git mv` di Windows dengan nama folder bertanda hubung | Diuji di T3. `digital-twin` adalah nama folder biasa (bukan paket Python), jadi aman |

## Checkpoint verifikasi
- Setelah T2: `arduino-cli compile esp32/ArmRobot` berhasil, dan tes firmware di venv lama lulus.
- Setelah T4: `digital-twin\.venv\Scripts\python -m pytest -q` (dari `digital-twin/`) → 48 tes lama
  + 2 tes baru lulus.
- Setelah T5: `jalankan_simulasi.bat --demo --no-browser --web-port 8766` jalan, dan UI dicek di browser.
- Setelah T6: grep tidak menemukan `firmware/`, `pio`, atau `PANDUAN` di luar catatan riwayat.

## Perlu dicek di hardware
- Tidak ada perubahan perilaku. Saat board ESP32 tersedia:
  `arduino-cli upload -p COMx esp32/ArmRobot` (build dulu dengan `compile`), lalu
  `tools/serial_console.py --port COMx` → `P` → `OK`.
