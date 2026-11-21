# Spec 001: Struktur repo ESP32 + digital twin — V1

Status: implemented (2026-11-15)
Tanggal: 2026-11-14
Modul: `repo-structure` ([CAPABILITY-MAP](../CAPABILITY-MAP.md))
Mengubah: [000-baseline](../000-baseline/spec.md) §3.4 (lokasi dan cara build firmware) dan
struktur folder.

## Tujuan
Repo ini berisi dua produk yang jelas terpisah: **kode ESP32** dan **digital twin**. Siapa pun
yang membuka repo langsung tahu di mana kode ESP32, cara build-nya dengan Arduino CLI (sama seperti
proyek RACING LED), dan di mana kode digital twin. Struktur ini juga menjadi dasar modul
berikutnya (`firmware-sil`), yang akan menjalankan sketch ESP32 asli dari dalam digital twin.

## Perilaku sekarang
- Firmware memakai format PlatformIO: `firmware/platformio.ini` + `firmware/src/main.cpp`.
  Arduino CLI tidak bisa langsung mengompilasinya karena butuh folder sketch dengan `.ino`.
- Kode digital twin tersebar di root: `app/`, `tests/`, `tools/`, `config/`, `requirements.txt`,
  `jalankan_*.bat`.

## Perilaku baru / kebutuhan
1. Struktur:
   ```
   esp32/
     ArmRobot/
       ArmRobot.ino        ← isi firmware/src/main.cpp, perilaku TIDAK berubah
       sketch.yaml         ← mengunci board, core, dan library
   digital-twin/
     app/                  ← (dulu ./app) Python + web/
     tests/
     tools/                ← serial_console.py, calibrate_servo.py
     config/config.yaml
     requirements.txt
   specs/, .claude/, CLAUDE.md, README.md, skills-lock.json, jalankan_*.bat
   ```
2. `firmware/` dan `platformio.ini` dihapus. Arduino CLI jadi satu-satunya cara build.
3. `sketch.yaml` mengunci: FQBN `esp32:esp32:esp32`, core `esp32:esp32@3.3.12`, dan library
   `ESP32Servo (3.2.1)`. Perintah build: `arduino-cli compile esp32/ArmRobot` (lihat Q3 untuk
   port upload).
4. File dipindah dengan `git mv` supaya riwayat git tiap file tetap tersambung.
5. Semua perintah di README, CLAUDE.md, `.bat`, dan baseline spec disesuaikan dengan path baru.
6. Isi firmware **tidak** diubah sama sekali, selain berpindah file dan nama.

## Kriteria sukses
- [x] `arduino-cli compile esp32/ArmRobot` berhasil (memakai profil di `sketch.yaml`).
- [x] Tes baru: pytest mengompilasi sketch dengan Arduino CLI dan lulus. Tes ini dilewati
      (skip, bukan gagal) kalau `arduino-cli` tidak terpasang.
- [x] `test_firmware_constants_match_python` membaca `esp32/ArmRobot/ArmRobot.ino` dan lulus.
- [x] Semua 48 tes lama tetap lulus dari lokasi baru, ditambah tes kompilasi di atas.
- [x] Simulasi `--demo` tetap jalan dan UI web tampil seperti sebelumnya (dicek di browser).
- [x] Tidak ada lagi rujukan ke `firmware/` atau `pio` di README, CLAUDE.md, dan specs (kecuali
      di catatan riwayat).
- [x] `ArmRobot.ino` identik byte-per-byte dengan `firmware/src/main.cpp` yang lama.
- [x] `PANDUAN_ARM_ROBOT.md` terhapus, tanpa tautan mati. Tabel hardware sudah ada di baseline spec.

## Strategi tes
- pytest (baru): `test_esp32_sketch_compiles`, yang menjalankan `arduino-cli compile` ke folder
  build sementara. Diberi marker sehingga bisa dilewati saat ingin tes cepat (lihat Q4).
- pytest (diubah): path di `test_firmware_constants_match_python`.
- Manual: jalankan `--demo` dan buka UI di browser.

## Batasan
- Selalu: `git mv`, isi firmware tidak disentuh, tes hijau sebelum commit.
- Tanya dulu: perubahan apa pun pada isi firmware atau protokol (itu modul lain).
- Jangan pernah: menambah PlatformIO kembali, menyalin firmware ke dua tempat.

## Di luar cakupan (ditunda)
- Menjalankan sketch asli di laptop (SIL) → spec 003 `firmware-sil`.
- Tes kompilasi memakai folder build baru setiap kali, sehingga butuh ~2–4 menit (bukan ~20 detik).
  Kandidat perbaikan: folder build tetap yang di-ignore git agar build inkremental.
- Log server menampilkan traceback `ConnectionAbortedError` saat browser menutup koneksi
  (sudah ada sebelum spec ini, tidak berbahaya).
- Telemetri posisi dari firmware → `firmware-telemetry`.
- Upload ke ESP32 fisik (belum ada hardware robot; perintahnya hanya didokumentasikan).

## Keputusan (dulu pertanyaan terbuka)
1. `.venv` **dibuat ulang di `digital-twin/.venv`**. Venv lama di root dihapus setelah venv baru
   lulus semua tes.
2. `jalankan_simulasi.bat` / `jalankan_asli.bat` **tetap di root**, dengan isi yang diarahkan ke
   `digital-twin/`.
3. Port upload **tidak** dikunci di `sketch.yaml`. Port diberikan saat upload dengan `-p COMx`.
4. Tes kompilasi Arduino CLI **ikut jalan di setiap `pytest`** (dilewati kalau `arduino-cli`
   tidak ada).
5. `PANDUAN_ARM_ROBOT.md` **dihapus** (isinya tetap ada di riwayat git). Tabel hardware dari
   PANDUAN §2 dipindahkan ke baseline spec saat penutupan, dan tautan di CLAUDE.md, README,
   serta specs diperbarui.

## Pertanyaan terbuka
- (tidak ada)

## Catatan diskusi
- 2026-11-14: Build memakai Arduino CLI seperti RACING LED (1A), PlatformIO dihapus (2A),
  versi dikunci lewat `sketch.yaml` (3A), board ESP32 DevKit `esp32:esp32:esp32` (4A),
  SIL dikerjakan sekarang di spec terpisah (5B).
- 2026-11-14 riset: firmware lama berhasil dikompilasi dengan Arduino CLI 1.5.1, esp32 3.3.12,
  ESP32Servo 3.2.1 (flash 21%, RAM 6%). Path yang bergantung pada lokasi: hanya
  `tests/test_link.py:96` (path firmware). Path lain relatif terhadap `parent.parent` dan tetap
  valid kalau `app/ tests/ tools/ config/` dipindah bersama.
- 2026-11-14: jawaban 1b 2a 3a 4a 5a. Servo base dan lengan akan diganti MG996R. Penggantian ini
  di luar cakupan spec ini (struktur saja) dan akan dibahas di spec sendiri.
- 2026-11-14: nomor 5 → (c) hapus PANDUAN. Spec **disetujui** pemilik proyek.
- 2026-11-15: plan dan tasks disetujui, T1–T7 selesai. 61 tes lulus (48 lama + 13 baru:
  3 sketch ESP32, 2 launcher, 8 dokumen). Hash `ArmRobot.ino` = hash `main.cpp` lama.
