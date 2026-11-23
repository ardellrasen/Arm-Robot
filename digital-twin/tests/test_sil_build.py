"""Tes build program SIL (spec 003): ArmRobot.ino asli + lapisan Arduino tiruan, dikompilasi g++."""
import hashlib

import pytest

from app import sil

needs_gxx = pytest.mark.skipif(sil.find_gxx() is None, reason="g++ tidak ditemukan (lihat README: pasang WinLibs)")

# Hash ArmRobot.ino terakhir (spec 005: servo lengan kanan GPIO 26, perintah K, laporan T 4 sudut).
# Kalau spec lain sengaja mengubah firmware, perbarui nilai ini di spec tersebut.
FIRMWARE_SHA256 = "e09571f236da2b02ad65cdcf43ede91e8665d2ab32fd3d59c5978c3deab6dcea"


def test_firmware_not_modified(sketch_dir):
    # akhir baris disamakan ke LF: git di Windows bisa checkout sebagai CRLF
    data = (sketch_dir / "ArmRobot.ino").read_bytes().replace(b"\r\n", b"\n")
    digest = hashlib.sha256(data).hexdigest()
    assert digest == FIRMWARE_SHA256


def test_stamp_changes_when_source_or_flags_change(tmp_path):
    a = tmp_path / "a.h"
    a.write_text("int x = 1;")
    s1 = sil.compute_stamp([a], ["-O2"])
    assert sil.compute_stamp([a], ["-O2"]) == s1          # sama → stempel sama
    a.write_text("int x = 2;")
    assert sil.compute_stamp([a], ["-O2"]) != s1          # isi berubah
    a.write_text("int x = 1;")
    assert sil.compute_stamp([a], ["-O0"]) != s1          # flag berubah


def test_sources_include_firmware_and_fakes():
    names = {p.name for p in sil.source_files()}
    assert {"ArmRobot.ino", "Arduino.h", "ESP32Servo.h", "sil_main.cpp"} <= names


@needs_gxx
def test_build_creates_exe_then_skips(tmp_path):
    first = sil.build_sil(build_dir=tmp_path)
    assert first.built and first.exe.is_file()
    second = sil.build_sil(build_dir=tmp_path)
    assert not second.built and second.exe == first.exe   # tidak ada perubahan → tidak dikompilasi ulang


@needs_gxx
def test_rebuild_when_stamp_differs(tmp_path):
    sil.build_sil(build_dir=tmp_path)
    (tmp_path / sil.STAMP_NAME).write_text("stempel lama")
    assert sil.build_sil(build_dir=tmp_path).built


def test_missing_gxx_raises_clear_error(monkeypatch, tmp_path):
    monkeypatch.setattr(sil, "find_gxx", lambda: None)
    with pytest.raises(sil.SilUnavailable, match="g\\+\\+"):
        sil.build_sil(build_dir=tmp_path)
