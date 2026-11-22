"""Tes jalur MODE ASLI (SerialLink) memakai port serial palsu.

Di balik port palsu ada penjawab sederhana (bukan tiruan firmware): READY saat dibuka, OK untuk
S/G/P, dan laporan T yang diatur tes. Membuktikan: tunggu READY -> setup (S, G) -> perintah A sampai
-> posisi dari laporan T -> auto-reconnect -> port otomatis.
"""
import threading
import time

from app.config import Config
from app.link import SerialLink
from app.ports import PortCandidate
from app.servo_map import ServoAngles


class FakeSerial:
    def __init__(self, greeting=b"READY\n"):
        self.out = bytearray(greeting)
        self.lines = []
        self.lock = threading.Lock()
        self.broken = False

    def emit(self, line: str):
        with self.lock:
            self.out += (line + "\r\n").encode()

    def read(self, n):
        if self.broken:
            raise OSError("kabel dicabut")
        time.sleep(0.005)
        with self.lock:
            data, self.out[:] = bytes(self.out[:n]), self.out[n:]
        return data

    def write(self, data):
        if self.broken:
            raise OSError("kabel dicabut")
        for line in data.decode().splitlines():
            self.lines.append(line)
            if line.split()[0] in ("S", "G", "P"):
                self.emit("OK")

    def close(self):
        pass


def wait_for(cond, timeout=2.0):
    t0 = time.monotonic()
    while time.monotonic() - t0 < timeout:
        if cond():
            return True
        time.sleep(0.01)
    return False


def install_fake(monkeypatch, greeting=b"READY\n"):
    fakes = []

    def fake_open(self):
        port = self._resolve_port()
        f = FakeSerial(greeting)
        fakes.append(f)
        with self._lock:
            self.port = port
            self._ser = f
            self._ready = False

    monkeypatch.setattr(SerialLink, "_open", fake_open)
    return fakes


def test_serial_link_end_to_end(monkeypatch):
    fakes = install_fake(monkeypatch)
    link = SerialLink(Config(), port="FAKE")
    try:
        assert wait_for(lambda: (link.update(), link.connected)[1])
        link.update()                                   # kirim setup
        assert "S 3" in fakes[0].lines and "G 20 80" in fakes[0].lines
        assert link.send_angles(ServoAngles(120, 60, 1))
        assert fakes[0].lines[-1] == "A 120 60 1"

        fakes[0].emit("INFO terhubung")
        fakes[0].emit("T 93 87 30 | 120 60 80 | AKTIF")
        assert wait_for(lambda: (link.update(), link.estimated_position())[1] == (93, 87, 30))
        assert "< INFO terhubung" in link.log

        # cabut kabel -> link putus -> sambung lagi otomatis
        fakes[0].broken = True
        assert wait_for(lambda: len(fakes) >= 2, timeout=3.0)
        assert link.estimated_position() is None        # laporan lama dibuang saat putus
        assert wait_for(lambda: (link.update(), link.connected)[1])
        link.update()
        assert link.send_angles(ServoAngles(100, 90, 0))
        assert fakes[-1].lines[-1] == "A 100 90 0"
    finally:
        link.close()


def test_report_counts_as_ready_when_firmware_already_running(monkeypatch):
    fakes = install_fake(monkeypatch, greeting=b"T 90 90 20 | 90 90 20 | PULANG\r\n")
    link = SerialLink(Config(), port="FAKE")
    try:
        assert wait_for(lambda: (link.update(), link.connected)[1])
        link.update()
        assert "S 3" in fakes[0].lines
    finally:
        link.close()


def test_auto_port_uses_detected_esp32(monkeypatch):
    import app.ports
    monkeypatch.setattr(app.ports, "list_esp32_ports",
                        lambda: [PortCandidate("COM7", "CP2102"), PortCandidate("COM9", "CH340")])
    install_fake(monkeypatch)
    link = SerialLink(Config())                         # config default: serial.port = auto
    try:
        assert link.auto_port
        assert wait_for(lambda: (link.update(), link.connected)[1])
        assert link.port == "COM7"
        assert any(t.direction == "sys" and "COM7 (CP2102)" in t.text for t in link.traffic)
    finally:
        link.close()


def test_auto_port_keeps_searching(monkeypatch):
    import app.ports
    monkeypatch.setattr(app.ports, "list_esp32_ports", lambda: [])
    link = SerialLink(Config(), port="auto")
    try:
        assert wait_for(lambda: "tidak ditemukan" in link.status_text, timeout=2.0)
        assert not link.connected
    finally:
        link.close()
