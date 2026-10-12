"""Fixtures: a throwaway repo root with config/, two tiny PNGs and a category YAML."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from PIL import Image


def write_yaml(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    write_yaml(root / "config" / "site.yaml", {
        "title": "RML Gear Looky", "subtitle": "Test", "source_dir": "raw", "output_dir": "dist",
        "image": {"max_width": 40, "format": "webp", "quality": 80}})
    folder = root / "raw" / "Compressors & Limiters"
    folder.mkdir(parents=True)
    Image.new("RGB", (80, 20), "red").save(folder / "Zeta Comp.png")
    Image.new("RGBA", (20, 10), (0, 0, 255, 128)).save(folder / "Alpha & Lim .png")
    write_yaml(root / "config" / "categories" / "compressors-limiters.yaml", {
        "name": "Compressors & Limiters", "blurb": "Dynamics & more.",
        "plugins": [
            {"name": "Zeta Comp", "maker": "Acme", "image": "Zeta Comp.png",
             "tech": ["VCA"], "uses": ["Bus glue"]},
            {"name": "Alpha & Lim", "maker": "", "image": "Alpha & Lim .png",
             "tech": ["Brickwall"], "uses": ["Mastering"]},
        ]})
    return root


@pytest.fixture
def config(repo: Path) -> Path:
    return repo / "config" / "site.yaml"
