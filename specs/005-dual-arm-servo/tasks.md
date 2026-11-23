# Tasks 005: Sendi lengan digerakkan dua MG996R

Plan: [plan.md](plan.md) (approved 2026-11-23)
Status: selesai (2026-11-23)

<!-- Tiap task: kecil, punya tes, dan diverifikasi sebelum lanjut ke task berikutnya.
     Tulis tes yang gagal dulu (RED), lalu kode (GREEN), lalu rapikan (REFACTOR).
     Perintah pytest dijalankan dari digital-twin/.
     Istilah: servo lengan kiri = GPIO 14, servo lengan kanan = GPIO 26 (dilihat dari depan robot). -->

- [x] **T1: Parser laporan `T` menerima 4 sudut**
  - Diterima jika:
    - `parse_telemetry("T 90 60 20 125 | 90 60 20 125 | AKTIF")` →
      `pos=(90,60,20)`, `target=(90,60,20)`, `arm2_pos=125`, `arm2_target=125`.
    - Format lama 3 sudut tetap terbaca, dengan `arm2_pos=None` dan `arm2_target=None`.
    - Campuran 3 + 4 sudut ditolak, dan sudut > 180 ditolak.
    - `estimated_position()` tetap mengembalikan 3 nilai.
  - Tes (ditulis dulu): `tests/test_telemetry.py`
    - `test_parse_four_angles`
    - `test_three_angles_still_parsed`
    - `test_mixed_group_sizes_rejected`
    - `test_arm2_angle_over_180_rejected`
  - Verifikasi: `.venv\Scripts\python -m pytest -q tests/test_telemetry.py tests/test_link.py tests/test_serial_link.py`
  - File: `app/telemetry.py`, `tests/test_telemetry.py`

- [x] **T2: Config `servos.lengan2.trim`**
  - Diterima jika:
    - `config.yaml` punya `lengan2: {trim: 0}` dengan komentar servo lengan kanan GPIO 26.
    - Dataclass `Lengan2ServoCfg(trim: int = 0)` ada di `ServosCfg`.
    - `validate()` menolak trim di luar −15..15 dan trim bukan bilangan bulat (misalnya 2.5).
    - Config tanpa `lengan2` tetap valid, dengan trim 0.
  - Tes (ditulis dulu): file baru `tests/test_config.py`
    - `test_default_trim_zero`
    - `test_trim_in_range_ok`
    - `test_trim_out_of_range_rejected` (16, −16)
    - `test_trim_not_integer_rejected`
    - `test_repo_config_loads`
  - Verifikasi: `.venv\Scripts\python -m pytest -q tests/test_config.py`
  - File: `app/config.py`, `config/config.yaml`, `tests/test_config.py`

- [x] **T3: Aplikasi mengirim `K <trim>` saat terhubung**
  - Diterima jika:
    - `LinkBase.set_arm_trim(t)` mengirim `K t`.
    - Setelah terhubung, urutan setup adalah `S`, `G`, `K`.
    - Setelah ESP32 reboot (`READY` lagi), setup dikirim ulang, termasuk `K`.
  - Tes (ditulis dulu): `tests/test_link.py`
    - `test_setup_sends_trim_after_grip` (dengan `FakeLink`, trim 4 → baris `K 4` setelah `G …`)
    - `test_setup_resent_after_ready`
  - Verifikasi: `.venv\Scripts\python -m pytest -q tests/test_link.py tests/test_sil_link.py`
  - File: `app/link.py`, `tests/test_link.py`

- [x] **T4: Firmware menggerakkan servo lengan kanan** (tanpa skenario SIL baru, sesuai keputusan spec)
  - Diterima jika:
    - `ArmRobot.ino` punya:
      - `PIN_LENGAN2 = 26`, `TRIM_MAX = 15`, `Servo servoArm2`;
      - `trimTarget` / `trimNow`;
      - `arm2Deg(lengan, trim) = constrain(180 − lengan + trim, 0, 180)`.
    - Servo kanan di-attach di `setup()` tepat setelah servo lengan kiri.
    - Servo kanan ditulis di `servoTick()` setiap tick dari `currentDeg[1]`, dan `trimNow` bergerak 1°/tick menuju `trimTarget`.
    - Perintah `K`:
      - `K -15..15` → `OK`;
      - `K 16` → `ERR K harus -15..15`;
      - `K x` → `ERR angka tidak valid`.
    - Laporan menjadi `T b l g l2 | b l g l2 | status`, dengan `lastReported[9]`.
    - Header komentar diperbarui: 4 servo, `K`, format `T`, dan rujukan `VirtualESP32` dihapus.
    - Perintah dan perilaku lama tidak berubah.
  - Tes: tes lama harus tetap hijau.
    - `tests/test_sil_firmware.py` (perilaku 3 sendi tidak berubah).
    - `tests/test_sil_link.py` (parser T1 menerima laporan baru).
    - `FIRMWARE_SHA256` di `tests/test_sil_build.py` diperbarui.
  - Verifikasi:
    - `arduino-cli compile esp32/ArmRobot` (catat flash/RAM).
    - `.venv\Scripts\python -m pytest -q` (lengkap, termasuk kompilasi).
    - Manual tanpa hardware: `--mode sim --demo --web-port 8766 --no-browser`, lalu di Serial monitor `l + l2 = 180` dan `K 5` → `l + l2 = 185`.
  - File: `esp32/ArmRobot/ArmRobot.ino`, `tests/test_sil_build.py`

- [x] **T5: `calibrate_servo.py` perintah `trim`**
  - Diterima jika:
    - `trim =n`, `trim +n`, `trim -n` mengirim `K` dan menyimpan `cal["lengan2"]["trim"]`.
    - Nilai di luar ±15 ditolak dengan pesan, tanpa mengirim apa pun.
    - `show` menampilkan trim dan `l2` dari laporan firmware.
    - `update_config_text()` mengganti baris `lengan2:` dengan komentar tetap utuh, dan memberi error jelas kalau barisnya tidak ada.
    - Teks bantuan diperbarui.
  - Tes (ditulis dulu): file baru `tests/test_calibrate_servo.py` (dengan `FakeLink`)
    - `test_trim_command_sends_k`
    - `test_trim_relative`
    - `test_trim_out_of_range_not_sent`
    - `test_update_config_text_writes_trim`
    - `test_update_config_text_keeps_comments`
  - Verifikasi: `.venv\Scripts\python -m pytest -q tests/test_calibrate_servo.py`, lalu latihan manual `tools\calibrate_servo.py --mock`.
  - File: `tools/calibrate_servo.py`, `tests/test_calibrate_servo.py`

- [x] **T6: Web menampilkan servo lengan kanan**
  - Diterima jika:
    - `Telemetry.actual` membawa `lengan2` (dari `last_status.arm2_pos`, atau `null`).
    - `fwStateText()` di `app/web/js/fw_text.js` menghasilkan `servo 90, 60, 20, kanan 125`, atau tanpa "kanan" kalau `null`. `main.js` memakainya.
    - `robot_dims.js`:
      - `armServoL` (+z three) dan `armServoR` (−z three) ada di luar pelat lengan dengan poros menghadap ke dalam;
      - `bracketZ` digeser keluar;
      - tidak ada tabrakan box.
    - `twin.js` membuat dua mesh MG996R.
  - Tes (ditulis dulu):
    - `tests/js/fw_text.test.mjs`: dengan dan tanpa `lengan2`, pembulatan.
    - `tests/js/robot_dims.test.mjs`, diperbarui:
      - servo kiri di +z dan servo kanan di −z, simetris;
      - urutan pelat < servo < bracket di sumbu z;
      - kedua servo berpusat di H0.
    - `tests/test_web.py`: `actual.lengan2` ada di event SSE.
  - Verifikasi:
    - `.venv\Scripts\python -m pytest -q tests/test_js.py tests/test_web.py`
    - Browser `--mode sim --demo --web-port 8766 --no-browser` pada 1920×1080 dan 1366×768: dua servo terlihat, servo kiri di sisi kiri penonton, dan HUD tidak terpotong.
  - File: `app/controller.py`, `app/web/js/fw_text.js`, `app/web/js/main.js`, `app/web/js/robot_dims.js`, `app/web/js/twin.js`, `tests/js/fw_text.test.mjs`, `tests/js/robot_dims.test.mjs`, `tests/test_web.py`

- [x] **T7: Dokumen, wiring, dan penutupan**
  - Diterima jika:
    - `esp32/wiring.svg` punya servo lengan kanan (MG996R, GPIO 26, 330 Ω, 470 µF).
    - Baseline diperbarui:
      - §2: 3 sendi, 4 servo, serta risiko daya;
      - §2.1 dan BOM: +1 MG996R, slot cadangan PCB jadi terpakai;
      - §3.3: `K` dan `T` 4 sudut;
      - §3.4, §3.6, §3.7 diperbarui.
    - README: perintah `K`, prosedur pasang horn dan kalibrasi trim, serta checklist hardware dari plan.
    - CLAUDE.md: aturan "Hanya 3 servo" menjadi "3 sendi, 4 servo", ditambah keputusan menyimpang #8 (`K <trim>`) dan bagian status.
    - Spec status `implemented`, indeks `specs/README.md`, dan `CAPABILITY-MAP.md` diperbarui.
  - Tes: `tests/test_docs.py` (tautan tidak mati).
  - Verifikasi: `.venv\Scripts\python -m pytest -q` (lengkap) hijau.
  - File: `esp32/wiring.svg`, `specs/000-baseline/spec.md`, `README.md`, `CLAUDE.md`, `specs/005-dual-arm-servo/spec.md`, `specs/README.md`, `specs/CAPABILITY-MAP.md`

## Perlu dicek di hardware setelah semua task selesai
Lihat [plan.md](plan.md#perlu-dicek-di-hardware), langkah 1–6. Yang paling penting: uji arah putar servo kanan **sebelum** horn kanan dipasang.
