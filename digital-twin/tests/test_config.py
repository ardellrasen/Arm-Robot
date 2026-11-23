"""Tes config (spec 005: servos.lengan2.trim untuk servo lengan kanan GPIO 26)."""
import pytest

from app.config import ConfigError, config_from_dict, load_config


def test_default_trim_zero():
    assert config_from_dict({}).servos.lengan2.trim == 0


@pytest.mark.parametrize("trim", [-15, -3, 0, 7, 15])
def test_trim_in_range_ok(trim):
    assert config_from_dict({"servos": {"lengan2": {"trim": trim}}}).servos.lengan2.trim == trim


@pytest.mark.parametrize("trim", [16, -16, 90])
def test_trim_out_of_range_rejected(trim):
    with pytest.raises(ConfigError, match="trim"):
        config_from_dict({"servos": {"lengan2": {"trim": trim}}})


@pytest.mark.parametrize("trim", [2.5, "3", True])
def test_trim_not_integer_rejected(trim):
    with pytest.raises(ConfigError):
        config_from_dict({"servos": {"lengan2": {"trim": trim}}})


def test_unknown_lengan2_key_rejected():
    with pytest.raises(ConfigError, match="Kunci tidak dikenal"):
        config_from_dict({"servos": {"lengan2": {"offset": 3}}})


def test_repo_config_loads():
    cfg = load_config()
    assert -15 <= cfg.servos.lengan2.trim <= 15
