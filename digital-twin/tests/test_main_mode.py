"""Tes pemilihan mode di app.main (spec 003: mode `sil`)."""
import pytest

from app import main as app_main
from app import sil
from app.config import Config


@pytest.mark.parametrize("argv, mock, expected", [
    ([], True, "sim"),
    ([], False, "real"),
    (["--mode", "real"], True, "real"),
    (["--mode", "sim"], False, "sim"),
    (["--mode", "sil"], True, "sil"),
    (["--mock"], False, "sim"),
])
def test_select_mode(argv, mock, expected):
    cfg = Config()
    cfg.serial.mock = mock
    assert app_main.select_mode(app_main.parse_args(argv), cfg) == expected


def test_mode_labels():
    assert app_main.MODE_LABEL == {"sim": "SIMULASI", "real": "ASLI", "sil": "SIL"}


def test_sil_without_gxx_exits_with_hint(monkeypatch, capsys):
    monkeypatch.setattr(sil, "find_gxx", lambda: None)
    code = app_main.main(["--mode", "sil", "--demo", "--ui", "opencv", "--no-window", "--frames", "1"])
    assert code == 2
    assert "winget install" in capsys.readouterr().out


def test_manual_serial_only_when_idle_or_estop():
    from tests.fakes import FakeLink
    link = FakeLink()
    link.update(0.0)
    assert app_main.handle_manual_serial(link, "IDLE", "P") and link.sent[-1] == "P"
    assert app_main.handle_manual_serial(link, "ESTOP", "T 0") and link.sent[-1] == "T 0"
    assert not app_main.handle_manual_serial(link, "LIVE", "A 100 90 0")
    assert link.sent[-1] == "T 0"                         # tidak terkirim saat aktif
    assert link.traffic[-1].direction == "sys" and "ditolak" in link.traffic[-1].text
