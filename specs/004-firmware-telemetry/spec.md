# Spec 004: Telemetry firmware + serial monitor — V1

Status: implemented (2026-11-22) — tanpa tes SIL untuk laporan T, lihat Hasil
Tanggal: 2026-11-22
Modul: `firmware-telemetry` ([CAPABILITY-MAP](../CAPABILITY-MAP.md))
Mengubah: [000-baseline](../000-baseline/spec.md) §3.3 (protokol serial), §3.4 (firmware), §3.5 (mode),
§3.6 (UI), §3.7 (tools).

## Tujuan
Hardware sudah ada dan siap diuji. Pengembang perlu **melihat apa yang sedang dikerjakan ESP32**:
apakah sudah terhubung, perintah sudut apa yang diterima, sudut apa yang benar-benar ditulis ke
servo, dan apakah watchdog aktif. Sekarang ESP32 tidak mengirim apa pun kecuali `READY/OK/ERR`, jadi
digital twin hanya **menebak** posisi servo memakai tiruan Python (`VirtualESP32`).

Spec ini membuat firmware **terus melaporkan status lewat serial**, menampilkannya di aplikasi
(terminal dan jendela "Serial monitor" terpisah), memakai laporan itu untuk menggerakkan model 3D, lalu
menghapus `VirtualESP32` karena tidak diperlukan lagi.

Pengguna: pengembang dan penguji hardware (serial monitor), pengunjung pameran (model 3D yang benar).

## Asumsi yang perlu dikonfirmasi
1. Board: ESP32 DevKit V1 **38 pin**. Pin GPIO 13/14/27 tersedia di board ini, jadi tidak berubah.
2. Kabel USB data. Baud tetap 115200 (laporan ±40 byte × 10 per detik jauh di bawah kapasitasnya).
3. Port COM hanya bisa dibuka satu program. Serial Monitor Arduino hanya bisa dipakai saat aplikasi
   tidak berjalan. Saat aplikasi berjalan, status dilihat lewat aplikasi.
4. Firmware tidak bisa tahu kabel USB tersambung. "Terhubung" berarti **ada perintah dari laptop**.
5. Setelah `VirtualESP32` dihapus, `--mode sim` memakai firmware asli lewat SIL (butuh g++), begitu
   juga `serial_console.py --mock` dan `calibrate_servo.py --mock`. Konsekuensi ini sudah diterima di
   [CAPABILITY-MAP](../CAPABILITY-MAP.md) ("Catatan urutan").

## Perilaku sekarang
- Firmware hanya membalas `READY`, `OK`, `ERR …` (`esp32/ArmRobot/ArmRobot.ino`). Perintah `A` tidak
  dibalas.
- Mode asli: posisi di UI = perkiraan `VirtualESP32` (`LinkBase.shadow`, `digital-twin/app/link.py`).
- Mode simulasi: `MockLink` + `VirtualESP32`. Mode SIL: posisi dari laporan `POS` program SIL.
- UI punya panel "Log" kecil di halaman utama (10 baris terakhir).

## Perilaku baru / kebutuhan

### Firmware (`ArmRobot.ino`)
1. **Laporan status** satu baris, format ringkas yang dibaca aplikasi dan bisa dibaca manusia:
   ```
   T <posisi base> <posisi lengan> <posisi grip> | <target base> <target lengan> <target grip> | <AKTIF|TAHAN|PULANG>
   contoh: T 93 90 20 | 120 90 20 | AKTIF
   ```
   - posisi = sudut yang sedang ditulis ke servo, target = sudut tujuan setelah clamp,
     status = keadaan watchdog (AKTIF = menerima `A`, TAHAN = > 1 s tanpa `A`, PULANG = > 10 s atau `H`).
   - Dikirim **saat posisi, target, atau status berubah, paling sering 10 kali per detik**, ditambah
     **sekali per detik walaupun tidak ada perubahan** (tanda firmware hidup).
2. **Pesan koneksi:**
   - `INFO terhubung`: saat menerima perintah `A` pertama setelah boot, atau setelah status TAHAN/PULANG.
   - `INFO terputus`: saat watchdog berpindah ke TAHAN (1 s tanpa `A`).
3. **Perintah `T 0` / `T 1`** (balasan `OK`): mematikan / menyalakan laporan `T` dan `INFO`.
   Default menyala setelah boot. `READY`, `OK`, `ERR` selalu dikirim.
4. Konstanta baru (interval laporan) ikut dicerminkan dan dijaga tes konstanta.

### Aplikasi (`digital-twin/`)
5. **Posisi dari firmware:** di mode asli dan SIL, model 3D dan tabel sendi memakai posisi dari laporan
   `T` terakhir. Kalau laporan berhenti datang > 2 detik, UI menampilkan status terputus.
6. **`VirtualESP32` dihapus** beserta `MockLink` dan tes pembandingnya. `--mode sim` dan alat `--mock`
   memakai firmware asli lewat SIL. Tanpa g++: pesan jelas cara memasang g++.
7. **Terminal:** dengan `--verbose`, semua baris masuk/keluar (termasuk `T` dan `INFO`) dicetak.
8. **Jendela "Serial monitor":**
   - Tombol "Serial monitor" di bilah atas halaman utama. Saat ditekan, **membuka jendela browser
     terpisah** (bukan bagian dari halaman utama).
   - Jendela menampilkan semua baris serial secara langsung dengan waktu dan arah
     (laptop → ESP32, ESP32 → laptop), termasuk `T`, `INFO`, `READY`, `OK`, `ERR`, dan perintah `A`.
   - Tombol jeda / lanjut gulir, dan bersihkan tampilan.
   - Mengikuti `DESIGN.md` dan dicek di 1920×1080 dan 1366×768.
9. **Kirim perintah manual dari jendela monitor:** kotak isian untuk mengirim satu baris (misalnya
   `P`, `T 0`, `A 100 90 0`). Hanya aktif saat robot berstatus **Siaga atau Dihentikan**. Saat Aktif,
   kotak isian nonaktif dengan penjelasan singkat. Aturan ini juga dicek di sisi server.
10. **Port otomatis:** kalau `serial.port: auto` (menjadi default di `config.yaml`), aplikasi mencari
    port ESP32 sendiri berdasarkan chip USB-serial (CP2102 atau CH340/CH9102). Kalau ada beberapa,
    dipakai yang pertama dan semua kandidat dicatat di log. `--port COMx` dan nilai port tertentu di
    config tetap bisa dipakai. Pencarian diulang setiap kali mencoba menyambung lagi.
11. **Log halaman utama** tidak dibanjiri laporan `T`: hanya `INFO`, `ERR`, dan pesan penting lain.

## Kriteria sukses
- [ ] (tidak dikerjakan, atas permintaan pemilik proyek) Tes SIL: firmware mengirim `T …` saat bergerak (maks 10/detik), sekali per detik saat diam,
      `INFO terhubung` / `INFO terputus` pada saat yang benar, dan `T 0`/`T 1` bekerja.
- [ ] (tidak dikerjakan, lihat di atas) Posisi di laporan `T` sama dengan sudut yang ditulis ke servo (laporan `POS` SIL).
- [x] Mode asli dan SIL: model 3D memakai posisi dari firmware. `VirtualESP32` tidak ada lagi di kode.
- [x] `--mode sim`, `serial_console.py --mock`, `calibrate_servo.py --mock` jalan lewat SIL.
- [x] Jendela Serial monitor terbuka terpisah dari halaman utama, menampilkan baris secara langsung,
      dicek di browser pada dua resolusi.
- [x] Perintah manual dari jendela monitor terkirim saat Siaga/Dihentikan, dan ditolak saat Aktif.
- [x] (daftar port palsu; hardware menyusul di tahap 1) `serial.port: auto` menemukan ESP32 tanpa `--port` (dites dengan daftar port palsu, lalu di
      hardware tahap 1).
- [x] `arduino-cli compile esp32/ArmRobot` berhasil. Pemakaian flash/RAM dicatat.
- [x] **Tidak berubah:** perintah `A/H/S/G/P` dan balasannya, rate limit, watchdog 1 s / 10 s, clamp,
      pin GPIO.

## Strategi tes
- Firmware: skenario baru di `tests/test_sil_firmware.py` (format `T`, laju laporan, heartbeat 1 s,
  `INFO`, `T 0/1`), ditulis dulu lalu firmware diubah. Hash di `test_sil_build.py` diperbarui.
- Python: parser laporan `T`, link memakai posisi firmware, deteksi laporan berhenti, server web
  meneruskan baris serial ke jendela monitor.
- JS (`node --test`): logika murni jendela monitor (format baris, batas jumlah baris, jeda).
- Manual: browser (dua resolusi) + hardware tahap 1 (lihat bawah).

## Batasan
- Selalu: protokol lama tetap kompatibel, laporan tidak boleh mengganggu loop 50 Hz.
- Tanya dulu: mengubah baud, format laporan setelah disetujui, menambah dependensi.
- Jangan pernah: mengirim laporan lebih dari 10 kali per detik, menampilkan monitor di halaman utama.

## Di luar cakupan (ditunda)
- Angka real-time (latensi, perintah per detik, keterlambatan posisi) → spec 005 (diagnostik).
- Perbaikan lompatan servo setelah ESP32 reset di tengah jalan (temuan spec 003) → spec sendiri.
- `tests/test_web.py::test_mjpeg_stream` yang kadang timeout → spec sendiri.

## Pertanyaan terbuka
- (tidak ada)

## Catatan diskusi
- 2026-11-22: hardware siap diuji. Pemilik proyek ingin firmware terus mengirim status saat terhubung
  dan saat menerima perubahan sudut. Jawaban: 1c + tambahan (di `jalankan_asli` ada menu "Serial
  monitor" yang membuka jendela terpisah, bukan di halaman utama), 2c (posisi + target + watchdog),
  3c (saat berubah maks 10/detik + 1/detik heartbeat), 4a (satu format ringkas), 5a (`INFO
  terhubung/terputus`), 6a (`T 0/1`), 7b (termasuk menghapus `VirtualESP32`).
- Board: ESP32 DevKit V1 38 pin, kabel data, port COM "otomatis".
- 2026-11-22: 1a (port otomatis lewat `serial.port: auto`), 2b (monitor bisa mengirim perintah, hanya saat
  Siaga/Dihentikan), 3a (tahap 1 hardware dijalankan sekarang dengan firmware yang ada).
  Spec **disetujui** pemilik proyek.
- 2026-11-22: atas permintaan pemilik proyek, firmware telemetry (T1) dikerjakan **langsung tanpa tes SIL
  baru**, supaya bisa segera diuji di hardware lewat Arduino IDE. Kompilasi ESP32 berhasil (flash 21%,
  RAM 6%), tes lama tetap lulus, dan keluaran dicek sekali lewat program SIL. Aplikasi menyimpan
  laporan `T` di `LinkBase.last_status` tanpa memasukkannya ke log. `VirtualESP32` belum meniru `T 0/1`
  (akan dihapus di T3). Tes SIL untuk telemetry belum ada.

## Hasil (2026-11-22)
- Firmware: laporan `T`, `INFO terhubung/terputus`, `T 0/1`. Kompilasi ESP32: flash 286.423 byte (21%),
  RAM 22.824 byte (6%).
- **Penyimpangan dari SDD (keputusan pemilik proyek):** T1 dikerjakan tanpa tes SIL baru untuk laporan
  `T`/`INFO`. Dua kriteria tes SIL di atas sengaja tidak dicentang. Perilakunya dicek lewat satu kali
  jalan program SIL dan lewat jendela monitor (SIL), dan akan dicek di hardware lewat Arduino IDE.
- Aplikasi: `app/telemetry.py` (parser), `app/ports.py` (port otomatis), `LinkBase` memakai laporan
  `T` + `traffic` + `send_manual`, `VirtualESP32`/`FirmwareParams`/`MockLink` dihapus, mode sim =
  `SilLink` dengan cabut kabel virtual, server SSE `/serial` + perintah `serial`, jendela
  `monitor.html` (dicek di browser 1920×1080 dan 1366×768: `P` → `OK`, `A 120 60 1` → `INFO
  terhubung` → laporan bergerak → `INFO terputus`/TAHAN, kotak isian terkunci saat Aktif).
- Tes: `test_link.py` (ditulis ulang dengan `FakeLink`), `test_telemetry.py`, `test_ports.py`,
  `test_serial_link.py` (penjawab palsu, port otomatis), `test_web.py` (+SSE `/serial`, validasi
  perintah), `test_main_mode.py` (+perintah manual hanya saat IDLE/ESTOP), `test_sil_link.py` (+mode sim,
  cabut kabel), `tests/js/monitor_model.test.mjs`. Dihapus: `test_sil_vs_virtual.py`, tes
  `VirtualESP32` dan tes konstanta.
- Perlu dicek di hardware: lihat plan "Perlu dicek di hardware (tahap 1, ESP32 saja)".
