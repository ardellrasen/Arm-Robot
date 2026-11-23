# Plan 005: Sendi lengan digerakkan dua MG996R

Spec: [spec.md](spec.md) (approved 2026-11-23)
Status: approved (2026-11-23)

Istilah di plan ini:
- **servo lengan kiri** = GPIO 14 (yang sudah ada);
- **servo lengan kanan** = GPIO 26 (baru);
- kiri/kanan dilihat dari depan robot.

## Riset

### Kode yang terdampak

**Firmware `esp32/ArmRobot/ArmRobot.ino`**
| Baris | Isi sekarang |
| --- | --- |
| 1–21 | Header protokol. Masih menyebut `VirtualESP32`, padahal sudah dihapus di spec 004. |
| 26–32 | `PIN_*` dan `MIN_DEG/MAX_DEG[3]` |
| 58–62 | `servos[3]`, `PINS[3]`, `currentDeg[3]`, `targetDeg[3]` |
| 72–107 | Laporan status: `lastReported[7]`, `reportStatus()` (`snprintf` 3+3 sudut, buffer 64), `maybeReport()` |
| 140–190 | `handleLine()`: perintah `A/H/S/G/P/T` |
| 216–233 | `servoTick()`: watchdog dan langkah maksimal per tick, menulis 3 servo |
| 235–253 | `setup()`: attach dan tulis posisi home |

**Aplikasi `digital-twin/`**
- `app/telemetry.py`
  - `_T_RE` dan `FirmwareStatus(pos, target, state)` hanya menerima 3 sudut.
  - `pos` dipakai `LinkBase.estimated_position()` (`app/link.py:129-131`), lalu di-unpack jadi `(b, l, g)` di `controller.py`. Karena itu `pos` **harus tetap 3 nilai**.
- `app/link.py:120-127`: `update()` mengirim `S` lalu `G` setelah terhubung. `set_grip_angles()` ada di `:94-95`.
- `app/config.py`
  - `:66-84`: `JointServoCfg`, `GripServoCfg`, `ServosCfg`.
  - `:150-175`: `validate()`.
- `config/config.yaml:43-46`: bagian `servos`.
- `tools/calibrate_servo.py`
  - `:36-51`: `update_config_text()`, regex per baris `servos.<kunci>`.
  - `:102-137`: `Calibrator.command()`.
  - Belum ada tes untuk alat ini.
- `app/controller.py:132`: `Telemetry(actual_servo=(b, l, g))`.
- `app/web/js/main.js:141`: teks `fwState`, berisi `servo b, l, g`.
- `app/web/js/robot_dims.js:66-110`: tata letak. Ada satu `armServo` di z=0, pelat lengan di ±`armPlateZ`, bracket di ±`bracketZ`.
  - Diuji di `tests/js/robot_dims.test.mjs:44-55`, termasuk urutan servo < pelat < bracket di sumbu z.
- `app/web/js/twin.js:265-271`: membuat satu mesh servo lengan dengan label "MG996R".

**SIL dan tes**
- `digital-twin/sil/sil_main.cpp:92-95`: laporan `POS` membaca `servos[0..2]`.
- `tests/test_sil_firmware.py`: memakai `POS`, bukan laporan `T`.
- `tests/test_sil_link.py:74`: menunggu `last_status`, jadi parser harus menerima format `T` baru.
- `tests/test_link.py`, `tests/test_serial_link.py`: memakai baris `T` 3 sudut. Tes ini tetap valid karena format lama tetap diterima.
- `tests/test_sil_build.py:12`: `FIRMWARE_SHA256`.

### Pola yang sudah ada di repo
- Kalibrasi dikirim dari config saat terhubung: `G <open> <close>` (keputusan 2 di CLAUDE.md). `K <trim>` mengikuti pola yang sama.
- Perintah satu huruf dengan validasi ketat, contohnya `S 1..30` dan `T 0/1`. Nilai salah dibalas `ERR <pesan>`.
- Kunci config baru ditambahkan ke dataclass **dan** `validate()`. Kunci yang tidak dikenal ditolak.
- Logika JS dipisah ke modul murni tanpa `three`, lalu dites dengan `node --test` (`robot_dims.js`, `mode_text.js`).
- Koordinat robot (x maju, y kiri, z atas) dipetakan ke three sebagai (x, z, −y).
  - Dilihat dari depan robot (penonton menghadap robot ke arah −x), kiri penonton = sisi kanan robot (−y) = **+z three**.
  - Jadi servo kiri (GPIO 14) ada di +z three, dan servo kanan (GPIO 26) di −z three.

### Referensi luar
- ESP32Servo 3.2.1 (https://github.com/madhephaestus/ESP32Servo): servo memakai kanal LEDC. ESP32 punya 16 kanal, dan dua timer yang sudah dialokasikan cukup untuk 4 servo 50 Hz. Pin 26 bisa dipakai untuk PWM output.
- Horn MG996R memakai spline 25 gigi, jadi 14,4° per gigi. Ini dasar rentang trim ±15° (spec, catatan diskusi).

### Alternatif yang dipertimbangkan
1. **Array servo diperluas jadi 4, atau objek `Servo` terpisah untuk servo kanan.** Dipilih **objek terpisah** (`servoArm2`).
   - Semua loop `i < 3`, `MIN_DEG/MAX_DEG`, `goHome`, watchdog, dan laporan `POS` di SIL tetap 3 sendi.
   - Sudut servo kanan selalu **dihitung** dari lengan kiri, bukan disimpan sebagai target sendiri, jadi tidak mungkin lepas sinkron.
2. **Trim langsung atau bertahap.** Dipilih **bertahap**, 1° per tick (sesuai spec K3). Perubahan trim maksimal 15° = 0,3 s, jadi tidak ada lompatan.
3. **`FirmwareStatus.pos` jadi 4 nilai, atau field terpisah.** Dipilih **field terpisah** (`arm2_pos`, `arm2_target`, default `None`). `estimated_position()` dan controller tidak perlu berubah, dan format lama tetap terbaca.
4. **Bentuk model 3D.** Dipilih: pelat lengan tetap di ±`armPlateZ` supaya lebar lengan tidak berubah. Dua servo dipasang di luar pelat, dengan poros menghadap ke dalam, lalu bracket di luar servo. Ini sesuai pemasangan fisik (horn menempel ke pelat lengan dari dua sisi).
   - Alternatif yang ditolak: servo kanan menumpuk di tengah. Itu tidak sesuai bentuk aslinya.

## Pendekatan

### Firmware
- Tambah `PIN_LENGAN2 = 26`, `TRIM_MAX = 15`, `Servo servoArm2`, `int trimTarget = 0`, dan `int trimNow = 0`.
- Fungsi murni untuk sudut servo kanan:
  ```cpp
  arm2Deg(lenganDeg, trim) = constrain(180 - lenganDeg + trim, 0, 180)
  ```
- `servoTick()`, setelah loop 3 servo:
  1. `trimNow` maju 1° ke arah `trimTarget`.
  2. `servoArm2.write(arm2Deg(currentDeg[1], trimNow))`.

  Karena dihitung dari `currentDeg[1]` di tick yang sama, servo kanan otomatis ikut langkah, TAHAN, PULANG, dan home.
- `setup()`: `servoArm2` di-attach dan ditulis tepat setelah servo lengan kiri, di loop attach yang sama, dengan sudut `arm2Deg(home lengan, 0)`.
- Perintah `K <trim>`:
  - Nilai bulat −15..15: `trimTarget = trim`, balas `OK`.
  - Di luar rentang: `ERR K harus -15..15`.
  - Bukan angka: `ERR angka tidak valid`.
  - Tidak mengubah watchdog.
- Laporan status: `T b l g l2 | b l g l2 | status`.
  - Posisi `l2 = arm2Deg(currentDeg[1], trimNow)`, target `l2 = arm2Deg(targetDeg[1], trimTarget)`.
  - `lastReported` jadi 9 nilai. Panjang terpanjang sekitar 46 karakter, masih muat di buffer 64.
- Header komentar diperbarui: 4 servo, perintah `K`, format `T` baru, dan rujukan `VirtualESP32` dihapus.

### Aplikasi
- `telemetry.py`: regex menerima 3 **atau** 4 sudut. Dua kelompok harus sama panjang.
  - `FirmwareStatus` ditambah `arm2_pos: int | None = None` dan `arm2_target: int | None = None`.
- `config.py` dan `config.yaml`: `servos.lengan2: {trim: 0}` → `Lengan2ServoCfg(trim: int = 0)`.
  - `validate()`: trim harus bilangan bulat dan −15 ≤ trim ≤ 15.
- `link.py`: `set_arm_trim(trim)` mengirim `K <trim>`. `update()` mengirimnya setelah `S` dan `G` (urutan: S, G, K).
  - Firmware lama membalas `ERR perintah tidak dikenal`. Ini tidak berbahaya dan terlihat di Serial monitor.
- `calibrate_servo.py`:
  - Perintah baru `trim =n`, `trim +n`, `trim -n`: kirim `K`, simpan ke `cal["lengan2"]["trim"]`, dan tolak nilai di luar ±15.
  - `show` menampilkan trim dan `l2` dari laporan firmware.
  - `update_config_text()` ikut mengganti baris `lengan2`.
- Web:
  - `controller.py`: `Telemetry` membawa `lengan2` (dari `last_status.arm2_pos`, atau `None`).
  - Teks `fwState` dibuat oleh fungsi murni baru `fwStateText(actual)` di `app/web/js/fw_text.js`. Hasilnya: `servo 90, 60, 20, kanan 125`, atau tanpa bagian "kanan" kalau `None`.
  - `robot_dims.js`: `armServo` diganti `armServoL` (+z) dan `armServoR` (−z). `bracketZ` digeser keluar.
  - `twin.js`: membuat dua mesh MG996R dari dua box tersebut.

### Tidak berubah
Protokol `A b l g`, mapping tangan, state machine, `servo_map`, `sil_main.cpp` (`POS` tetap 3 sendi), dan tes SIL yang sudah ada.

## Urutan & dependensi
1. **Parser `T` 4 sudut** (`telemetry.py` + tes). Harus lebih dulu daripada firmware, karena mode `sim` dan `test_sil_link` akan langsung menerima format baru.
2. **Config `servos.lengan2.trim`** (dataclass, `validate`, yaml, tes).
3. **Link mengirim `K` setelah `S`/`G`** (tes dengan `FakeLink`). Bergantung pada 2.
4. **Firmware**: `K`, cermin, `T` 4 sudut, header. Lalu compile Arduino CLI, perbarui `FIRMWARE_SHA256`, dan pastikan semua tes SIL lama hijau. Bergantung pada 1.
   - Sesuai keputusan, firmware tidak diberi skenario SIL baru. Perilakunya dicek di hardware.
5. **`calibrate_servo.py` perintah `trim`** + tes baru `tests/test_calibrate_servo.py` (`update_config_text`, batas trim). Bergantung pada 2 dan 3.
6. **Web**: `Telemetry.lengan2`, `fw_text.js` + tes, `robot_dims.js` dua servo + tes diperbarui, `twin.js`. Cek di browser pada 1920×1080 dan 1366×768. Bergantung pada 1.
7. **Dokumen dan penutupan**:
   - `esp32/wiring.svg`: servo lengan kanan di GPIO 26, 330 Ω, 470 µF.
   - Baseline §2, §2.1, BOM, §3.3, §3.4, §3.6, §3.7.
   - README: prosedur pasang dua servo dan kalibrasi trim.
   - CLAUDE.md: "3 sendi, 4 servo".
   - Status spec jadi `implemented`.

## Risiko
| Risiko | Mitigasi |
| --- | --- |
| Servo kanan dipasang dengan arah tidak tercermin, sehingga kedua servo memuntir lengan ke arah berlawanan | Uji pertama di hardware **tanpa horn kanan**: cek servo kanan berputar berlawanan dengan servo kiri. Baru pasang horn kalau arahnya benar. |
| Kedua servo saling melawan sebelum trim dikalibrasi (panas, arus tinggi) | Pasang horn kanan saat kedua servo di home (lengan 90°, kanan 90°). Pilih gigi terdekat. Kalibrasi trim dengan `calibrate_servo.py` sambil mengukur arus. |
| Sebelum laptop terhubung, trim = 0, sehingga servo sedikit saling melawan | Diterima di spec (K3a). Dibuat kecil dengan pemasangan horn yang teliti. Setelah `K` terkirim, servo bergeser bertahap. |
| Arus nyala awal 4 servo bersamaan memicu brown-out ESP32 | ESP32 tetap diberi daya dari USB (tidak ikut turun). Kalau servo tersendat saat nyala, catat dan buka spec daya (di luar cakupan). |
| Firmware lama di ESP32 menerima `K` | Dibalas `ERR perintah tidak dikenal`, tidak berbahaya. README menyebut firmware harus di-upload ulang. |
| Perubahan regex parser merusak pembacaan format lama | Tes eksplisit untuk 3 sudut, 4 sudut, dan campuran (3+4) yang harus ditolak. |
| Model 3D melebar sehingga kamera atau HUD terpotong | Cek di browser pada 1920×1080 dan 1366×768. |
| Firmware tanpa skenario SIL baru, jadi bug cermin baru ketahuan di hardware | Fungsi `arm2Deg` dibuat kecil dan murni. Mode `sim` tetap menjalankan firmware asli, sehingga laporan `T` 4 sudut bisa dicek manual di Serial monitor tanpa hardware (`l + l2 = 180 + trim`). |

## Checkpoint verifikasi
- Setelah task 1–3, 5, dan 6: `.venv\Scripts\python -m pytest -q -k "not compiles"` hijau.
- Setelah task 4:
  - `arduino-cli compile esp32/ArmRobot` berhasil.
  - `.venv\Scripts\python -m pytest -q` hijau (termasuk kompilasi dan SIL lama).
  - Di `--mode sim --demo`, Serial monitor menampilkan `T … l2 …` dengan `l + l2 = 180`.
- Setelah task 6: tampilan dicek di browser (`--web-port 8766 --no-browser`) pada 1920×1080 dan 1366×768. Servo kiri harus di sisi kiri penonton.
- Setelah task 7: `pytest -q` hijau, `test_docs` hijau.

## Perlu dicek di hardware
1. Upload firmware. Di Serial Monitor Arduino IDE, muncul `READY`, lalu `T 90 90 20 90 | 90 90 20 90 | PULANG`.
2. Tanpa horn kanan, kirim `A 90 60 0`: servo kiri ke 60°, servo kanan ke 120°, berputar berlawanan.
3. Pasang horn kanan saat keduanya di 90°. Kirim `K 3` lalu `K -3`: servo kanan bergeser pelan, dan laporan `l2` berubah.
4. Kalibrasi trim dengan `tools\calibrate_servo.py --port COMx`. Dengung harus hilang, dan arus saat diam (diukur dengan multimeter di jalur 5,5 V) turun ke nilai terendah. Simpan ke config.
5. `jalankan_asli`: lengan mengikuti tangan dengan kedua servo sinkron. Watchdog TAHAN/PULANG tetap sinkron. Servo tidak panas setelah 5 menit.
6. Perhatikan XL4016 dan servo (panas, tegangan turun, ESP32 reset) saat lengan diangkat cepat berulang kali.
