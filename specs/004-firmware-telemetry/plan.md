# Plan 004: Telemetry firmware + serial monitor

Spec: [spec.md](spec.md) (approved 2026-11-22)
Status: approved (2026-11-22)

## Riset

**Firmware** (`esp32/ArmRobot/ArmRobot.ino`):
- Watchdog berpindah keadaan di `servoTick()` (`:154-170`): AKTIF→TAHAN (`:156-159`) dan
  TAHAN→PULANG (`:160-163`). Perintah `A` mengubah keadaan ke AKTIF di `handleLine()` (`:91-104`).
  Ini titik yang tepat untuk `INFO terputus` dan `INFO terhubung`.
- `loop()` (`:192-200`) adalah tempat laporan `T` diperiksa setiap putaran, setelah tick.
- Perintah satu huruf dicek dengan pola `single && cmd == 'X' && n == …` (`:91-131`). `T 0/1`
  mengikuti pola yang sama.
- Panjang laporan terpanjang `T 160 160 180 | 160 160 180 | PULANG` = 37 karakter + `\r\n`.
  Pada 10 laporan per detik ≈ 0,4 KB/s, jauh di bawah 115200 baud (≈ 11,5 KB/s). Buffer TX
  HardwareSerial ESP32 tidak akan penuh, jadi `Serial.println` tidak menahan loop.
- `snprintf` tersedia di core ESP32 (`Arduino.h` menyertakan `stdio.h`). `Arduino.h` tiruan SIL
  perlu menambahkan `<cstdio>`.

**Aplikasi** — pemakai `VirtualESP32` / `MockLink` / `FirmwareParams` / `shadow` (hasil grep):
- `app/link.py` (definisi, `LinkBase.shadow`, `MockLink`, `make_link`), `app/sil.py:89-117`
  (`run_virtual_script`), `app/main.py:21,104,162` (`isinstance(link, MockLink)` untuk cabut kabel).
- `tools/serial_console.py:4,20,25,91` (`--mock` memakai `VirtualESP32`), `tools/calibrate_servo.py`
  (`make_link(…, "sim")`).
- Tes: `test_link.py` (tes `VirtualESP32` + tes konstanta), `test_serial_link.py`, `test_web.py`
  (controller + `MockLink`), `test_sil_vs_virtual.py`.
- `controller.py:109,117` memakai `link.estimated_position()` untuk posisi model 3D dan saat E-STOP.
- `web_server.py`: SSE `/events` (telemetri ~30 Hz) dan `POST /api/cmd` dengan daftar perintah yang
  diizinkan (`:29`). Tambahan monitor mengikuti pola SSE yang sama.
- `config.py:20` `port: str = "COM5"`, `validate()` (`:150`).

**pyserial 3.5:** `serial.tools.list_ports.comports()` memberi `device`, `vid`, `pid`, `description`
di Windows. Chip USB-serial ESP32 DevKit V1 yang umum: CP2102 (VID 0x10C4, PID 0xEA60), CH340
(0x1A86:0x7523), CH9102 (0x1A86:0x55D4).

**Pengecekan port sekarang:** belum ada port COM sama sekali (ESP32 belum dicolok).

**Alternatif yang dipertimbangkan**
| Opsi | Keputusan |
| --- | --- |
| Laporan dalam JSON | Ditolak: lebih panjang dan sulit dibaca di Serial Monitor (spec 4a) |
| Laporan per tick (50/detik) | Ditolak: spec membatasi 10/detik |
| Serial monitor dalam halaman utama | Ditolak oleh pemilik proyek. Dipakai `monitor.html` di jendela terpisah |
| Data monitor ikut SSE `/events` | Ditolak: halaman utama ikut menerima data yang tidak dipakainya. Dipakai SSE `/serial` sendiri |
| Aturan "hanya saat Siaga/Dihentikan" dicek di browser saja | Ditolak: bisa dilewati. Dicek di loop utama Python, browser hanya menampilkan |
| Mempertahankan `VirtualESP32` untuk mode sim | Ditolak (spec 7b). Mode sim memakai SIL |
| Tes controller/web memakai SIL | Ditolak: tes jadi butuh g++. Dipakai `FakeLink` kecil di tes (posisi = target, tanpa logika firmware) |
| Deteksi port lewat nama ("Silicon Labs") | Ditolak: bergantung bahasa/driver. Dipakai VID:PID |

## Pendekatan

1. **Firmware:**
   - Konstanta `TELEMETRY_MIN_MS = 100`, `TELEMETRY_HEARTBEAT_MS = 1000`, variabel `telemetryOn = true`.
   - `reportStatus()` membentuk `T b l g | tb tl tg | AKTIF|TAHAN|PULANG` dengan `snprintf`.
   - `maybeReport(now)` di `loop()`: kirim kalau (ada perubahan **dan** ≥ 100 ms sejak laporan
     terakhir) **atau** ≥ 1000 ms sejak laporan terakhir.
   - `INFO terhubung` di `handleLine()` saat `A` diterima dan keadaan sebelumnya bukan AKTIF.
     `INFO terputus` di `servoTick()` saat AKTIF→TAHAN. Keduanya hanya kalau `telemetryOn`.
   - `T 0/1` → `OK`, nilai lain → `ERR T harus 0 atau 1`.
2. **SIL:** `Arduino.h` tiruan menambahkan `<cstdio>`. `SilRun` dipisah menjadi `replies` (tanpa
   `T`/`INFO`), `telemetry` (baris `T` yang sudah diparse + waktu), dan `info`. Laporan `POS` tetap
   ada untuk membuktikan bahwa posisi di `T` sama dengan sudut yang ditulis ke servo.
3. **Parser + link (`app/link.py`):**
   - `parse_telemetry(line)` → `(pos, target, status)` atau `None`.
   - `LinkBase` menyimpan laporan terakhir dan waktunya. `estimated_position()` = posisi laporan
     terakhir, atau `None` sebelum ada laporan (controller memakai target sebagai cadangan).
   - Laporan basi > 2 s (dan telemetry tidak sedang dimatikan dengan `T 0`) → `connected = False`,
     status "ESP32 tidak melapor > 2 s".
   - `LinkBase.traffic`: riwayat 500 baris terakhir `(seq, waktu, arah, teks)` untuk monitor, termasuk
     `A` dan `T`. `LinkBase.log` (halaman utama) tanpa `A` dan `T`.
   - `send_manual(line)` mengirim satu baris apa adanya.
   - `VirtualESP32`, `FirmwareParams`, `MockLink`, `shadow` dihapus.
   - `SilLink` membaca laporan `T` lewat jalur yang sama dengan `SerialLink` (stdout). Fitur
     "cabut kabel" simulasi (`U`) dipindah ke `SilLink`.
   - `make_link`: `sim` → `SilLink` (label SIMULASI), `sil` → `SilLink` (label SIL), `real` → `SerialLink`.
4. **Port otomatis (`app/ports.py`):** `find_esp32_ports(comports)` (fungsi murni, VID:PID di atas).
   `SerialLink` memakai port tetap atau, kalau `auto`, mencari ulang setiap mencoba menyambung.
   `config.yaml` default `serial.port: "auto"`.
5. **Server web + loop utama:**
   - `WebHub.push_serial(entries)` + SSE `/serial` (riwayat 200 baris saat dibuka, lalu baris baru +
     keadaan robot untuk mengaktifkan kotak isian).
   - `POST /api/cmd {"cmd": "serial", "line": "…"}` (≤ 63 karakter). Loop utama mengirimnya lewat
     `link.send_manual()` hanya kalau keadaan IDLE/ESTOP. Kalau ditolak, baris "ditolak: robot aktif"
     masuk ke `traffic`.
6. **UI:**
   - Tombol "Serial monitor" di bilah atas `index.html` → `window.open("monitor.html", …)`.
   - `monitor.html` + `js/monitor.js` (tampilan) + `js/monitor_model.js` (logika murni: format baris,
     batas 2000 baris, jeda gulir, boleh kirim atau tidak berdasarkan keadaan).
   - Teks per mode di `mode_text.js` tetap dipakai.
7. **Tools:** `serial_console.py --mock` menjalankan program SIL secara interaktif.
   `calibrate_servo.py --mock` memakai `make_link(cfg, "sim")` (SIL).
8. **Tes yang dihapus/diubah:** `test_sil_vs_virtual.py` dan tes `VirtualESP32` di `test_link.py`
   dihapus (pembandingnya sudah tidak ada). `test_firmware_constants_match_python` dihapus karena
   `FirmwareParams` tidak ada lagi. Perilaku firmware dijaga langsung oleh tes SIL.
   `FIRMWARE_SHA256` di `test_sil_build.py` diperbarui. Tes controller/web memakai `FakeLink`.

## Urutan & dependensi
T1 firmware telemetry (tes SIL dulu) → T2 parser + `LinkBase` memakai laporan `T` → T3 hapus
`VirtualESP32`, mode sim lewat SIL, tools → T4 port otomatis → T5 monitor: server + perintah manual →
T6 monitor: UI → T7 dokumen + penutupan. T4 tidak bergantung pada T2–T3, tetapi dikerjakan berurutan.

## Risiko
| Risiko | Mitigasi |
| --- | --- |
| Laporan `T` menahan loop di ESP32 asli | 0,4 KB/s jauh di bawah kapasitas serial. Dicek di hardware tahap 1 dengan `--verbose` |
| Tes SIL lama gagal karena stdout sekarang berisi `T`/`INFO` | `SilRun.replies` memisahkan balasan dari laporan. Tes lama diperbarui seperlunya |
| Mode sim butuh g++ di laptop lain | Pesan jelas + langkah pasang di README (konsekuensi yang sudah diterima) |
| Port otomatis memilih perangkat lain dengan chip sama | Semua kandidat dicatat di log. `--port` tetap bisa memaksa |
| Perintah manual saat E-STOP langsung ditimpa keep-alive aplikasi | Dicatat di README dan teks bantuan monitor: perintah gerak manual paling jelas dicoba saat Siaga |
| Antivirus / izin jendela pop-up browser | Jendela dibuka dari klik tombol (tidak diblokir browser) |

## Checkpoint verifikasi
- T1: tes SIL telemetry hijau, kompilasi ESP32 berhasil, flash/RAM dicatat.
- T2–T3: seluruh pytest hijau tanpa `VirtualESP32`. `jalankan_simulasi.bat --demo` dan
  `jalankan_sil.bat --demo` jalan.
- T4: tes dengan daftar port palsu hijau.
- T5–T6: jendela monitor dicek di browser (1920×1080 dan 1366×768), perintah manual terkirim saat
  Siaga dan ditolak saat Aktif.
- T7: seluruh pytest hijau.

## Perlu dicek di hardware (tahap 1, ESP32 saja)
- Upload firmware baru. Serial Monitor Arduino (aplikasi mati): `READY`, laporan `T … | PULANG` tiap
  1 detik. Ketik `A 100 90 0` → `INFO terhubung` dan laporan bergerak, lalu `INFO terputus` 1 detik
  kemudian. `T 0` menghentikan laporan.
- `jalankan_asli.bat --verbose` tanpa `--port`: port ditemukan otomatis, jendela Serial monitor
  menampilkan aliran `A` dan `T`, model 3D mengikuti laporan firmware.
- Cabut USB → UI terputus. Colok lagi → tersambung otomatis (termasuk kalau nomor COM berubah).
