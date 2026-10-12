from pathlib import Path

import yaml
from PIL import Image

from gearlooky.config import load, load_site
from gearlooky.scaffold import scaffold


def read(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def test_scaffold_creates_category_and_appends_stubs(repo: Path, config: Path) -> None:
    Image.new("RGB", (4, 4)).save(repo / "raw" / "Compressors & Limiters" / "Extra  One .png")
    (repo / "raw" / "FX").mkdir()
    Image.new("RGB", (4, 4)).save(repo / "raw" / "FX" / "Echo Boy.png")
    cat_file = repo / "config" / "categories" / "compressors-limiters.yaml"
    before = read(cat_file)["plugins"]

    result = scaffold(load_site(config))
    assert result.problems == [] and len(result.added) == 3

    after = read(cat_file)["plugins"]
    assert after[:2] == before  # existing entries untouched
    assert after[2] == {"name": "Extra One", "maker": "", "image": "Extra  One .png", "tech": [], "uses": []}
    fx = read(repo / "config" / "categories" / "fx.yaml")
    assert fx["name"] == "FX" and fx["blurb"] == "" and fx["plugins"][0]["image"] == "Echo Boy.png"
    assert load(config)[1].errors == []


def test_scaffold_is_idempotent(repo: Path, config: Path) -> None:
    (repo / "raw" / "FX").mkdir()
    Image.new("RGB", (4, 4)).save(repo / "raw" / "FX" / "Echo Boy.png")
    scaffold(load_site(config))
    snapshot = {p.name: p.read_text(encoding="utf-8") for p in (repo / "config" / "categories").iterdir()}
    second = scaffold(load_site(config))
    assert second.added == []
    assert {p.name: p.read_text(encoding="utf-8") for p in (repo / "config" / "categories").iterdir()} == snapshot


def test_scaffold_dry_run_writes_nothing(repo: Path, config: Path) -> None:
    (repo / "raw" / "FX").mkdir()
    Image.new("RGB", (4, 4)).save(repo / "raw" / "FX" / "Echo Boy.png")
    result = scaffold(load_site(config), dry_run=True)
    assert result.added and not (repo / "config" / "categories" / "fx.yaml").exists()
