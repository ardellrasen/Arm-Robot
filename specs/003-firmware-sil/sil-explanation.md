# SIL Explanation

Penjelasan sederhana tentang SIL (software-in-the-loop) untuk proyek Robot Arm ITB Insight.
Detail teknis ada di [spec 003](spec.md) dan [plan 003](plan.md).

SIL itu singkatnya: **menjalankan otak ESP32 di dalam laptop**, supaya kita bisa mengujinya sebelum
ESP32 dan robotnya benar-benar ada.

## Analogi

Bayangkan kita menulis **naskah drama** (kode ESP32). Naskah itu nanti dimainkan di **panggung asli**
(ESP32 fisik + servo).

- **Tanpa SIL (mode `sim`):** naskah kita tidak dimainkan. Kita menyuruh **pemeran pengganti**
  (`VirtualESP32`, tulisan Python) yang *menghafal ulang* naskahnya. Kalau naskah aslinya ada salah
  ketik, pemeran pengganti tidak ikut salah, jadi kesalahannya **tidak ketahuan**.
- **Dengan SIL:** **naskah aslinya** dimainkan, tetapi di **panggung latihan** (laptop). Properti
  panggungnya tiruan (servo dan kabel USB bohongan), tetapi kata-katanya persis naskah kita. Kalau ada
  yang salah di naskah, langsung terlihat saat latihan.

## Apa yang terjadi di balik layar

```
Tangan melambai di depan webcam
        │
        ▼
Webcam + digital twin  ── menghitung sudut ──►  "A 120 60 1"   (perintah yang sama seperti ke ESP32 asli)
        │                                              │
        │                                              ▼
        │                                  ┌───────────────────────────┐
        │                                  │  Program SIL di laptop     │
        │                                  │  = ArmRobot.ino ASLI       │
        │                                  │  + "Arduino tiruan":        │
        │                                  │    • Serial → teks keluar/masuk program
        │                                  │    • millis() → jam laptop  │
        │                                  │    • Servo → hanya mencatat sudut
        │                                  └───────────────────────────┘
        │                                              │
        ◄──────── "OK", "ERR …", dan sudut yang ditulis ke servo ──────┘
        ▼
Model 3D bergerak sesuai sudut yang BENAR-BENAR ditulis firmware
```

Langkahnya:
1. **Kode ESP32 yang sama** (`esp32/ArmRobot/ArmRobot.ino`) dikompilasi dua kali: sekali untuk ESP32
   seperti biasa (Arduino CLI), dan sekali untuk Windows (g++). Untuk Windows, bagian yang hanya ada
   di ESP32 diganti versi tiruan:
   - **Serial:** di ESP32 lewat kabel USB, di laptop lewat teks masuk dan keluar program.
   - **Jam (`millis`):** di ESP32 jam chip, di laptop jam komputer.
   - **Servo:** di ESP32 menggerakkan motor, di laptop hanya **mencatat sudutnya** dan
     melaporkannya ke digital twin.
2. Digital twin **menjalankan program itu** dan mengirim perintah persis seperti ke ESP32 asli lewat
   USB.
3. Firmware asli memproses perintahnya: membatasi kecepatan, menjalankan watchdog, menolak perintah
   rusak, lalu "menulis" sudut ke servo tiruan.
4. Sudut itu dikirim balik ke twin, dan **model 3D bergerak mengikuti keputusan firmware asli**,
   bukan tebakan.

## Dua cara memakainya

| | Untuk apa | Jam |
| --- | --- | --- |
| **Dipakai twin** (`jalankan_sil.bat`) | Melambaikan tangan dan melihat model 3D digerakkan firmware asli secara langsung | Jam nyata, berjalan seperti biasa |
| **Dites otomatis** (pytest) | Komputer menjalankan skenario sendiri: waving 10 detik, kabel "putus", perintah rusak, lalu mengecek hasilnya | Jam "dipercepat": skenario 10 detik selesai dalam sepersekian detik, dan hasilnya selalu sama |

## Apa yang bisa dan tidak bisa ditangkap SIL

| SIL **bisa** menangkap | SIL **tidak bisa** menangkap |
| --- | --- |
| Salah logika di kode ESP32 (parsing, batas sudut, watchdog, kecepatan) | Masalah listrik: arus besar, tegangan turun, ESP32 reset |
| Firmware merespons perintah dengan benar saat tangan bergerak cepat | Servo bergetar (jitter) atau sinyal 3,3 V kurang kuat |
| Perbedaan antara tiruan Python (`VirtualESP32`) dan firmware asli | Waktu pulsa PWM yang sebenarnya di chip ESP32 |
| Firmware tidak crash atau macet saat menerima perintah aneh | Masalah mekanik: menabrak, beban terlalu berat |

Kolom kanan tetap dicek di hardware. Semuanya ada di checklist hardware di [README](../../README.md).

## Kenapa ini berguna

- **Feedback ke kode ESP32 jadi nyata.** Setiap perubahan `ArmRobot.ino` langsung bisa dicoba di
  digital twin dan dites otomatis, tanpa upload ke board.
- **Lebih percaya diri saat hardware datang.** Kalau robot fisik bermasalah, logika firmware sudah
  terbukti benar, jadi yang perlu dicari tinggal masalah listrik atau mekanik.
- **Tiruan Python ikut diperbaiki.** Perbedaan antara `VirtualESP32` dan firmware asli ketahuan dan
  dibetulkan, sebelum tiruan itu dihapus di spec 004 (telemetry).

## Status

SIL sudah tersedia (spec 003 selesai):
- Jalankan dengan `jalankan_sil.bat` (atau `python -m app.main --mode sil` dari `digital-twin/`).
- Tes otomatis: `digital-twin/tests/test_sil_firmware.py` (skenario, termasuk waving 2 Hz selama
  10 detik) dan `digital-twin/tests/test_sil_vs_virtual.py` (firmware asli vs tiruan Python,
  harus identik setiap milidetik).
- Temuan pertama SIL: tiruan Python ternyata berbeda dari firmware dalam waktu tick, pesan `ERR`,
  dan batas panjang baris. Tiruannya sudah diperbaiki.

## Yang perlu dipasang

Hanya satu: **compiler g++** (WinLibs MinGW-w64, sekitar 250 MB, lewat winget). Compiler ini yang
menerjemahkan kode ESP32 supaya bisa berjalan di Windows. Hasil kompilasinya disimpan di
`digital-twin/build/` dan tidak masuk git.
