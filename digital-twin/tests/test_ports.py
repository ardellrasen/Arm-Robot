"""Tes pencarian port ESP32 otomatis (spec 004, `serial.port: auto`)."""
from dataclasses import dataclass

from app.ports import find_esp32_ports


@dataclass
class P:
    device: str
    vid: int | None
    pid: int | None


def test_known_chips_found_in_stable_order():
    ports = [P("COM10", 0x1A86, 0x7523), P("COM3", 0x10C4, 0xEA60), P("COM5", 0x1A86, 0x55D4)]
    found = find_esp32_ports(ports)
    assert [(c.device, c.chip) for c in found] == [("COM3", "CP2102"), ("COM5", "CH9102"), ("COM10", "CH340")]


def test_other_devices_ignored():
    ports = [P("COM1", None, None), P("COM4", 0x2341, 0x0043), P("COM6", 0x10C4, 0xEA60)]
    assert [c.device for c in find_esp32_ports(ports)] == ["COM6"]


def test_none_found():
    assert find_esp32_ports([]) == []
    assert find_esp32_ports([P("COM1", None, None)]) == []
