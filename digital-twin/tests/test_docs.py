"""Tes dokumen utama: tidak ada rujukan ke struktur lama dan tidak ada tautan mati."""
import re

import pytest

DOCS = ["README.md", "CLAUDE.md", "SYSTEM_OVERVIEW.md", "specs/README.md", "specs/000-baseline/spec.md"]
STALE = ["PANDUAN", "firmware/", "platformio", "pio run", "MG90S"]   # MG90S: diganti MG996R (spec 002)
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")


@pytest.mark.parametrize("doc", DOCS)
def test_no_stale_paths(repo_root, doc):
    text = (repo_root / doc).read_text(encoding="utf-8")
    found = [s for s in STALE if s.lower() in text.lower()]
    assert not found, f"{doc} masih merujuk struktur lama: {found}"


@pytest.mark.parametrize("doc", DOCS)
def test_relative_links_exist(repo_root, doc):
    path = repo_root / doc
    dead = []
    for target in LINK.findall(path.read_text(encoding="utf-8")):
        if re.match(r"^[a-z]+:", target) or target.startswith("#"):
            continue  # URL luar atau anchor di file yang sama
        file_part = target.split("#")[0].split(":")[0]  # buang anchor dan ":baris"
        if not (path.parent / file_part).exists():
            dead.append(target)
    assert not dead, f"Tautan mati di {doc}: {dead}"


@pytest.mark.parametrize("doc, link", [
    ("README.md", "esp32/wiring.svg"),
    ("specs/000-baseline/spec.md", "../../esp32/wiring.svg"),
])
def test_wiring_schematic_linked(repo_root, doc, link):
    """Skematik wiring (spec 002) ada di esp32/ dan dirujuk dari README serta baseline."""
    assert (repo_root / "esp32" / "wiring.svg").is_file()
    assert f"({link})" in (repo_root / doc).read_text(encoding="utf-8")
