"""Mencari port serial ESP32 secara otomatis (spec 004, `serial.port: auto`).

ESP32 DevKit V1 tersambung lewat chip USB-serial. Port dikenali dari VID:PID chip itu, bukan dari
nama driver (yang bisa berbeda bahasa/versi).
"""
from __future__ import annotations

from dataclasses import dataclass

# (VID, PID) -> nama chip
KNOWN_CHIPS: dict[tuple[int, int], str] = {
    (0x10C4, 0xEA60): "CP2102",
    (0x1A86, 0x7523): "CH340",
    (0x1A86, 0x55D4): "CH9102",
}


@dataclass(frozen=True)
class PortCandidate:
    device: str     # mis. "COM7"
    chip: str       # mis. "CP2102"


def _port_key(device: str):
    """Urutan stabil: COM3 sebelum COM10."""
    digits = "".join(c for c in device if c.isdigit())
    return (device.rstrip("0123456789"), int(digits) if digits else 0, device)


def find_esp32_ports(comports) -> list[PortCandidate]:
    """Dari hasil `serial.tools.list_ports.comports()`, ambil port yang chipnya dikenali."""
    found = []
    for p in comports:
        chip = KNOWN_CHIPS.get((getattr(p, "vid", None), getattr(p, "pid", None)))
        if chip:
            found.append(PortCandidate(p.device, chip))
    return sorted(found, key=lambda c: _port_key(c.device))


def list_esp32_ports() -> list[PortCandidate]:
    from serial.tools import list_ports
    return find_esp32_ports(list_ports.comports())
