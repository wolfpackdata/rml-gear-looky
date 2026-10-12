from pathlib import Path

import pytest
import yaml
from PIL import Image

from gearlooky.config import ConfigError, load, load_site

from conftest import write_yaml

CAT_YAML = Path("config/categories/compressors-limiters.yaml")


def edit_cat(repo: Path, **changes: object) -> None:
    path = repo / CAT_YAML
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    data.update(changes)
    write_yaml(path, data)


def test_valid_config_has_no_errors(config: Path) -> None:
    site, report = load(config)
    assert report.errors == [] and report.warnings == []
    (cat,) = site.categories
    assert cat.slug == "compressors-limiters" and cat.count_label == "2 plugins"
    assert [p.name for p in cat.plugins] == ["Alpha & Lim", "Zeta Comp"]  # alphabetical
    assert cat.plugins[0].asset == "assets/img/compressors-limiters/alpha-lim.webp"


def test_name_mismatch_and_missing_folder_config(repo: Path, config: Path) -> None:
    edit_cat(repo, name="Compressors")
    _, report = load(config)
    assert any('"Compressors & Limiters" has no config' in e for e in report.errors)
    assert any('"Compressors" does not match any folder' in e for e in report.errors)


def test_missing_image_is_error(repo: Path, config: Path) -> None:
    (repo / "raw" / "Compressors & Limiters" / "Zeta Comp.png").unlink()
    _, report = load(config)
    assert any('image "Zeta Comp.png" not found' in e for e in report.errors)


def test_duplicate_name_is_error(repo: Path, config: Path) -> None:
    plugins = [{"name": "Same", "image": "Zeta Comp.png", "tech": ["a"], "uses": ["b"]},
               {"name": "same", "image": "Alpha & Lim .png", "tech": ["a"], "uses": ["b"]}]
    edit_cat(repo, plugins=plugins)
    _, report = load(config)
    assert any("duplicate plugin name" in e for e in report.errors)


def test_unlisted_image_becomes_stub_with_warning(repo: Path, config: Path) -> None:
    folder = repo / "raw" / "Compressors & Limiters"
    Image.new("RGB", (4, 4)).save(folder / "New   Thing .jpg")
    (folder / "notes.txt").write_text("x")
    (folder / ".hidden.png").write_bytes(b"")
    site, report = load(config)
    assert report.errors == []
    stub = next(p for p in site.categories[0].plugins if p.stub)
    assert stub.name == "New Thing" and stub.tech == [] and stub.uses == []
    assert any("no plugin entry" in w for w in report.warnings)
    assert any("notes.txt: unsupported" in w for w in report.warnings)
    assert not any(".hidden" in w for w in report.warnings)


def test_empty_bullets_warn(repo: Path, config: Path) -> None:
    edit_cat(repo, plugins=[{"name": "Zeta Comp", "image": "Zeta Comp.png", "tech": [], "uses": ["x"]},
                            {"name": "Alpha", "image": "Alpha & Lim .png", "tech": ["x"], "uses": ["y"]}])
    _, report = load(config)
    assert report.errors == []
    assert any('"Zeta Comp" has empty' in w for w in report.warnings)


def test_invalid_yaml_names_the_file(repo: Path, config: Path) -> None:
    (repo / CAT_YAML).write_text("name: [unclosed", encoding="utf-8")
    _, report = load(config)
    assert any("compressors-limiters.yaml" in e and "invalid YAML" in e for e in report.errors)


def test_bad_image_format_raises(repo: Path, config: Path) -> None:
    write_yaml(config, {"image": {"format": "gif"}})
    with pytest.raises(ConfigError, match="site.yaml"):
        load_site(config)
