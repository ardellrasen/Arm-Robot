# Spec Driven Development (SDD)

Setiap permintaan yang mengubah perilaku kode harus dimulai dari **dokumen spec** di folder ini.
Aturan lengkapnya ada di [CLAUDE.md](../CLAUDE.md#spec-driven-development-wajib).

## Alur bergerbang

```
diskusi ──▶ SPEC ──▶ (setuju) ──▶ RISET + PLAN ──▶ (setuju) ──▶ TASKS ──▶ (setuju) ──▶ IMPLEMENTASI + TES
   │          │                       │                            │                       │
 tanya     spec.md                 plan.md                      tasks.md          kode + tes, satu task
 jawab   Status: draft        (riset dulu, lalu plan)        (tiap task ada tes)     per langkah, pytest hijau
```

Tidak boleh lanjut ke fase berikutnya sebelum fase sekarang disetujui pemilik proyek di giliran
percakapan **berikutnya**. Spec, plan, dan tasks tidak boleh ditulis lalu langsung dieksekusi
dalam satu giliran.

## Status spec

| Status | Arti |
| --- | --- |
| `draft` | Sedang didiskusikan. Masih ada pertanyaan terbuka. |
| `approved` | Disetujui. Boleh lanjut ke riset dan plan. |
| `planned` | `plan.md` dan `tasks.md` disetujui. Boleh mulai implementasi. |
| `in-progress` | Sedang diimplementasikan. |
| `implemented` | Selesai, semua tes lulus, hasilnya sudah digabung ke spec baseline. |
| `rejected` / `deferred` | Tidak jadi / ditunda (alasannya ditulis di spec). |

## Indeks

| ID | Judul | Status |
| --- | --- | --- |
| [000](000-baseline/spec.md) | Baseline: sistem M1–M6 yang sudah ada | implemented (retroaktif, perlu direview) |
| [001](001-repo-structure/spec.md) | Struktur repo: `esp32/` + `digital-twin/`, Arduino CLI | implemented |
| [002](002-servo-mg996r/spec.md) | Servo base dan lengan MG996R | implemented |
| [003](003-firmware-sil/spec.md) | Firmware ESP32 asli di laptop (SIL) | implemented |
| [004](004-firmware-telemetry/spec.md) | Telemetry firmware + serial monitor | implemented (tanpa tes SIL telemetry) |
| [005](005-dual-arm-servo/spec.md) | Sendi lengan digerakkan dua MG996R (cermin) | implemented (tanpa tes SIL firmware baru) |

Peta modul (urutan pengerjaan): [CAPABILITY-MAP.md](CAPABILITY-MAP.md), status approved.

Spec baru diberi nomor berikutnya: `specs/006-<nama-pendek>/`. Templatenya ada di
[_template/](_template/).
