"""Laporan status dari firmware (spec 004, diperluas spec 005).

Format satu baris (firmware -> laptop):
    T <posisi b l g [l2]> | <target b l g [l2]> | <status>
    contoh (spec 005): T 90 60 20 120 | 90 60 20 120 | AKTIF
    contoh (spec 004): T 93 90 20 | 120 90 20 | AKTIF
b = base, l = lengan (servo kiri, GPIO 14), g = gripper, l2 = servo lengan kanan (GPIO 26),
yaitu cerminan lengan: l2 = 180 - l + trim. Kedua kelompok harus sama panjang (3 atau 4 angka).
status: AKTIF (menerima A), TAHAN (> 1 s tanpa A), PULANG (> 10 s tanpa A, atau perintah H).
Pesan koneksi: "INFO terhubung", "INFO terputus".
"""
from __future__ import annotations

import re
from dataclasses import dataclass

STATES = ("AKTIF", "TAHAN", "PULANG")
_GROUP = r"(\d{1,3}(?: \d{1,3}){2,3})"
_T_RE = re.compile(rf"T {_GROUP} \| {_GROUP} \| (AKTIF|TAHAN|PULANG)")


@dataclass(frozen=True)
class FirmwareStatus:
    pos: tuple[int, int, int]       # sudut yang sedang ditulis ke servo (base, lengan, grip)
    target: tuple[int, int, int]    # sudut tujuan setelah clamp
    state: str                      # AKTIF | TAHAN | PULANG
    arm2_pos: int | None = None     # servo lengan kanan (spec 005); None untuk firmware lama
    arm2_target: int | None = None


def parse_telemetry(line: str) -> FirmwareStatus | None:
    """Baris `T ...` -> FirmwareStatus, atau None kalau bukan laporan yang valid."""
    m = _T_RE.fullmatch(line.strip())
    if not m:
        return None
    pos = [int(x) for x in m.group(1).split()]
    target = [int(x) for x in m.group(2).split()]
    if len(pos) != len(target) or any(x > 180 for x in pos + target):
        return None
    four = len(pos) == 4
    return FirmwareStatus(
        tuple(pos[:3]), tuple(target[:3]), m.group(3),  # type: ignore[arg-type]
        pos[3] if four else None, target[3] if four else None)


def is_info(line: str) -> bool:
    return line.startswith("INFO ")


def is_telemetry(line: str) -> bool:
    return line.startswith("T ") and parse_telemetry(line) is not None
