"""Komunikasi laptop <-> ESP32.

- `SerialLink` : MODE ASLI. pyserial, non-blocking, auto-reconnect, port otomatis (`serial.port: auto`).
- `SilLink`    : MODE SIMULASI dan SIL. Firmware ASLI (ArmRobot.ino) dijalankan di laptop lewat
                 program SIL (app/sil.py, butuh g++). Protokolnya sama persis dengan USB serial.

Posisi servo yang ditampilkan berasal dari laporan status firmware (spec 004):
    T <posisi b l g> | <target b l g> | <AKTIF|TAHAN|PULANG>
Semua baris keluar/masuk dicatat di `traffic` untuk jendela Serial monitor.
"""
from __future__ import annotations

import threading
import time
from collections import deque
from dataclasses import dataclass

from .config import Config
from .servo_map import ServoAngles
from .telemetry import FirmwareStatus, is_info, parse_telemetry

STATUS_STALE_S = 2.0      # laporan T tidak datang lebih dari ini -> dianggap terputus
TRAFFIC_MAX = 500         # baris serial yang disimpan untuk jendela Serial monitor
MANUAL_LINE_MAX = 63      # sama dengan batas baris firmware


@dataclass(frozen=True)
class TrafficLine:
    seq: int
    wall: float        # time.time()
    direction: str     # "tx" (laptop -> ESP32), "rx" (ESP32 -> laptop), "sys" (catatan aplikasi)
    text: str

    def to_dict(self) -> dict:
        return {"seq": self.seq, "t": self.wall, "dir": self.direction, "text": self.text}


# =============================================================================
class LinkBase:
    mode_name = "?"

    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.keepalive_s = cfg.serial.keepalive_ms / 1000.0
        self.last_sent: ServoAngles | None = None
        self.last_sent_t = 0.0
        self.log: deque[str] = deque(maxlen=10)   # riwayat ringkas untuk panel Log halaman utama
        self.replies: deque[str] = deque(maxlen=50)
        self.traffic: deque[TrafficLine] = deque(maxlen=TRAFFIC_MAX)
        self._traffic_lock = threading.Lock()
        self._seq = 0
        self._needs_setup = True
        self.last_status: FirmwareStatus | None = None   # laporan T terakhir dari firmware
        self.last_status_t = 0.0
        self.telemetry_on = True                          # False setelah `T 0` dikirim manual

    # --- status -------------------------------------------------------------
    def _link_up(self) -> bool:
        raise NotImplementedError

    @property
    def connected(self) -> bool:
        return self._link_up() and not self.status_stale()

    def status_stale(self, now: float | None = None) -> bool:
        """True kalau firmware pernah melapor tapi sudah > 2 s diam (dan laporan tidak dimatikan)."""
        if not self.telemetry_on or self.last_status is None:
            return False
        now = time.monotonic() if now is None else now
        return now - self.last_status_t > STATUS_STALE_S

    @property
    def status_text(self) -> str:
        raise NotImplementedError

    # --- perintah -----------------------------------------------------------
    def send_angles(self, a: ServoAngles, now: float | None = None) -> bool:
        """Kirim `A ...` hanya kalau berubah atau sudah lewat keep-alive."""
        now = time.monotonic() if now is None else now
        if a == self.last_sent and now - self.last_sent_t < self.keepalive_s:
            return False
        if self._send(a.as_command(), now):
            self.last_sent, self.last_sent_t = a, now
            return True
        return False

    def home(self) -> None:
        self.last_sent = None
        self._send("H")

    def set_speed(self, deg_per_tick: int) -> None:
        self._send(f"S {int(deg_per_tick)}")

    def set_grip_angles(self, open_deg: float, close_deg: float) -> None:
        self._send(f"G {int(round(open_deg))} {int(round(close_deg))}")

    def set_arm_trim(self, trim: int) -> None:
        """Trim servo lengan kanan (spec 005): firmware menulis 180 - lengan + trim."""
        self._send(f"K {int(trim)}")

    def ping(self) -> None:
        self._send("P")

    def send_manual(self, line: str, now: float | None = None) -> bool:
        """Kirim satu baris apa adanya (jendela Serial monitor)."""
        now = time.monotonic() if now is None else now
        line = line.strip()
        if not line or len(line) > MANUAL_LINE_MAX or not line.isascii():
            self.record("sys", f"ditolak: baris kosong, bukan ASCII, atau > {MANUAL_LINE_MAX} karakter")
            return False
        ok = self._send(line, now)
        if ok:
            parts = line.upper().split()
            if parts == ["T", "0"]:
                self.telemetry_on = False
            elif parts == ["T", "1"]:
                self.telemetry_on = True
                self.last_status_t = now      # beri waktu laporan pertama datang
        else:
            self.record("sys", "gagal kirim: ESP32 belum tersambung")
        return ok

    def update(self, now: float | None = None) -> None:
        """Panggil tiap frame: baca balasan, kirim setup setelah READY."""
        now = time.monotonic() if now is None else now
        self._update_io(now)
        if self._needs_setup and self._link_up():
            self._needs_setup = False
            self.set_speed(self.cfg.serial.speed_deg_per_tick)
            g = self.cfg.servos.grip
            self.set_grip_angles(g.open, g.close)
            self.set_arm_trim(self.cfg.servos.lengan2.trim)

    def estimated_position(self) -> tuple[float, float, float] | None:
        """Sudut servo (base, lengan, grip derajat) dari laporan firmware terakhir, atau None."""
        return self.last_status.pos if self.last_status else None

    def close(self) -> None:
        pass

    # --- riwayat serial -----------------------------------------------------
    def record(self, direction: str, text: str) -> None:
        with self._traffic_lock:
            self._seq += 1
            self.traffic.append(TrafficLine(self._seq, time.time(), direction, text))

    def traffic_since(self, seq: int) -> list[TrafficLine]:
        with self._traffic_lock:
            return [t for t in self.traffic if t.seq > seq]

    # --- internal -----------------------------------------------------------
    def _send(self, line: str, now: float | None = None) -> bool:
        now = time.monotonic() if now is None else now
        if not self._write_line(line, now):
            return False
        self.record("tx", line)
        if not line.startswith("A"):
            self.log.append(f"> {line}")
        return True

    def _on_reply(self, line: str, now: float) -> None:
        self.record("rx", line)
        status = parse_telemetry(line)
        if status is not None:
            # laporan status firmware: disimpan, tidak membanjiri log/balasan
            self.last_status, self.last_status_t = status, now
            return
        if not is_info(line):
            self.replies.append(line)
        self.log.append(f"< {line}")
        if line == "READY":
            # ESP32 (re)boot: kirim ulang setup
            self.last_sent = None
            self._needs_setup = True

    def _write_line(self, line: str, now: float) -> bool:
        raise NotImplementedError

    def _update_io(self, now: float) -> None:
        raise NotImplementedError


# =============================================================================
class SerialLink(LinkBase):
    """MODE ASLI: USB serial ke ESP32, dengan thread baca + auto-reconnect + port otomatis."""
    mode_name = "ASLI"

    def __init__(self, cfg: Config, port: str | None = None):
        super().__init__(cfg)
        import serial  # pyserial, di-import di sini agar mode lain tidak bergantung padanya
        self._serial_mod = serial
        self.port_setting = port or cfg.serial.port
        self.auto_port = self.port_setting.strip().lower() == "auto"
        self.port = "" if self.auto_port else self.port_setting
        self.baud = cfg.serial.baud
        self._ser = None
        self._lock = threading.Lock()
        self._inbox: deque[str] = deque()
        self._ready = False
        self._last_error = ""
        self._last_candidates: tuple = ()
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name="SerialLink", daemon=True)
        self._thread.start()

    def _link_up(self) -> bool:
        return self._ser is not None and self._ready

    @property
    def status_text(self) -> str:
        if self._ser is None:
            where = "otomatis" if self.auto_port else self.port
            extra = f" ({self._last_error})" if self._last_error else ""
            return f"MENCARI ESP32 ({where})...{extra}"
        if not self._ready:
            return f"{self.port}: menunggu READY"
        if self.status_stale():
            return f"{self.port}: ESP32 tidak melapor > {STATUS_STALE_S:.0f} s"
        return f"TERHUBUNG {self.port}"

    def _resolve_port(self) -> str:
        if not self.auto_port:
            return self.port_setting
        from .ports import list_esp32_ports
        cands = list_esp32_ports()
        key = tuple((c.device, c.chip) for c in cands)
        if key != self._last_candidates:
            self._last_candidates = key
            if cands:
                names = ", ".join(f"{c.device} ({c.chip})" for c in cands)
                self.record("sys", f"port otomatis: kandidat {names}; dipakai {cands[0].device}")
        if not cands:
            raise OSError("ESP32 tidak ditemukan")
        return cands[0].device

    def _open(self) -> None:
        port = self._resolve_port()
        s = self._serial_mod.Serial()
        s.port, s.baudrate = port, self.baud
        s.timeout, s.write_timeout = 0.05, 0.05
        s.open()
        with self._lock:
            self.port = port
            self._ser = s
            self._ready = False
        self._last_error = ""
        # Fallback: kalau firmware sudah jalan (tidak reset saat port dibuka), READY tidak datang.
        # Kirim ping; balasan OK (atau laporan T) juga dianggap tanda siap.
        threading.Timer(2.5, self._ping_if_not_ready).start()

    def _ping_if_not_ready(self) -> None:
        if self._ser is not None and not self._ready:
            self._raw_write("P")

    def _drop(self, err: Exception | str) -> None:
        with self._lock:
            if self._ser is not None:
                try:
                    self._ser.close()
                except Exception:
                    pass
            self._ser = None
            self._ready = False
        self._last_error = str(err)[:40]
        self.last_sent = None
        self.last_status = None

    def _run(self) -> None:
        buf = b""
        while not self._stop.is_set():
            if self._ser is None:
                try:
                    self._open()
                    buf = b""
                except Exception as e:
                    self._last_error = str(e)[:40] if isinstance(e, OSError) and "ESP32" in str(e) \
                        else type(e).__name__
                    self._stop.wait(1.0)
                    continue
            try:
                chunk = self._ser.read(256)
            except Exception as e:
                self._drop(e)
                continue
            if chunk:
                buf += chunk
                while b"\n" in buf:
                    raw, buf = buf.split(b"\n", 1)
                    line = raw.decode("ascii", errors="replace").strip()
                    if line:
                        self._inbox.append(line)

    def _raw_write(self, line: str) -> bool:
        with self._lock:
            ser = self._ser
            if ser is None:
                return False
            try:
                ser.write((line + "\n").encode("ascii"))
                return True
            except Exception as e:
                err = e
        self._drop(err)
        return False

    def _write_line(self, line: str, now: float) -> bool:
        if not self._ready:
            return False
        return self._raw_write(line)

    def _update_io(self, now: float) -> None:
        while self._inbox:
            line = self._inbox.popleft()
            if not self._ready and (line in ("READY", "OK") or parse_telemetry(line)):
                self._ready = True
                if line != "READY":
                    # firmware sudah berjalan sebelum port dibuka (tidak reboot)
                    self.log.append("< firmware sudah berjalan (siap)")
                    self.last_sent = None
                    self._needs_setup = True
            self._on_reply(line, now)

    def close(self) -> None:
        self._stop.set()
        self._thread.join(timeout=1.0)
        self._drop("ditutup")


# =============================================================================
class SilLink(LinkBase):
    """MODE SIMULASI / SIL (spec 003-004): firmware ESP32 ASLI dijalankan di laptop sebagai proses anak.

    Protokol sama persis dengan USB serial, lewat stdin/stdout program SIL. Posisi servo datang dari
    laporan `T` firmware, sama seperti di mode asli.
    """

    def __init__(self, cfg: Config, exe=None, verbose: bool = False, mode_name: str = "SIL"):
        super().__init__(cfg)
        from . import sil
        import subprocess
        self.mode_name = mode_name
        self.verbose = verbose
        self.exe = exe or sil.build_sil().exe          # SilUnavailable / SilBuildError kalau gagal
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        self._proc = subprocess.Popen([str(self.exe), "--clock", "real"], stdin=subprocess.PIPE,
                                      stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                      bufsize=0, creationflags=flags)
        self._inbox: deque[str] = deque()
        self._ready = False
        self._plugged = True
        threading.Thread(target=self._read_stdout, name="SilLink-out", daemon=True).start()
        threading.Thread(target=self._drain_stderr, name="SilLink-err", daemon=True).start()

    # --- status -------------------------------------------------------------
    @property
    def process_alive(self) -> bool:
        return self._proc.poll() is None

    def _link_up(self) -> bool:
        return self._ready and self.process_alive and self._plugged

    @property
    def status_text(self) -> str:
        if not self.process_alive:
            return f"SIL berhenti (kode {self._proc.returncode})"
        if not self._plugged:
            return f"{self.mode_name}: kabel virtual 'dicabut'"
        if not self._ready:
            return f"{self.mode_name}: menunggu READY"
        if self.status_stale():
            return f"{self.mode_name}: firmware tidak melapor > {STATUS_STALE_S:.0f} s"
        return f"{self.mode_name}: firmware asli di laptop"

    def toggle_unplug(self) -> None:
        """Pura-pura cabut/colok kabel USB (untuk menguji watchdog dan auto-reconnect)."""
        self._plugged = not self._plugged
        self.record("sys", "kabel virtual dicolok" if self._plugged else "kabel virtual dicabut")
        if self._plugged:
            self.last_sent = None
            self._needs_setup = True
            self.last_status_t = time.monotonic()

    # --- I/O ----------------------------------------------------------------
    def _read_stdout(self) -> None:
        for raw in iter(self._proc.stdout.readline, b""):
            line = raw.decode("ascii", errors="replace").strip()
            if line:
                self._inbox.append(line)

    def _drain_stderr(self) -> None:
        # laporan POS program SIL tidak dipakai di sini, tapi harus dibaca agar pipa tidak penuh
        for _ in iter(self._proc.stderr.readline, b""):
            pass

    def _write_line(self, line: str, now: float) -> bool:
        if not self._ready or not self.process_alive or not self._plugged:
            return False
        try:
            self._proc.stdin.write((line + "\n").encode("ascii"))
            self._proc.stdin.flush()
        except (OSError, ValueError):
            return False
        if self.verbose:
            print(f"[{self.mode_name}] > {line}")
        return True

    def _update_io(self, now: float) -> None:
        while self._inbox:
            line = self._inbox.popleft()
            if not self._plugged:
                continue                           # kabel "dicabut": balasan tidak sampai
            if self.verbose:
                print(f"[{self.mode_name}] < {line}")
            if line == "READY":
                self._ready = True
            self._on_reply(line, now)

    def close(self) -> None:
        try:
            self._proc.stdin.close()               # program SIL berhenti saat stdin ditutup
            self._proc.wait(timeout=1.0)
        except Exception:
            pass
        if self.process_alive:
            self._proc.kill()
            self._proc.wait(timeout=1.0)


MODES = ("sim", "real", "sil")


def make_link(cfg: Config, mode: str, port: str | None = None, verbose: bool = False) -> LinkBase:
    """mode: "sim" / "sil" (firmware asli di laptop, butuh g++) atau "real" (ESP32 via USB)."""
    if mode == "sim":
        return SilLink(cfg, verbose=verbose, mode_name="SIMULASI")
    if mode == "sil":
        return SilLink(cfg, verbose=verbose, mode_name="SIL")
    if mode == "real":
        return SerialLink(cfg, port)
    raise ValueError(f"mode tidak dikenal: {mode}")
