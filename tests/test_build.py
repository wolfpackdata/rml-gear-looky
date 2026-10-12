import os
import re
from pathlib import Path

import pytest
from PIL import Image

from gearlooky.cli import main


def test_end_to_end_build(repo: Path, config: Path, tmp_path: Path) -> None:
    out = tmp_path / "out"
    assert main(["build", "--config", str(config), "--out", str(out)]) == 0

    index = (out / "index.html").read_text(encoding="utf-8")
    page = (out / "compressors-limiters.html").read_text(encoding="utf-8")
    assert "<title>RML Gear Looky</title>" in index
    assert '<body class="page page--home">' in index
    assert '<a class="toc__card" href="compressors-limiters.html">' in index
    assert '<span class="toc__count">2 plugins</span>' in index
    assert "Dynamics &amp; more." in index
    assert index.count('class="toc__thumb"') == 2

    assert "<title>Compressors &amp; Limiters · RML Gear Looky</title>" in page
    assert 'data-category="compressors-limiters"' in page
    assert '<li class="drawer__category drawer__category--current">' in page
    assert 'href="compressors-limiters.html#alpha-lim"' in page
    assert '<article class="plugin" id="zeta-comp">' in page
    assert 'src="assets/img/compressors-limiters/zeta-comp.webp" alt="Zeta Comp" loading="lazy"' in page
    assert '<p class="plugin__maker">Acme</p>' in page
    assert re.search(r'plugin__list--uses"><li>Bus glue</li>', page)
    assert page.index('id="alpha-lim"') < page.index('id="zeta-comp"')
    assert '<a class="drawer__home" href="index.html">Home</a>' in index
    assert "drawer__category--current" not in index

    with Image.open(out / "assets/img/compressors-limiters/zeta-comp.webp") as img:
        assert img.format == "WEBP" and img.width == 40  # downscaled from 80
    with Image.open(out / "assets/img/compressors-limiters/alpha-lim.webp") as img:
        assert img.width == 20 and img.mode == "RGBA"  # left alone, alpha kept
    assert (out / "assets/rml-mark.svg").exists()


def test_incremental_and_clean(repo: Path, config: Path, tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    out = tmp_path / "out"
    main(["build", "--config", str(config), "--out", str(out)])
    main(["build", "--config", str(config), "--out", str(out)])
    assert "0 converted / 2 skipped" in capsys.readouterr().out
    (out / "stale.html").write_text("x")
    main(["build", "--config", str(config), "--out", str(out), "--clean"])
    assert "2 converted / 0 skipped" in capsys.readouterr().out
    assert not (out / "stale.html").exists()


def test_env_out_and_error_exit(repo: Path, config: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GEARLOOKY_OUT", str(tmp_path / "envout"))
    assert main(["build", "--config", str(config)]) == 0
    assert (tmp_path / "envout" / "index.html").exists()
    (repo / "raw" / "Compressors & Limiters" / "Zeta Comp.png").unlink()
    assert main(["check", "--config", str(config)]) == 1
    assert main(["build", "--config", str(config)]) == 1


def test_clean_refuses_repo_root(repo: Path, config: Path) -> None:
    assert main(["build", "--config", str(config), "--out", str(repo), "--clean"]) == 1
    assert (repo / "config" / "site.yaml").exists()
