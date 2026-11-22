"""Tes SilLink (spec 003): digital twin berbicara dengan firmware asli yang berjalan di laptop."""
import time

import pytest

from app import sil
from app.config import Config
from app.link import SilLink, make_link
from app.servo_map import ServoAngles

needs_gxx = pytest.mark.skipif(sil.find_gxx() is None, reason="g++ tidak ditemukan")


@pytest.fixture(scope="module")
def exe(tmp_path_factory):
    if sil.find_gxx() is None:
        pytest.skip("g++ tidak ditemukan")
    return sil.build_sil(build_dir=tmp_path_factory.mktemp("sil")).exe


def wait_until(link, cond, timeout=5.0, angles=None):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        link.update()
        if angles is not None:
            link.send_angles(angles)
        if cond():
            return True
        time.sleep(0.01)
    return False


@needs_gxx
def test_handshake_then_follow_angles(exe):
    link = SilLink(Config(), exe=exe)
    try:
        assert link.mode_name == "SIL"
        assert wait_until(link, lambda: link.connected), link.status_text
        # setelah READY, LinkBase mengirim S lalu G dari config -> firmware membalas OK dua kali
        assert wait_until(link, lambda: list(link.replies)[-2:] == ["OK", "OK"])
        assert list(link.replies)[0] == "READY"
        target = ServoAngles(120, 60, 1)
        assert wait_until(link, lambda: link.estimated_position() == (120, 60, Config().servos.grip.close),
                          timeout=5.0, angles=target), link.estimated_position()
    finally:
        link.close()
    assert not link.process_alive


@needs_gxx
def test_reports_stopped_process(exe):
    link = SilLink(Config(), exe=exe)
    try:
        assert wait_until(link, lambda: link.connected)
        link._proc.kill()
        assert wait_until(link, lambda: not link.connected)
        assert "berhenti" in link.status_text
    finally:
        link.close()


def test_make_link_sil_without_gxx_raises(monkeypatch):
    monkeypatch.setattr(sil, "find_gxx", lambda: None)
    with pytest.raises(sil.SilUnavailable, match="winget"):
        make_link(Config(), "sil")


@needs_gxx
def test_make_link_sim_uses_real_firmware():
    link = make_link(Config(), "sim")
    try:
        assert isinstance(link, SilLink) and link.mode_name == "SIMULASI"
        assert wait_until(link, lambda: link.connected)
        assert wait_until(link, lambda: link.last_status is not None)   # laporan T dari firmware
    finally:
        link.close()


@needs_gxx
def test_sim_unplug_and_replug(exe):
    link = SilLink(Config(), exe=exe, mode_name="SIMULASI")
    try:
        assert wait_until(link, lambda: link.connected)
        link.toggle_unplug()
        assert not link.connected and "dicabut" in link.status_text
        assert not link.send_angles(ServoAngles(100, 90, 0))
        link.toggle_unplug()
        assert wait_until(link, lambda: link.connected)
        assert wait_until(link, lambda: link.estimated_position() == (100, 90, 20),
                          timeout=5.0, angles=ServoAngles(100, 90, 0))
    finally:
        link.close()
