"""Fixture bersama untuk tes."""
from pathlib import Path

import pytest


def find_repo_root(start: Path) -> Path:
    """Naik folder sampai menemukan root repo (folder yang berisi CLAUDE.md dan specs/).

    Dipakai supaya tes tetap benar walaupun folder tes berpindah (mis. ke digital-twin/tests).
    """
    for folder in [start, *start.parents]:
        if (folder / "CLAUDE.md").is_file() and (folder / "specs").is_dir():
            return folder
    raise FileNotFoundError(f"Root repo tidak ditemukan dari {start}")


REPO_ROOT = find_repo_root(Path(__file__).resolve().parent)
SKETCH_DIR = REPO_ROOT / "esp32" / "ArmRobot"


@pytest.fixture
def repo_root() -> Path:
    return REPO_ROOT


@pytest.fixture
def sketch_dir() -> Path:
    return SKETCH_DIR
