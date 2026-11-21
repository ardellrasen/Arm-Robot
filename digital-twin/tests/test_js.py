"""Menjalankan tes logika JavaScript UI (`node --test tests/js`) dari pytest."""
import shutil
import subprocess
from pathlib import Path

import pytest

TWIN_ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.skipif(shutil.which("node") is None, reason="node tidak terpasang")
def test_node_unit_tests():
    result = subprocess.run(
        ["node", "--test", "tests/js/*.test.mjs"],
        cwd=TWIN_ROOT, capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, f"node --test gagal:\n{result.stdout}\n{result.stderr}"
