"""Tes tools/calibrate_servo.py (spec 005: perintah trim servo lengan kanan)."""
import pytest

from app.config import load_config
from tests.fakes import FakeLink
from tools.calibrate_servo import Calibrator, update_config_text

YAML = """servos:                         # servo_deg = offset + sign * joint_deg
  base:   {offset: 90, sign: 1, min: 20, max: 160}
  lengan: {offset: 90, sign: 1, min: 30, max: 160}
  grip:   {open: 20, close: 80}
  lengan2: {trim: 0}            # servo lengan kanan GPIO 26
"""


@pytest.fixture
def cal():
    link = FakeLink()
    link.update(0.0)                 # setup (S, G, K) sudah terkirim, seperti setelah terhubung
    c = Calibrator(link.cfg, link)
    yield c
    c._stop = True


def k_lines(link):
    return [ln for ln in link.sent if ln.startswith("K ")]


def test_trim_command_sends_k(cal):
    cal.command("trim =4")
    assert cal.cal["lengan2"]["trim"] == 4
    assert k_lines(cal.link)[-1] == "K 4"
    assert cal.cfg.servos.lengan2.trim == 4      # setup ulang (ESP32 reset) memakai trim terbaru


def test_trim_absolute_negative(cal):
    cal.command("trim =-4")
    assert cal.cal["lengan2"]["trim"] == -4 and k_lines(cal.link)[-1] == "K -4"


def test_trim_relative(cal):
    cal.command("trim +3")
    cal.command("trim -5")
    assert cal.cal["lengan2"]["trim"] == -2
    assert k_lines(cal.link)[-2:] == ["K 3", "K -2"]


@pytest.mark.parametrize("cmd", ["trim =16", "trim -16", "trim abc"])
def test_trim_out_of_range_not_sent(cal, cmd, capsys):
    before = list(cal.link.sent)
    cal.command(cmd)
    assert cal.cal["lengan2"]["trim"] == 0
    assert k_lines(cal.link) == [ln for ln in before if ln.startswith("K ")]   # tidak ada K baru
    assert "trim" in capsys.readouterr().out


def test_show_prints_trim_and_l2(cal, capsys):
    cal.link.feed("T 90 60 20 123 | 90 60 20 123 | AKTIF")
    cal.link.update(1.0)
    cal.show()
    out = capsys.readouterr().out
    assert "trim" in out and "kanan=123" in out


def test_update_config_text_writes_trim():
    cal = {
        "base": {"offset": 90, "sign": 1, "min": 20, "max": 160},
        "lengan": {"offset": 90, "sign": 1, "min": 30, "max": 160},
        "grip": {"open": 20, "close": 80},
        "lengan2": {"trim": -6},
    }
    out = update_config_text(YAML, cal)
    assert "  lengan2: {trim: -6}" in out


def test_update_config_text_keeps_comments():
    cal = {
        "base": {"offset": 90, "sign": 1, "min": 20, "max": 160},
        "lengan": {"offset": 90, "sign": 1, "min": 30, "max": 160},
        "grip": {"open": 20, "close": 80},
        "lengan2": {"trim": 5},
    }
    out = update_config_text(YAML, cal)
    assert "# servo lengan kanan GPIO 26" in out and "# servo_deg = offset" in out


def test_update_config_text_requires_lengan2_line():
    cal = {
        "base": {"offset": 90, "sign": 1, "min": 20, "max": 160},
        "lengan": {"offset": 90, "sign": 1, "min": 30, "max": 160},
        "grip": {"open": 20, "close": 80},
        "lengan2": {"trim": 5},
    }
    with pytest.raises(RuntimeError, match="lengan2"):
        update_config_text(YAML.replace("  lengan2: {trim: 0}            # servo lengan kanan GPIO 26\n", ""), cal)


def test_save_roundtrip(tmp_path, cal):
    from app.config import DEFAULT_CONFIG_PATH
    p = tmp_path / "config.yaml"
    p.write_text(DEFAULT_CONFIG_PATH.read_text(encoding="utf-8"), encoding="utf-8")
    cal.command("trim -7")                      # dari 0 -> -7
    cal.save(p)
    assert load_config(p).servos.lengan2.trim == -7
