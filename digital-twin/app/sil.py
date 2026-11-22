"""SIL (software-in-the-loop, spec 003): firmware ESP32 asli dikompilasi dan dijalankan di laptop.

- `find_gxx()`     : cari g++ (PATH, lalu folder paket WinGet WinLibs).
- `build_sil()`    : kompilasi `esp32/ArmRobot/ArmRobot.ino` + lapisan tiruan `sil/` ke
                     `build/sil/arm_robot_sil.exe`, hanya kalau sumber atau flag berubah.
- `run_sil_script()`: jalankan program SIL dengan jam terkendali (untuk tes).
Penjelasan sederhana: specs/003-firmware-sil/sil-explanation.md
"""
from __future__ import annotations

import glob
import hashlib
import os
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from .telemetry import FirmwareStatus, is_info, is_telemetry, parse_telemetry

TWIN_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = TWIN_ROOT.parent
FIRMWARE = REPO_ROOT / "esp32" / "ArmRobot" / "ArmRobot.ino"
SIL_DIR = TWIN_ROOT / "sil"
DEFAULT_BUILD_DIR = TWIN_ROOT / "build" / "sil"
EXE_NAME = "arm_robot_sil.exe" if os.name == "nt" else "arm_robot_sil"
STAMP_NAME = "stamp.txt"
CXXFLAGS = ["-std=c++17", "-O2", "-Wall", "-static"]
LIBS = ["-lwinmm"] if os.name == "nt" else ["-pthread"]

INSTALL_HINT = ("g++ tidak ditemukan. Pasang sekali dengan:\n"
                "  winget install --id BrechtSanders.WinLibs.POSIX.UCRT --exact\n"
                "lalu buka terminal baru (lihat README, bagian Mode SIL).")


class SilUnavailable(RuntimeError):
    """g++ tidak ada, sehingga SIL tidak bisa dibangun."""


class SilBuildError(RuntimeError):
    """Kompilasi gagal; pesan berisi output compiler."""


@dataclass
class BuildResult:
    exe: Path
    built: bool          # True kalau benar-benar dikompilasi ulang


@dataclass
class SilRun:
    """Hasil satu skenario jam terkendali."""
    stdout: list[str]                              # semua baris dari firmware (tanpa "\r\n")
    positions: list[tuple[int, int, int, int]]     # (ms, base, lengan, grip) setiap kali berubah
    serial: list[tuple[int, str]] = field(default_factory=list)   # (ms, baris) dari firmware

    @property
    def replies(self) -> list[str]:
        """Balasan perintah (READY/OK/ERR), tanpa laporan status T dan INFO."""
        return [ln for ln in self.stdout if not (is_telemetry(ln) or is_info(ln))]

    @property
    def telemetry(self) -> list[tuple[int, FirmwareStatus]]:
        return [(ms, st) for ms, ln in self.serial if (st := parse_telemetry(ln))]

    @property
    def info(self) -> list[tuple[int, str]]:
        return [(ms, ln) for ms, ln in self.serial if is_info(ln)]

    def pos_at(self, ms: int) -> tuple[int, int, int]:
        """Sudut servo yang berlaku pada waktu `ms` (laporan POS terakhir sebelum/pada ms)."""
        cur = self.positions[0][1:]
        for p in self.positions:
            if p[0] > ms:
                break
            cur = p[1:]
        return cur


def parse_pos(line: str) -> tuple[int, int, int, int] | None:
    """'POS <ms> <b> <l> <g>' -> tuple, atau None kalau bukan laporan posisi."""
    parts = line.split()
    if len(parts) == 5 and parts[0] == "POS":
        try:
            return tuple(int(v) for v in parts[1:])  # type: ignore[return-value]
        except ValueError:
            return None
    return None


def run_sil_script(lines: list[str], exe: Path | None = None, timeout: float = 60) -> SilRun:
    """Jalankan program SIL dengan `--clock manual`; `lines` = baris serial dan/atau `#ADV <ms>`."""
    exe = Path(exe) if exe else build_sil().exe
    result = subprocess.run([str(exe), "--clock", "manual"], input="\n".join(lines) + "\n",
                            capture_output=True, text=True, timeout=timeout)
    out = [ln.strip() for ln in result.stdout.splitlines() if ln.strip()]
    pos = [p for p in (parse_pos(ln) for ln in result.stderr.splitlines()) if p]
    serial = []
    for ln in result.stderr.splitlines():
        parts = ln.split(" ", 2)
        if len(parts) == 3 and parts[0] == "SER" and parts[1].isdigit():
            serial.append((int(parts[1]), parts[2].strip()))
    return SilRun(out, pos, serial)


def find_gxx() -> str | None:
    """Path g++ atau None. PATH dulu, lalu folder paket WinGet (PATH baru belum terbaca di shell lama)."""
    found = shutil.which("g++")
    if found:
        return found
    local = os.environ.get("LOCALAPPDATA")
    if local:
        pattern = os.path.join(local, "Microsoft", "WinGet", "Packages",
                               "BrechtSanders.WinLibs*", "mingw64", "bin", "g++.exe")
        hits = sorted(glob.glob(pattern))
        if hits:
            return hits[-1]
    return None


def source_files() -> list[Path]:
    """Semua file yang memengaruhi hasil build: firmware asli + lapisan tiruan."""
    fakes = sorted(p for p in SIL_DIR.rglob("*") if p.suffix in (".h", ".cpp"))
    return [FIRMWARE, *fakes]


def compute_stamp(files: list[Path], flags: list[str]) -> str:
    """Sidik jari isi file + flag. Berubah → harus build ulang."""
    h = hashlib.sha256()
    for f in files:
        h.update(f.name.encode())
        h.update(f.read_bytes())
    h.update(" ".join(flags).encode())
    return h.hexdigest()


def build_sil(build_dir: Path | None = None, force: bool = False) -> BuildResult:
    """Kompilasi program SIL kalau perlu. Melempar SilUnavailable / SilBuildError."""
    gxx = find_gxx()
    if gxx is None:
        raise SilUnavailable(INSTALL_HINT)
    build_dir = Path(build_dir) if build_dir else DEFAULT_BUILD_DIR
    exe = build_dir / EXE_NAME
    stamp_file = build_dir / STAMP_NAME
    flags = [*CXXFLAGS, f"-I{SIL_DIR / 'include'}", *LIBS]
    stamp = compute_stamp(source_files(), flags)
    if not force and exe.is_file() and stamp_file.is_file() and stamp_file.read_text() == stamp:
        return BuildResult(exe, built=False)

    build_dir.mkdir(parents=True, exist_ok=True)
    cmd = [gxx, *CXXFLAGS, f"-I{SIL_DIR / 'include'}", str(SIL_DIR / "sil_main.cpp"),
           "-o", str(exe), *LIBS]
    env = dict(os.environ)
    env["PATH"] = str(Path(gxx).parent) + os.pathsep + env.get("PATH", "")   # DLL milik g++
    result = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=300)
    if result.returncode != 0:
        raise SilBuildError(f"Kompilasi SIL gagal:\n{result.stdout}\n{result.stderr}")
    stamp_file.write_text(stamp)
    return BuildResult(exe, built=True)
