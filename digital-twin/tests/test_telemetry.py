"""Tes parser laporan status firmware (spec 004)."""
import pytest

from app.telemetry import is_info, is_telemetry, parse_telemetry


def test_parse_valid_report():
    st = parse_telemetry("T 93 90 20 | 120 90 80 | AKTIF")
    assert st.pos == (93, 90, 20) and st.target == (120, 90, 80) and st.state == "AKTIF"
    assert parse_telemetry("  T 160 160 180 | 160 160 180 | PULANG\r\n").state == "PULANG"


@pytest.mark.parametrize("line", [
    "T 93 90 | 120 90 80 | AKTIF",          # kurang angka
    "T 93 90 20 | 120 90 80 | DIAM",        # status tidak dikenal
    "T 93 90 20 120 90 80 AKTIF",           # tanpa pemisah
    "T 93 90 200 | 120 90 80 | AKTIF",      # > 180
    "T -1 90 20 | 120 90 80 | AKTIF",       # negatif
    "READY", "OK", "", "T 0",
])
def test_reject_invalid(line):
    assert parse_telemetry(line) is None


def test_helpers():
    assert is_telemetry("T 90 90 20 | 90 90 20 | TAHAN")
    assert not is_telemetry("T 1")
    assert is_info("INFO terhubung") and not is_info("OK")
