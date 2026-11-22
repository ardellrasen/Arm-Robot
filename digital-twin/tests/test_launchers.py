"""Tes file .bat di root repo: harus menjalankan digital twin dari folder digital-twin/."""
import pytest


@pytest.mark.parametrize("name, mode", [("jalankan_simulasi.bat", "sim"), ("jalankan_asli.bat", "real"),
                                        ("jalankan_sil.bat", "sil")])
def test_bat_files_point_to_digital_twin(repo_root, name, mode):
    bat = repo_root / name
    text = bat.read_bytes().decode("ascii")
    lines = text.split("\r\n")
    assert '\n' not in text.replace("\r\n", ""), "file .bat harus CRLF"
    assert 'cd /d "%~dp0digital-twin"' in lines
    assert f".venv\\Scripts\\python -m app.main --mode {mode} %*" in lines
    # Folder yang dirujuk .bat memang ada.
    assert (repo_root / "digital-twin" / "app" / "main.py").is_file()
