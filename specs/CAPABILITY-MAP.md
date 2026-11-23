# Peta kemampuan: ESP32 + digital twin dalam satu repo

Status: approved (2026-11-14)
Tanggal: 2026-11-14

Tujuan besar: repo ini berisi **kode ESP32** dan **digital twin** secara terpisah dan jelas.
Digital twin dipakai untuk memberi feedback terhadap kode ESP32 **sebelum hardware robot siap**.
Caranya adalah menjalankan kode ESP32 yang asli di laptop, lalu nanti dengan ESP32 fisik.

| ID modul | Tanggung jawab | Bergantung pada |
| --- | --- | --- |
| `repo-structure` | Pisahkan `esp32/ArmRobot/` (sketch Arduino CLI + `sketch.yaml`) dan `digital-twin/` (Python, web, tes, tools, config). PlatformIO dihapus. | — |
| `firmware-sil` | `ArmRobot.ino` yang asli dikompilasi untuk PC (g++/MinGW-w64 + lapisan Arduino/ESP32Servo tiruan), lalu dijalankan digital twin sebagai "ESP32" lewat stdin/stdout. | repo-structure, servo-mg996r |
| `servo-mg996r` | Base dan lengan diganti MG996R (gripper tetap SG90): pulsa servo, daya, geometri `L`/`H0`, dan model 3D disesuaikan. | repo-structure |
| `firmware-telemetry` | Firmware melaporkan sudut servo yang sedang ditulis dan status watchdog lewat serial (perintah protokol baru). Dipakai di SIL dan nanti di ESP32 fisik. Termasuk **menghapus `VirtualESP32`**. | firmware-sil |
| `dual-arm-servo` | Sendi lengan digerakkan dua MG996R yang dicerminkan di firmware (GPIO 14 + 26), trim dari config, laporan `T` 4 sudut, model 3D dua servo lengan. DOF tetap 3. | firmware-telemetry |
| `twin-diagnostics` | Model 3D digerakkan oleh posisi yang dilaporkan firmware, ditambah panel diagnostik: target vs posisi, ERR, watchdog, kecepatan. | firmware-telemetry, firmware-sil |

Urutan pengerjaan: `001 repo-structure` → `002 servo-mg996r` → `003 firmware-sil` →
`004 firmware-telemetry` → `005 dual-arm-servo` → `006 twin-diagnostics`
(2026-11-23: `dual-arm-servo` disisipkan sebagai 005, diagnostik bergeser ke 006.)

Setiap modul punya spec sendiri: `specs/001-repo-structure/`, `specs/002-servo-mg996r/`, dan
seterusnya. ID modul tidak diganti nama di tengah jalan.

## Keputusan yang sudah diambil (diskusi 2026-11-14)
- Build ESP32 memakai **Arduino CLI** (sama seperti proyek RACING LED), bukan PlatformIO.
- Sketch: `esp32/ArmRobot/ArmRobot.ino`. Board ESP32 DevKit biasa, FQBN `esp32:esp32:esp32`.
- Versi board dan library dikunci lewat `sketch.yaml`.
- Kode ESP32 asli dijalankan di laptop (SIL) **sekarang**, yang berarti memasang MinGW-w64.
- Riset: firmware saat ini **berhasil dikompilasi** dengan Arduino CLI 1.5.1, core esp32 3.3.12,
  dan ESP32Servo 3.2.1. Pemakaian flash 21%, RAM 6%.

## Jawaban diskusi 2026-11-14
- Telemetry "posisi" = sudut yang sedang ditulis firmware ke servo, tanpa sensor (7a).
- Servo base dan lengan diganti dari MG90S ke **MG996R** (perubahan hardware, dibahas di spec sendiri).
- 6a: urutan SIL sebelum telemetry **disetujui**.
- 8b: `VirtualESP32` **dihapus** setelah SIL ada (lihat catatan urutan di bawah).
- MG996R: base + lengan jadi MG996R, gripper tetap SG90 (Aa). PSU belum ditentukan (B belum).
  Ukuran lengan `L`/`H0` ikut berubah dan akan diukur (Ca). Spec MG996R dikerjakan **sesudah 001,
  sebelum SIL** (Da).

## Catatan urutan
- `VirtualESP32` punya dua peran: perangkat di mode simulasi (digantikan SIL) dan bayangan posisi
  di mode asli (digantikan telemetry). Karena itu, penghapusannya masuk ke spec 004, setelah
  keduanya ada. Konsekuensi yang sudah diterima: mode simulasi selalu butuh hasil kompilasi g++.
