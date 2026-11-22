"""Console manual untuk ESP32.

  python tools/serial_console.py --port COM5     # robot asli
  python tools/serial_console.py                 # robot asli, port otomatis (serial.port: auto)
  python tools/serial_console.py --mock          # firmware asli di laptop (SIL, butuh g++)

Ketik perintah protokol, mis.:  A 90 90 0   A 120 60 1   H   P   S 2   G 20 80   T 0   T 1
Firmware mengirim laporan status "T posisi | target | AKTIF/TAHAN/PULANG" (spec 004).
Perintah lokal: 'quit'.
"""
from __future__ import annotations

import argparse
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import load_config  # noqa: E402
from app import sil  # noqa: E402


class SimDevice:
    """Firmware ASLI dijalankan di laptop (program SIL), diajak bicara lewat stdin/stdout."""

    def __init__(self):
        import subprocess
        exe = sil.build_sil().exe
        self.proc = subprocess.Popen([str(exe), "--clock", "real"], stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=0)
        print("Firmware asli berjalan di laptop (SIL).")
        threading.Thread(target=self._reader, daemon=True).start()

    def _reader(self):
        for raw in iter(self.proc.stdout.readline, b""):
            s = raw.decode("ascii", errors="replace").strip()
            if s:
                print(f"< {s}")

    def send(self, line: str):
        self.proc.stdin.write((line + "\n").encode("ascii"))
        self.proc.stdin.flush()

    def extra(self, line: str) -> bool:
        return False

    def close(self):
        try:
            self.proc.stdin.close()
            self.proc.wait(timeout=1.0)
        except Exception:
            self.proc.kill()


class RealDevice:
    def __init__(self, port: str, baud: int):
        import serial
        self.ser = serial.Serial(port, baud, timeout=0.1)
        print(f"Terhubung ke {port} @ {baud}. Menunggu READY (ESP32 biasanya reset saat port dibuka)...")
        self._stop = False
        threading.Thread(target=self._reader, daemon=True).start()

    def _reader(self):
        buf = b""
        while not self._stop:
            try:
                buf += self.ser.read(256)
            except Exception as e:
                print(f"[ERROR] {e}")
                return
            while b"\n" in buf:
                raw, buf = buf.split(b"\n", 1)
                s = raw.decode("ascii", errors="replace").strip()
                if s:
                    print(f"< {s}")

    def send(self, line: str):
        self.ser.write((line + "\n").encode("ascii"))

    def extra(self, line: str) -> bool:
        return False

    def close(self):
        self._stop = True
        self.ser.close()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--port")
    p.add_argument("--mock", action="store_true")
    p.add_argument("--config")
    a = p.parse_args()
    cfg = load_config(a.config)
    if a.mock:
        try:
            dev = SimDevice()
        except (sil.SilUnavailable, sil.SilBuildError) as e:
            print(f"[SIL] {e}")
            return
    else:
        port = a.port or cfg.serial.port
        if port.lower() == "auto":
            from app.ports import list_esp32_ports
            cands = list_esp32_ports()
            if not cands:
                print("ESP32 tidak ditemukan (CP2102/CH340/CH9102). Colok board atau pakai --port COMx.")
                return
            port = cands[0].device
            print(f"Port otomatis: {port} ({cands[0].chip})")
        dev = RealDevice(port, cfg.serial.baud)
    print("Ketik perintah (quit untuk keluar). Ingat: tanpa perintah A selama 1 s robot menahan "
          "posisi, 10 s pulang ke home.")
    try:
        while True:
            line = input("> ").strip()
            if not line:
                continue
            if line.lower() in ("quit", "exit", "q"):
                break
            if not dev.extra(line.lower()):
                dev.send(line)
                time.sleep(0.05)
    except (KeyboardInterrupt, EOFError):
        pass
    finally:
        dev.close()


if __name__ == "__main__":
    main()
