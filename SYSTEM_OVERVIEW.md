# System Overview

Gambaran seluruh sistem Robot Arm ITB Insight: apa saja bagiannya, di mana letaknya, dan bagaimana
semuanya saling terhubung. Cara pakai ada di [README](README.md). Spesifikasi lengkap ada di
[baseline spec](specs/000-baseline/spec.md).

Sistem ini terdiri dari **tujuh lapisan**. Hanya sebagian yang ada di dalam repo.

```
                 ┌──────────────────────── REPO (git) ────────────────────────┐
  Proses SDD ──► │ 1. Dokumen   2. Kode   3. Konfigurasi   4. Tes   5. Aset     │
                 └─────────────────────────────────────────────────────────────┘
                          ▲ dijalankan oleh                     ▼ dipasang ke
                 6. Tool & lingkungan di laptop        7. Hardware fisik
```

## 1. Dokumen — "apa yang dibangun dan kenapa"

| Dokumen | Isi | Untuk siapa |
| --- | --- | --- |
| [README.md](README.md) | Cara pakai, setup, wiring, checklist hardware | Manusia (pengembang, perakit, tim pameran) |
| [CLAUDE.md](CLAUDE.md) | Aturan kerja, perintah, arsitektur, status | Claude (asisten AI) |
| [specs/000-baseline/spec.md](specs/000-baseline/spec.md) | **Sumber kebenaran**: sistem seperti adanya sekarang, termasuk hardware dan BOM | Semua |
| [specs/](specs/README.md) `NNN-…/` (`spec.md`, `plan.md`, `tasks.md`) | Riwayat setiap perubahan: alasan, rencana, langkah | Pengembang |
| [specs/CAPABILITY-MAP.md](specs/CAPABILITY-MAP.md) | Peta modul dan urutan pengerjaan (001 → 005) | Pengembang |
| [SIL Explanation](specs/003-firmware-sil/sil-explanation.md) | Penjelasan SIL dengan bahasa sederhana | Siapa pun |
| [esp32/wiring.svg](esp32/wiring.svg) | Skematik wiring | Perakit |
| [digital-twin/app/web/DESIGN.md](digital-twin/app/web/DESIGN.md) | Aturan desain UI | Pengembang UI |
| `SYSTEM_OVERVIEW.md` (dokumen ini) | Gambaran semua lapisan sistem | Siapa pun |

## 2. Kode — "yang benar-benar berjalan"

| Bagian | Lokasi | Bahasa | Berjalan di |
| --- | --- | --- | --- |
| **Firmware** (otak robot) | `esp32/ArmRobot/ArmRobot.ino` | C++ (Arduino) | ESP32, dan juga di laptop lewat SIL (spec 003) |
| **Digital twin, logika** (kamera → tangan → sudut → perintah) | `digital-twin/app/*.py` | Python | Laptop |
| **Digital twin, tampilan** (model 3D, panel) | `digital-twin/app/web/` | HTML/CSS/JavaScript | Browser di laptop |
| **Tools** (console serial, kalibrasi servo) | `digital-twin/tools/` | Python | Laptop |
| **Lapisan SIL** (Arduino tiruan) | `digital-twin/sil/` + `digital-twin/app/sil.py` | C++ | Laptop |
| **Shortcut** | `jalankan_simulasi.bat`, `jalankan_sil.bat`, `jalankan_asli.bat` | Batch Windows | Laptop |

Alur data utama:

```
webcam → tracker (MediaPipe) → controller (filter → mapping → state machine → servo map)
       → link → ESP32 (USB serial) atau firmware asli di laptop (SIL / simulasi)
       ← laporan status firmware (T / INFO) → model 3D, panel, dan jendela Serial monitor
       → telemetri → server web → model 3D dan panel di browser
```

## 3. Konfigurasi — "angka dan pengaturan, bukan logika"

| File | Mengatur |
| --- | --- |
| `digital-twin/config/config.yaml` | Angka fisik dan kalibrasi: port, `L`/`H0`, batas servo, mapping tangan, UI |
| `esp32/ArmRobot/sketch.yaml` | Versi board, core, dan library ESP32 yang dikunci |
| `digital-twin/requirements.txt` | Paket Python (MediaPipe, OpenCV, pyserial, …) |
| `digital-twin/package.json` | Penanda modul untuk Node (tanpa dependensi) |
| `.gitignore`, `.gitattributes` | File yang tidak masuk git, dan format akhir baris |
| `skills-lock.json` | Skill SDD yang dipakai Claude |

## 4. Tes — "bukti bahwa kode benar"

| Jenis | Lokasi | Menguji |
| --- | --- | --- |
| pytest | `digital-twin/tests/*.py` | Logika Python, tiruan firmware, server web, dokumen, `.bat` |
| Kompilasi ESP32 | `digital-twin/tests/test_esp32_sketch.py` | Firmware bisa dibangun untuk ESP32 |
| Tes Node | `digital-twin/tests/js/*.test.mjs` | Logika JavaScript murni (ukuran dan tata letak model 3D) |
| Tes SIL | `digital-twin/tests/test_sil_*.py` | **Perilaku firmware asli** di laptop (skenario, termasuk waving 2 Hz) |

Semua tes dijalankan dengan satu perintah dari `digital-twin/`: `.venv\Scripts\python -m pytest -q`.

## 5. Aset — "bahan pendukung yang disertakan"

- **Three.js** (`digital-twin/app/web/vendor/`): mesin 3D di browser.
- **Font IBM Plex** (`digital-twin/app/web/fonts/`).

Keduanya disimpan di repo supaya UI tetap jalan **tanpa internet** di pameran.

## 6. Tool dan lingkungan di laptop (tidak ada di repo)

| Tool | Fungsi |
| --- | --- |
| Python 3.11 + venv (`digital-twin/.venv`) | Menjalankan digital twin dan tes |
| Arduino CLI + cache core/library ESP32 | Membangun dan meng-upload firmware |
| Node.js | Menjalankan tes JavaScript |
| g++ 16 / WinLibs MinGW-w64 (winget) | Membangun firmware untuk SIL |
| Browser (Edge/Chrome) | Menampilkan UI |
| Git + GitHub | Riwayat dan backup kode |
| Claude Code + skill SDD | Asisten pengembangan dengan alur spec → plan → tasks |

File yang **dihasilkan otomatis** dan tidak masuk git: `digital-twin/.venv/`, `digital-twin/build/`,
dan `__pycache__/`.

## 7. Hardware fisik

| Kelompok | Komponen |
| --- | --- |
| Otak | ESP32 DevKit V1 + kabel USB data |
| Penggerak | 2× MG996R (base, lengan), 1× SG90 (gripper) |
| Daya | Adaptor 12 V 5 A, saklar, XL4016 (5,5 V), kapasitor, terminal blok, kabel 18–20 AWG |
| Sinyal | Resistor 330 Ω, breadboard, kabel jumper |
| Sensor | Webcam |
| Komputer | Laptop (menjalankan digital twin) |
| Badan robot | Pelat, bracket, lengan, gripper (**belum dibuat**, jadi `L`/`H0` masih perkiraan) |

Daftar lengkap dengan spesifikasi dan jumlah ada di BOM, [baseline spec §2](specs/000-baseline/spec.md).

## Proses yang mengikat semuanya: SDD

Setiap perubahan mengikuti alur **diskusi → spec → plan → tasks → kode + tes** (aturan lengkap di
[CLAUDE.md](CLAUDE.md) dan [specs/README.md](specs/README.md)).

- **Dokumen** menjelaskan *kenapa*.
- **Kode** menjalankan *apa*.
- **Tes** membuktikan *bahwa itu benar*.

Hardware menjadi tahap terakhir, karena logikanya sudah diuji lebih dulu lewat simulasi dan lewat
SIL (spec 003).
