# CLAUDE.md — Robot Arm ITB Insight

Lengan robot meja 3 sendi (4 servo) yang mengikuti gestur tangan dari webcam, untuk pameran ITB Insight.
Tangan kiri–kanan → base (yaw), naik–turun → lengan (pitch), cubit → gripper.

- **Spec sistem saat ini (sumber kebenaran):** [specs/000-baseline/spec.md](specs/000-baseline/spec.md).
  Indeks semua spec: [specs/README.md](specs/README.md).
- **Cara pakai untuk manusia:** [README.md](README.md).
- **Desain UI:** [digital-twin/app/web/DESIGN.md](digital-twin/app/web/DESIGN.md).

Repo berisi dua bagian:
- **`esp32/ArmRobot/`**: firmware ESP32 (`ArmRobot.ino`) + `sketch.yaml` (Arduino CLI; board, core,
  dan library dikunci). Arduino CLI adalah satu-satunya cara build.
- **`digital-twin/`**: aplikasi laptop (`app/`, `tests/`, `tools/`, `config/`, `requirements.txt`,
  venv di `digital-twin/.venv`). Path `app/…`, `tests/…`, `tools/…`, `config/…` di dokumen ini
  relatif terhadap `digital-twin/`.

## Spec Driven Development (WAJIB)

Proyek ini mengikuti SDD. Skill yang dipakai ada di `.claude/skills/` (dari
`addyosmani/agent-skills`, tercatat di `skills-lock.json`): `spec-driven-development`,
`planning-and-task-breakdown`, `test-driven-development`, `incremental-implementation`.
Aturan di bawah ini **mengalahkan** konvensi default skill tersebut kalau keduanya berbeda.

1. **Setiap permintaan baru yang mengubah perilaku kode harus berdasarkan spec** di
   `specs/NNN-nama-pendek/spec.md` (template: `specs/_template/`). Kalau belum ada spec,
   jangan menulis kode. Mulailah dengan diskusi.
   - **Pengecualian:** perubahan yang hanya menyentuh dokumen atau teks dan tidak mengubah
     perilaku (README, komentar, CLAUDE.md, typo di teks) boleh tanpa spec.
   - Perubahan pada fitur yang sudah ada = spec baru yang merujuk bagian
     `000-baseline/spec.md`. Jangan mengedit baseline sebelum perubahannya `implemented`.
2. **Diskusi dulu, tanpa asumsi.** Sebelum dan selama menulis spec, daftar semua asumsi dan
   pertanyaan, lalu tanyakan ke pemilik proyek (pakai AskUserQuestion). Jangan mengisi celah
   kebutuhan dengan tebakan. Spec baru boleh berstatus `approved` hanya kalau
   "Pertanyaan terbuka" sudah kosong **dan** pemilik proyek menyetujuinya secara eksplisit.
3. **Gerbang per fase, satu fase per giliran:** spec → (setuju) → riset + `plan.md` → (setuju) →
   `tasks.md` → (setuju) → implementasi. Setelah menulis spec, plan, atau tasks, **berhenti** dan
   minta persetujuan. Jangan lanjut ke fase berikutnya di giliran yang sama.
4. **Riset sebelum plan.** Bagian "Riset" di `plan.md` wajib diisi: kode yang terdampak
   (path:baris), pola yang sudah ada, referensi luar (dokumentasi/datasheet), dan alternatif
   yang dipertimbangkan. Plan dan tasks disimpan di folder spec yang sama
   (`specs/NNN-…/plan.md` dan `tasks.md`), **bukan** di `tasks/plan.md` / `tasks/todo.md`.
5. **Setiap kode wajib ada tesnya (TDD).** Tulis tes yang gagal dulu, baru kodenya.
   - Python → pytest di `tests/`.
   - JavaScript UI → pisahkan logika murni ke modul tanpa import `three` (contoh:
     `app/web/js/robot_dims.js`), lalu tes dengan `node --test` di `tests/js/*.test.mjs` (Node sudah
     terpasang, **tanpa paket npm baru**). `tests/test_js.py` menjalankannya dari pytest.
     `digital-twin/package.json` hanya penanda modul ES; jangan tambah dependensi di sana.
     Tampilan dicek di browser (1920×1080 dan 1366×768).
   - Firmware C++ → tulis skenario di `tests/test_sil_firmware.py` (firmware **asli** lewat SIL,
     jam manual `#ADV <ms>`; `SilRun.replies` / `.telemetry` / `.info` memisahkan balasan dari
     laporan `T`/`INFO`). Sketch dikompilasi oleh `test_esp32_sketch_compiles` (Arduino CLI).
     Kalau firmware sengaja diubah, perbarui `FIRMWARE_SHA256` di `tests/test_sil_build.py`.
     Tidak ada lagi tiruan firmware dalam Python (`VirtualESP32` dihapus di spec 004).
   - Tes controller/web/link tanpa hardware memakai `tests/fakes.py::FakeLink` (bukan tiruan
     firmware: posisi = target, baris masuk diatur tes).
   - Kode tanpa tes tidak dianggap selesai. Satu task = kode + tes + `pytest` hijau.
6. **Implementasi bertahap:** kerjakan satu task dari `tasks.md`, verifikasi, centang, lalu
   lanjut. Ide baru yang muncul di tengah jalan dicatat di "Di luar cakupan" pada spec, bukan
   langsung dikerjakan.
7. **Penutupan:** setelah semua task selesai, ubah status spec menjadi `implemented`, gabungkan
   perubahan ke `000-baseline/spec.md`, perbarui indeks `specs/README.md` dan README, lalu
   sebutkan apa yang perlu dicek manual di hardware.

## Perintah

Perintah Python dijalankan dari folder `digital-twin/`. Python memakai venv 3.11 di
`digital-twin/.venv`. Python sistem adalah 3.14, yang tidak didukung MediaPipe, jadi jangan dipakai.

```bash
py -3.11 -m venv .venv && .venv\Scripts\python -m pip install -r requirements.txt   # setup sekali
.venv\Scripts\python -m pytest -q                                   # semua tes, harus lulus (~2–3 menit)
.venv\Scripts\python -m pytest -q -k "not compiles"                 # tes cepat tanpa kompilasi ESP32
node --test "tests/js/*.test.mjs"                                   # tes JS saja (pytest juga menjalankannya)
.venv\Scripts\python -m app.main --mode sim --demo                  # simulasi, tangan virtual otomatis
.venv\Scripts\python -m app.main --mode sil --demo                  # firmware ESP32 asli di laptop (butuh g++)
.venv\Scripts\python -m app.main --mode sim --mouse                 # simulasi, mouse = tangan
.venv\Scripts\python -m app.main --mode sim                         # simulasi + webcam
.venv\Scripts\python -m app.main --mode real                        # robot asli (port otomatis, atau --port COM5)
.venv\Scripts\python -m app.main --ui opencv --no-window --frames 60 --snapshot out.png   # cek UI lama tanpa jendela
.venv\Scripts\python tools\serial_console.py --mock                 # console protokol (tanpa hardware)
.venv\Scripts\python tools\calibrate_servo.py --mock                # latihan kalibrasi
```

Firmware, dijalankan dari root repo (Arduino CLI 1.5.1 sudah terpasang):

```bash
arduino-cli compile esp32/ArmRobot                                  # build pertama ~12 menit, berikutnya ~20 detik
arduino-cli upload -p COM5 esp32/ArmRobot                           # upload ke ESP32 fisik
```

Shortcut di root: `jalankan_simulasi.bat` / `jalankan_sil.bat` / `jalankan_asli.bat` (masuk ke
`digital-twin/`, argumen tambahan diteruskan).

SIL (spec 003): g++ dari WinLibs (`winget install --id BrechtSanders.WinLibs.POSIX.UCRT --exact`).
`app/sil.py` mencari g++ di PATH lalu di folder paket WinGet, dan membangun
`digital-twin/build/sil/arm_robot_sil.exe` dari `ArmRobot.ino` + `digital-twin/sil/` hanya kalau
sumbernya berubah. Program SIL: `--clock real` (dipakai `SilLink`) atau `--clock manual` (tes).

Untuk menguji UI web tanpa membuka browser otomatis, pakai `--no-browser`. Saat menguji, pakai
`--web-port 8766`, karena pengguna sering sedang menjalankan aplikasinya sendiri di port 8765.
Jangan mematikan proses milik pengguna, dan jangan kirim perintah `quit` ke port 8765.

## Arsitektur

```
sources.py (Camera/Video/Mouse) → tracker.py (MediaPipe → HandFeatures)
  → controller.py (filter → mapping → state machine → servo_map → link) → Telemetry
  → web_server.py (SSE /events, MJPEG /stream.mjpg, POST /api/cmd) → app/web/ (Three.js)
  → atau ui.py (jendela OpenCV lama, --ui opencv)
link.py: SilLink (mode sim/sil: firmware asli di laptop) | SerialLink (pyserial, auto-reconnect, port otomatis)
         → laporan T firmware (telemetry.py) → posisi model 3D; semua baris → LinkBase.traffic → /serial
```

- **Logika pure, punya unit test:** `kinematics.py`, `mapping.py`, `servo_map.py`, `filters.py`, `state.py`.
- **`controller.py`** berisi seluruh logika per frame dan tidak tergantung UI. Kedua UI hanya memanggil
  `Controller.step()`. Jangan memindahkan logika kontrol ke `main.py` atau ke JavaScript.
- **Laporan status firmware (spec 004):** `T <posisi> | <target> | AKTIF|TAHAN|PULANG` (saat berubah
  maks 10×/detik + 1×/detik), `INFO terhubung/terputus`, `T 0/1`. `app/telemetry.py` memparse;
  `LinkBase.last_status` menyimpan laporan terakhir dan `estimated_position()` memakainya (None
  sebelum ada laporan → controller memakai target). Laporan basi > 2 s → terputus.
- **`LinkBase.traffic`**: 500 baris terakhir (tx/rx/sys) untuk jendela Serial monitor
  (`/serial` SSE, `monitor.html`). Perintah manual (`cmd: "serial"`) hanya dikirim saat IDLE/ESTOP
  (`main.handle_manual_serial`).
- **`ports.py`**: `serial.port: auto` → cari ESP32 dari VID:PID chip USB (CP2102/CH340/CH9102).
- **`link.py` → `SilLink`** menjalankan program SIL sebagai proses anak (stdin/stdout = serial).
  Dipakai mode `sim` (dengan cabut kabel virtual `U`) dan `sil`. Laporan `POS` di stderr hanya
  untuk tes SIL.
- **`digital-twin/sil/`**: `Arduino.h`/`ESP32Servo.h` tiruan + `sil_main.cpp` yang meng-`#include`
  `ArmRobot.ino` apa adanya. Kalau firmware memakai API Arduino baru, tambahkan tiruannya di sini.
- **`app/web/`** sepenuhnya offline. Three.js r160 dan font IBM Plex ada di `vendor/` dan `fonts/`,
  dimuat lewat importmap tanpa bundler. Jangan menambah CDN.
- **`twin.js`** membangun model 3D secara prosedural dari `geometry.L` / `H0`, bukan dari file CAD.
  Ukuran servo (MG996R/SG90) dan tata letak bagian statis diambil dari `robot_dims.js` (punya tes).
  Koordinat robot (x maju, y kiri, z atas) dipetakan ke three sebagai (x, z, −y).

## Keputusan yang menyimpang dari spesifikasi asli

1. **UI utama = web (Three.js digital twin)**, bukan jendela OpenCV (`ui.backend: web`).
   `ui.py` tetap ada sebagai cadangan dan harus tetap jalan.
2. **Perintah serial tambahan `G <open> <close>`** (balasan `OK`): sudut gripper dikirim dari
   `config.yaml` saat terhubung, supaya config tetap jadi satu-satunya sumber kalibrasi.
3. **E-STOP terkunci (latched):** robot diam sampai Space atau tombol ditekan lagi, lalu masuk IDLE.
   Di spesifikasi asli E-STOP langsung ke IDLE, padahal IDLE langsung berubah ke LIVE begitu ada
   tangan, jadi tombol darurat tidak akan berguna.
4. **Mode dipilih dengan `--mode sim|sil|real`** (`--mock` = alias sim), dengan default dari
   `serial.mock` (saat ini `true`). Sumber input tambahan: `--mouse` dan `--demo`.
5. **OpenCV:** pakai `opencv-contrib-python` (bawaan MediaPipe), jangan pasang `opencv-python`
   juga karena keduanya bentrok. MediaPipe di-pin di 0.10.21 karena versi baru menghapus `mp.solutions`.
6. **Server web memakai socket eksklusif** (`SO_EXCLUSIVEADDRUSE` di Windows), supaya instance kedua
   gagal dengan pesan jelas, bukan diam-diam ikut memakai port yang sama.
7. **Protokol tambahan `T 0/1` + laporan `T`/`INFO`** (spec 004) dan **port otomatis** (`serial.port: auto`).
8. **Sendi lengan digerakkan dua MG996R berhadapan** (spec 005): kiri GPIO 14, kanan GPIO 26 (dilihat dari
   depan). Firmware menulis kanan = `180 − lengan + trim`; aplikasi tetap mengirim `A b l g`. Perintah
   tambahan `K <trim>` (−15..15) dikirim dari `servos.lengan2.trim` saat terhubung. Laporan `T` jadi
   4 sudut (`T b l g l2 | b l g l2 | status`); `app/telemetry.py` tetap membaca format lama.

## Aturan yang wajib dijaga

- **3 sendi, 4 servo.** Sendi lengan digerakkan dua servo yang dicerminkan di firmware (spec 005).
  Jangan menambah sendi, IK multi-link, atau estimasi kedalaman.
- **Parameter fisik hanya lewat `config/config.yaml`.** Setiap kunci baru harus ditambahkan juga
  ke dataclass dan `validate()` di `app/config.py`, karena kunci yang tidak dikenal akan ditolak.
- **Clamp dua kali:** di Python (`servos.*.min/max`) **dan** di firmware (`MIN_DEG/MAX_DEG`).
- **Firmware = satu-satunya sumber perilaku.** Simulasi menjalankan firmware asli (SIL), jadi tidak
  ada tiruan Python yang perlu disinkronkan. Kalau firmware memakai API Arduino baru, tambahkan
  tiruannya di `digital-twin/sil/include/`. Format laporan `T` dipakai aplikasi: kalau diubah,
  ubah juga `app/telemetry.py`.
- **SIL tidak mengubah firmware.** Jangan menyalin isi `.ino` ke file lain, dan jangan memasukkan
  `digital-twin/build/` ke git.
- **Semua fitur harus bisa dijalankan tanpa hardware** (`--mode sim`) dan dengan `--video <file>`.
- **Bahasa:** komentar dan teks UI dalam Bahasa Indonesia. Nama variabel dan fungsi dalam Inggris.
- **Dependensi:** jangan tambah yang berat (ROS, PyTorch, framework web) tanpa bertanya.
  Server web sengaja hanya memakai library standar Python.
- **Kalau mengubah UI:** ikuti token dan prinsip di `app/web/DESIGN.md`, yaitu abu netral, warna
  hanya untuk status, satu keluarga font (IBM Plex Sans), tanpa glow/neon/kaca, tanpa label
  huruf kapital berjarak, dan sentence case. Setelah itu cek di browser pada 1920×1080 **dan** 1366×768.
- **Setelah perubahan:** jalankan `pytest`, perbarui README kalau perilaku atau perintah berubah,
  dan sebutkan apa yang perlu dicek manual di hardware.

## Status

- Detail status dan celah yang diketahui: `specs/000-baseline/spec.md` §4 dan §7.
- M1–M6 sudah diimplementasikan dan dites di simulasi. **Belum pernah dites di hardware asli.**
- Hardware: base MG996R, lengan 2× MG996R berhadapan (GPIO 14 + 26), gripper SG90, daya 12 V 5 A →
  XL4016 5,5 V. PCB matrix: `esp32/pcb-matrix-layout.svg`. Skematik di
  `esp32/wiring.svg`, BOM di baseline §2. `L`/`H0` di config masih perkiraan (15 / 10 cm).
- Logika JS UI selain `robot_dims.js`, `mode_text.js`, `monitor_model.js`, dan `fw_text.js` belum punya tes otomatis (utang tes; harus lewat spec sendiri).
- Firmware berhasil dikompilasi dengan Arduino CLI (flash 21%, RAM 6%), tetapi belum pernah
  diunggah ke ESP32 fisik. Perilakunya sudah dites lewat SIL (spec 003), termasuk waving 2 Hz.
- Spec 004 (telemetry + jendela Serial monitor + port otomatis) selesai; `VirtualESP32` dihapus.
  Spec 005 (lengan dua MG996R dicerminkan, GPIO 14 + 26) selesai di simulasi; firmware-nya belum
  punya skenario SIL baru (keputusan pemilik proyek: dites di hardware). Berikutnya: 006 diagnostik.
- M7 (record & playback) belum dikerjakan. Ini opsional, jadi kerjakan hanya kalau diminta.
  `recording.*` di config sudah disiapkan.
- Belum diputuskan: ukuran final `L`/`H0` dan bentuk gripper, serta rentang sudut aman secara mekanik.
- Repo: https://github.com/ardellrasen/Arm-Robot (public, branch `main`).
