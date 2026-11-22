"""Laporan status dari firmware (spec 004).

Format satu baris (firmware -> laptop):
    T <posisi base> <posisi lengan> <posisi grip> | <target base> <target lengan> <target grip> | <status>
    contoh: T 93 90 20 | 120 90 20 | AKTIF
status: AKTIF (menerima A), TAHAN (> 1 s tanpa A), PULANG (> 10 s tanpa A, atau perintah H).
Pesan koneksi: "INFO terhubung", "INFO terputus".
"""
from __future__ import annotations

import re
from dataclasses import dataclass

STATES = ("AKTIF", "TAHAN", "PULANG")
_T_RE = re.compile(r"T (\d{1,3}) (\d{1,3}) (\d{1,3}) \| (\d{1,3}) (\d{1,3}) (\d{1,3}) \| (AKTIF|TAHAN|PULANG)")


@dataclass(frozen=True)
class FirmwareStatus:
    pos: tuple[int, int, int]       # sudut yang sedang ditulis ke servo (base, lengan, grip)
    target: tuple[int, int, int]    # sudut tujuan setelah clamp
    state: str                      # AKTIF | TAHAN | PULANG


def parse_telemetry(line: str) -> FirmwareStatus | None:
    """Baris `T ...` -> FirmwareStatus, atau None kalau bukan laporan yang valid."""
    m = _T_RE.fullmatch(line.strip())
    if not m:
        return None
    v = [int(x) for x in m.groups()[:6]]
    if any(x > 180 for x in v):
        return None
    return FirmwareStatus(tuple(v[:3]), tuple(v[3:]), m.group(7))  # type: ignore[arg-type]


def is_info(line: str) -> bool:
    return line.startswith("INFO ")


def is_telemetry(line: str) -> bool:
    return line.startswith("T ") and parse_telemetry(line) is not None
