# Tasks 001: Struktur repo ESP32 + digital twin

Plan: [plan.md](plan.md) (approved 2026-11-15)
Status: selesai (2026-11-15)

<!-- Tiap task: kecil, punya tes, dan diverifikasi sebelum lanjut ke task berikutnya.
     Tulis tes yang gagal dulu (RED), lalu kode (GREEN), lalu rapikan (REFACTOR). -->

**Sebelum T1:** cek apakah ada proses yang memakai port 8765 atau `.venv` root. Kalau ada,
minta pemilik proyek menutup aplikasinya dulu (tidak dimatikan sendiri).

- [x] **T1: Tes firmware ditulis lebih dulu (RED)**
  - Diterima jika: tes baru ada dan **gagal** karena `esp32/ArmRobot/` belum ada.
  - Tes (ditulis di lokasi lama `tests/`, ikut dipindah di T3):
    - `tests/test_esp32_sketch.py::test_sketch_yaml_pins_versions`: `sketch.yaml` berisi
      `default_profile`, FQBN `esp32:esp32:esp32`, `esp32:esp32 (3.3.12)`, dan `ESP32Servo (3.2.1)`.
      Dibaca sebagai teks (PyYAML sudah ada di requirements, tanpa paket baru).
    - `tests/test_esp32_sketch.py::test_esp32_sketch_compiles`: `arduino-cli compile
      <repo>/esp32/ArmRobot --build-path <tmp_path>`, timeout 20 menit, skip kalau
      `shutil.which("arduino-cli")` kosong. Output compiler ditampilkan kalau gagal.
    - `tests/test_link.py::test_firmware_constants_match_python`: path diubah ke
      `<repo>/esp32/ArmRobot/ArmRobot.ino`. Root repo dicari dengan naik folder sampai ketemu
      `esp32/`, supaya tes tetap benar sebelum dan sesudah T3.
  - Verifikasi: `.venv\Scripts\python -m pytest -q tests/test_esp32_sketch.py tests/test_link.py`
    → 3 tes gagal (yang diharapkan), tes lain tetap lulus.
  - File: `tests/test_esp32_sketch.py` (baru), `tests/test_link.py`.

- [x] **T2: Pindahkan firmware ke sketch Arduino CLI (GREEN)**
  - Diterima jika: `git mv firmware/src/main.cpp esp32/ArmRobot/ArmRobot.ino`,
    `git rm firmware/platformio.ini`, folder `firmware/` hilang, `esp32/ArmRobot/sketch.yaml`
    ditambahkan (isi sama dengan versi yang sudah dites di plan). Hash `ArmRobot.ino` sama dengan
    hash `main.cpp` lama (`git hash-object`).
  - Tes: 3 tes dari T1 sekarang lulus.
  - Verifikasi: `.venv\Scripts\python -m pytest -q` → 50 lulus (48 lama, termasuk yang dimodifikasi,
    + 2 baru); `arduino-cli compile esp32/ArmRobot` berhasil; `git status` menunjukkan rename.
  - File: `esp32/ArmRobot/ArmRobot.ino`, `esp32/ArmRobot/sketch.yaml`, `firmware/` (dihapus),
    `.gitignore` (baris `firmware/.pio/` dihapus).

- [x] **T3: Pindahkan digital twin ke `digital-twin/`**
  - Diterima jika: `git mv app tests tools config requirements.txt digital-twin/` berhasil dan
    `git status` hanya menunjukkan rename. Komentar path firmware di `app/link.py:4,26` diperbarui
    ke `esp32/ArmRobot/ArmRobot.ino` (komentar saja, tanpa perubahan perilaku).
  - Tes: belum bisa dijalankan dengan venv lama dari lokasi baru (diterima, dilanjutkan di T4).
  - Verifikasi: `git status --short` (hanya `R`), `git diff --stat -M` tanpa perubahan isi selain
    komentar `link.py`.
  - File: `digital-twin/**`.

- [x] **T4: Venv baru di `digital-twin/.venv` dan semua tes hijau**
  - Diterima jika: `py -3.11 -m venv digital-twin\.venv` dan
    `digital-twin\.venv\Scripts\python -m pip install -r digital-twin\requirements.txt` berhasil;
    hanya `opencv-contrib-python` yang terpasang (tidak ada `opencv-python`).
  - Tes: seluruh suite dijalankan dari `digital-twin/`.
  - Verifikasi: `cd digital-twin && .venv\Scripts\python -m pytest -q` → 50 lulus (48 lama +
    `test_sketch_yaml_pins_versions` + `test_esp32_sketch_compiles`); `pip list` dicek untuk OpenCV.
  - File: tidak ada file yang di-commit (`.venv/` sudah di `.gitignore`).

- [x] **T5: Arahkan `.bat` di root ke `digital-twin/`**
  - Diterima jika: `jalankan_simulasi.bat` dan `jalankan_asli.bat` melakukan `cd /d
    "%~dp0digital-twin"` lalu memanggil `.venv\Scripts\python -m app.main …` dengan argumen
    tambahan (`%*`) tetap diteruskan. Line ending tetap CRLF (`.gitattributes`).
  - Tes: `tests/test_launchers.py::test_bat_files_point_to_digital_twin` (baru, ditulis dulu):
    kedua `.bat` merujuk `digital-twin` dan `.venv\Scripts\python -m app.main`, dan path itu ada.
  - Verifikasi: pytest hijau (51); `jalankan_simulasi.bat --demo --no-browser --web-port 8766`
    jalan, lalu UI dicek di browser pada 1920×1080 dan 1366×768; proses tes dihentikan setelahnya.
  - File: `jalankan_simulasi.bat`, `jalankan_asli.bat`, `digital-twin/tests/test_launchers.py`.

- [x] **T6: Hapus PANDUAN dan perbarui dokumen**
  - Diterima jika: tabel hardware PANDUAN §2 (dan detail lain yang dirujuk baseline) dipindah ke
    `specs/000-baseline/spec.md`; `git rm PANDUAN_ARM_ROBOT.md`; CLAUDE.md (Perintah, Arsitektur,
    Aturan, Status), README (Setup, Firmware dengan Arduino CLI + catatan build pertama ~12 menit,
    Struktur) diperbarui.
  - Tes: `tests/test_docs.py::test_no_stale_paths` (baru, ditulis dulu): README, CLAUDE.md, dan
    `specs/000-baseline/spec.md` tidak mengandung `PANDUAN`, `firmware/`, `platformio`, atau
    `pio run`, dan semua tautan Markdown relatif di file itu menunjuk ke file yang ada.
    (Catatan riwayat di spec 001 dan CAPABILITY-MAP dikecualikan.)
  - Verifikasi: pytest hijau (52).
  - File: `CLAUDE.md`, `README.md`, `specs/000-baseline/spec.md`, `PANDUAN_ARM_ROBOT.md` (dihapus),
    `digital-twin/tests/test_docs.py`.

- [x] **T7: Penutupan**
  - Diterima jika: semua kriteria sukses di spec dicentang; status spec → `implemented`;
    perubahan struktur digabung ke baseline (§3.4 dan struktur folder); indeks `specs/README.md`
    diperbarui; jumlah tes di CLAUDE.md disesuaikan; `.venv` lama di root dihapus (setelah dicek
    tidak ada proses yang memakainya).
  - Tes: seluruh suite sekali lagi dari `digital-twin/`.
  - Verifikasi: pytest hijau (52); `git status` rapi. Commit hanya kalau diminta pemilik proyek.
  - File: `specs/001-repo-structure/spec.md`, `specs/000-baseline/spec.md`, `specs/README.md`,
    `CLAUDE.md`.

## Hasil
- Jumlah tes akhir 61 (48 lama + 3 sketch ESP32 + 2 launcher + 8 dokumen). Rencana awal
  menyebut 52; tes ditambah per file dokumen dan satu tes nama folder sketch, tanpa paket baru.
- Tes kompilasi ~2–4 menit (folder build baru setiap kali). Tes cepat: `-k "not compiles"`.

## Perlu dicek manual di hardware (setelah T7)
- Saat board ESP32 tersedia: `arduino-cli upload -p COMx esp32/ArmRobot`, lalu
  `digital-twin\.venv\Scripts\python digital-twin\tools\serial_console.py --port COMx` → `P` → `OK`.
