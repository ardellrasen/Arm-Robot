# Spec 005: Sendi lengan digerakkan dua MG996R — V1

Status: implemented (2026-11-23, belum dites di hardware)
Tanggal: 2026-11-23
Mengubah: 000-baseline §2 (hardware, "hanya 3 servo"), §2.1 (wiring), §3.3 (protokol), §3.4 (firmware),
§3.6 (UI/model 3D), §3.7 (tools), dan aturan "Hanya 3 servo" di CLAUDE.md

## Tujuan
Sendi lengan (pitch) diperkuat dengan **dua MG996R**, satu di kiri dan satu di kanan poros lengan,
saling berhadapan. Derajat kebebasan **tetap 3** (base, lengan, gripper). Servo kedua tidak
menambah sendi. Tujuannya menambah torsi lengan sekitar dua kali lipat.

Karena kedua servo menghadap arah berlawanan, servo kedua harus diberi sudut cerminan servo pertama:

```
lengan2 = 180 − lengan + trim
```

Contoh dengan trim 0: lengan 60° → lengan2 120°, lengan 90° → lengan2 90°.

Pengguna: operator dan pengembang (kalibrasi trim di hardware). Pengunjung tidak melihat perbedaan
selain lengan yang lebih kuat dan model 3D dengan dua servo di poros lengan.

## Asumsi yang perlu dikonfirmasi
<!-- Semua asumsi dikonfirmasi pemilik proyek (2026-11-23). -->
1. Servo kedua dipasang di **GPIO 26**, memakai slot cadangan PCB baris 15 (resistor 330 Ω sudah
   ada di layout). Servo yang sekarang di GPIO 14 tetap jadi servo lengan "utama".
2. Rumus cerminnya `180 − lengan + trim`, artinya kedua servo identik dan dipasang simetris
   berhadapan pada satu poros. Tidak ada perbedaan skala, hanya geser (trim).
3. Lebar pulsa servo kedua sama dengan servo lengan utama (500–2500 µs).
4. Batas sudut servo kedua mengikuti batas lengan utama yang dicerminkan (lengan 30–160° → lengan2
   20–150° sebelum trim), lalu di-clamp ke 0–180° setelah trim.
5. Rentang trim **−15° sampai +15°** (bilangan bulat). Selisih yang lebih besar berarti horn harus
   dipasang ulang satu gigi spline, bukan dikoreksi lewat trim.
6. Kecepatan servo kedua ikut servo lengan utama: firmware menghitung lengan2 dari `currentDeg`
   lengan di **tick yang sama**, jadi keduanya selalu sinkron, termasuk saat TAHAN, PULANG, home,
   dan saat boot.
7. Aplikasi laptop (mapping tangan, state machine, `servo_map`) **tidak berubah**: tetap 3 sendi,
   protokol `A b l g` tetap.
8. Format laporan `T` yang baru: sudut servo ke-4 ditambahkan **di akhir** kelompok posisi dan
   target, yaitu `T <b l g l2> | <b l g l2> | <status>`. Contoh: `T 90 60 20 120 | 90 60 20 120 | AKTIF`.
   Target `l2` adalah cerminan target lengan (+ trim).

## Perilaku sekarang
- Baseline §2: "Robot ini hanya punya 3 servo total". CLAUDE.md: "Hanya 3 servo".
- Firmware (`esp32/ArmRobot/ArmRobot.ino:26-62`): array 3 servo `{13, 14, 27}`, `MIN_DEG/MAX_DEG[3]`,
  `servoTick` menulis 3 servo.
- PCB matrix ([esp32/pcb-matrix-layout.svg](../../esp32/pcb-matrix-layout.svg)) sudah punya slot
  cadangan GPIO 26 di baris 15. Skematik `esp32/wiring.svg` belum.
- Model 3D (`twin.js` + `robot_dims.js`) punya satu MG996R di poros lengan.

## Perilaku baru / kebutuhan
**Firmware**
- K1. Firmware menggerakkan servo ke-4 di GPIO 26 dengan sudut `clamp(180 − currentDeg[lengan] + trim)`
  setiap tick, di loop yang sama dengan servo lengan utama.
- K2. Saat boot, servo ke-4 di-attach dan ditulis di blok `setup()` yang sama dengan servo lengan
  utama, sudah dalam posisi cerminan home.
- K3. Perintah baru `K <trim>` (bilangan bulat −15..15) → `OK`.
  Nilai di luar rentang atau bukan angka → `ERR …`. Perubahan trim diterapkan bertahap, dengan
  batas kecepatan yang sama (tidak melompat).
- K3a. Sebelum menerima `K`, firmware memakai trim 0 (termasuk saat boot). Setelah aplikasi
  terhubung dan mengirim `K`, servo ke-4 bergeser bertahap ke posisi dengan trim. Ini **diterima**
  pemilik proyek. Trim tidak disimpan di memori ESP32.
- K3b. Laporan `T` ditambah sudut servo ke-4 (asumsi 8). `app/telemetry.py` diperbarui, dan tetap
  bisa membaca format lama dengan 3 sudut.
- K4. Protokol `A b l g`, `H`, `S`, `G`, `P`, `T 0/1` tidak berubah.

**Aplikasi**
- K5. Kunci config baru untuk trim (misalnya `servos.lengan2.trim`), ditambahkan ke dataclass dan
  `validate()` di `app/config.py`. Dikirim ke firmware saat terhubung, bersama `S` dan `G`.
- K6. `tools/calibrate_servo.py` bisa mengatur trim dan menyimpannya ke `config.yaml`.
- K7. Model 3D menampilkan MG996R kedua di sisi lain poros lengan. Ini hanya visual, dan bergerak
  mengikuti sudut lengan. Dilihat dari depan robot: servo GPIO 14 di **kiri**, GPIO 26 di **kanan**.
- K7a. Jendela Serial monitor menampilkan baris `T` 4 sudut apa adanya. Kalau ada panel posisi,
  sudut servo ke-4 ikut ditampilkan.

**Hardware dan dokumen**
- K8. `esp32/wiring.svg` dan baseline BOM ditambah servo ke-4 (MG996R, GPIO 26, 330 Ω, 470 µF).
- K9. Risiko daya dicatat (lihat Batasan). Tetap memakai 12 V 5 A → XL4016 5,5 V.
- K10. README berisi prosedur pemasangan dua servo lengan: pasang horn saat keduanya di 90°,
  cek arah gerak tanpa beban, lalu kalibrasi trim sampai servo tidak saling melawan.
- K11. CLAUDE.md dan baseline: aturan "Hanya 3 servo" diganti jadi "3 sendi, 4 servo (lengan
  digerakkan dua servo yang dicerminkan)".

## Kriteria sukses
- [x] Firmware: setelah `A 90 60 0`, servo GPIO 26 menuju 120° (trim 0) dalam langkah yang sama
      dengan servo lengan. Selisih `lengan + lengan2` selalu `180 + trim` di setiap tick, termasuk
      saat bergerak, TAHAN, PULANG, dan home.
- [x] Firmware: clamp servo ke-4 tetap 0–180° walaupun trim ekstrem.
- [x] Perintah trim: nilai valid → `OK`, nilai tidak valid → `ERR`, dan trim tidak melompat.
- [x] Config: kunci trim dikenali, nilai di luar rentang ditolak `validate()`.
- [x] Aplikasi mengirim trim setelah `READY` / terhubung (urutan bersama `S` dan `G`).
- [x] Model 3D menampilkan dua servo lengan. Dicek di browser 1920×1080 dan 1366×768.
- [x] Yang **tidak boleh berubah**: protokol `A b l g`, mapping tangan, state machine, perilaku
      base dan gripper, dan semua tes yang sudah ada tetap lulus.
- [x] `arduino-cli compile esp32/ArmRobot` berhasil.

## Strategi tes
- Firmware: **langsung di hardware** (keputusan 2026-11-23), tanpa skenario baru di
  `tests/test_sil_firmware.py`. Ini menyimpang dari aturan TDD firmware di CLAUDE.md, sama seperti
  spec 004. Yang tetap jalan: `test_esp32_sketch_compiles`, tes SIL lama (harus tetap lulus, karena
  mode `sim` tetap menjalankan firmware asli), dan `FIRMWARE_SHA256` diperbarui.
- pytest: parser `T` 4 sudut (dan format lama 3 sudut) di `app/telemetry.py`.
- pytest: config (`validate`), urutan kirim trim di `link.py`, `calibrate_servo.py`.
- `node --test`: posisi servo kedua di `robot_dims.js` (logika murni).
- Hardware (manual): tanpa horn dulu, cek arah putar servo ke-4 berlawanan dengan servo lengan.
  Lalu pasang horn, kalibrasi trim, dan ukur arus dengan multimeter saat lengan diam (harus turun
  setelah trim benar).

## Batasan
- Selalu: kedua servo lengan ditulis di tick yang sama. Clamp di firmware untuk servo ke-4.
  Trim hanya dari `config.yaml`.
- Tanya dulu: mengganti catu daya, menambah sekring, atau mengubah PCB lagi.
- Jangan pernah: menambah sendi atau derajat kebebasan, atau membuat aplikasi mengirim sudut servo
  ke-4 secara terpisah (keputusan diskusi: cermin dihitung di firmware).

**Risiko daya (keputusan: tetap XL4016, dicatat).** Normal: dua servo lengan berbagi beban, jadi
arusnya mirip satu servo yang bekerja keras (total sistem sekitar 1–3 A). Berbahaya: kalau trim salah,
kedua servo saling melawan dan terus menarik arus walau diam. Kalau lengan tertahan, dua MG996R bisa
stall bersamaan (sekitar 2 × 2,5 A). Puncak terburuk sistem ≈ 3 × 2,5 A + SG90 ≈ 8 A, di atas
kemampuan praktis adaptor 12 V 5 A + XL4016 tanpa pendingin tambahan. Tanda di hardware: XL4016
atau servo panas, tegangan turun, atau ESP32 reset (brown-out).

## Di luar cakupan (ditunda)
- Sekring atau catu daya terpisah untuk servo lengan (bisa jadi spec sendiri kalau uji hardware
  menunjukkan masalah daya).
- Pemantauan arus otomatis.
- Komentar lama di header `ArmRobot.ino` yang masih menyebut `VirtualESP32` (sudah dihapus di
  spec 004); dibereskan sekalian saat firmware diubah di spec ini, karena hanya teks.

## Pertanyaan terbuka
(kosong)

## Catatan diskusi
- 2026-11-23: Pemilik proyek ingin sendi lengan digerakkan 2 MG996R kiri–kanan yang dicerminkan.
  DOF tetap 3. Base tetap 1 MG996R, gripper tetap 1 SG90.
- 2026-11-23: Keputusan:
  - cermin dihitung di **firmware**, protokol `A b l g` tetap;
  - trim di **config.yaml**, dikirim saat terhubung;
  - model 3D **menampilkan** servo kedua (visual saja);
  - daya **tetap XL4016**, dan risikonya dicatat.
- 2026-11-23: Jawaban pertanyaan terbuka:
  1. Spec ini jadi 005, dan diagnostik bergeser ke 006.
  2. Perintah trim `K <trim>` disetujui.
  3. Trim 0 saat boot lalu bergeser bertahap setelah terhubung: diterima.
  4. Firmware dites langsung di hardware.
  5. Laporan `T` ditambah sudut servo ke-4.
  6. Dari depan robot, GPIO 14 di kiri dan GPIO 26 di kanan.
  7. Rentang trim: pemilik proyek minta penjelasan ulang.
- 2026-11-23: Setelah penjelasan trim (horn meleset pada gerigi 25 gigi = 14,4°/gigi, studi kasus
  servo berhadapan), pemilik proyek menyetujui trim ±15° dan format `T` 4 sudut
  (`T b l g l2 | b l g l2 | status`). Spec **approved**.
- 2026-11-22: PCB matrix sudah punya slot cadangan GPIO 26 (baris 15) dengan resistor 330 Ω.
- 2026-11-23: Implementasi T1–T7 selesai. Kriteria firmware (cermin, clamp, `K` valid/tidak valid, trim
  bertahap) dicek **manual** lewat skrip SIL sekali jalan (`K 5` → `l + l2 = 185`, `K 16` / `K x` → `ERR`),
  bukan tes otomatis, sesuai keputusan tes hardware. Flash 21%, RAM 6%.
