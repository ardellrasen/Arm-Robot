"""Link palsu untuk tes controller/web/link tanpa hardware dan tanpa g++.

Ini BUKAN tiruan firmware: tidak ada rate limit atau watchdog. Tes hanya mengatur baris yang
"diterima dari ESP32" lewat `feed()` dan melihat baris yang dikirim lewat `sent`.
"""
from app.config import Config
from app.link import LinkBase


class FakeLink(LinkBase):
    mode_name = "SIMULASI"

    def __init__(self, cfg: Config | None = None, ready: bool = True, echo_position: bool = True):
        super().__init__(cfg or Config())
        self.sent: list[str] = []
        self.up = ready
        self.echo_position = echo_position   # True: laporkan posisi = target setiap kali A dikirim
        self._inbox: list[str] = []

    def feed(self, *lines: str) -> None:
        self._inbox.extend(lines)

    def _link_up(self) -> bool:
        return self.up

    @property
    def status_text(self) -> str:
        return "palsu"

    def _write_line(self, line: str, now: float) -> bool:
        if not self.up:
            return False
        self.sent.append(line)
        parts = line.split()
        if self.echo_position and len(parts) == 4 and parts[0] == "A":
            b, l, g = int(parts[1]), int(parts[2]), int(parts[3])
            grip = self.cfg.servos.grip.close if g else self.cfg.servos.grip.open
            self.feed(f"T {b} {l} {grip:.0f} | {b} {l} {grip:.0f} | AKTIF")
        return True

    def _update_io(self, now: float) -> None:
        lines, self._inbox = self._inbox, []
        for ln in lines:
            self._on_reply(ln, now)
