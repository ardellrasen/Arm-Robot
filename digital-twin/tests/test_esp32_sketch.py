"""Tes sketch ESP32 (esp32/ArmRobot): versi terkunci di sketch.yaml dan kompilasi dengan Arduino CLI."""
import shutil
import subprocess

import pytest
import yaml


def test_sketch_yaml_pins_versions(sketch_dir):
    """sketch.yaml harus mengunci board, core, dan library supaya build sama di semua laptop."""
    data = yaml.safe_load((sketch_dir / "sketch.yaml").read_text(encoding="utf-8"))
    name = data["default_profile"]
    profile = data["profiles"][name]
    assert profile["fqbn"] == "esp32:esp32:esp32"
    platforms = [p["platform"] for p in profile["platforms"]]
    assert "esp32:esp32 (3.3.12)" in platforms
    assert "ESP32Servo (3.2.1)" in profile["libraries"]


def test_sketch_folder_matches_ino_name(sketch_dir):
    """Arduino CLI mewajibkan nama .ino sama dengan nama foldernya."""
    inos = sorted(p.name for p in sketch_dir.glob("*.ino"))
    assert inos == ["ArmRobot.ino"]


@pytest.mark.skipif(shutil.which("arduino-cli") is None, reason="arduino-cli tidak terpasang")
def test_esp32_sketch_compiles(sketch_dir, tmp_path):
    """Sketch harus bisa dikompilasi dengan profil default di sketch.yaml.

    Build pertama di laptop baru bisa ~12 menit (mengunduh core), berikutnya ~20 detik.
    """
    assert sketch_dir.is_dir(), f"Folder sketch tidak ada: {sketch_dir}"
    result = subprocess.run(
        ["arduino-cli", "compile", str(sketch_dir), "--build-path", str(tmp_path / "build")],
        capture_output=True, text=True, timeout=20 * 60,
    )
    assert result.returncode == 0, f"Kompilasi gagal:\n{result.stdout}\n{result.stderr}"
