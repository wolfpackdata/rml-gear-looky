"""Render the site: images, HTML pages, static assets."""

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass, field
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from gearlooky.config import Site
from gearlooky.images import convert, image_size

PACKAGE_DIR = Path(__file__).parent
STATIC_DIR = PACKAGE_DIR / "static"
# static file -> destination inside dist/ (anything else in static/ goes to assets/<name>)
STATIC_TARGETS = {"site.css": "assets/css/site.css", "drawer.js": "assets/js/drawer.js",
                  "rml-mark.svg": "assets/rml-mark.svg"}


@dataclass
class BuildResult:
    out_dir: Path
    pages: int = 0
    converted: int = 0
    skipped: int = 0
    warnings: list[str] = field(default_factory=list)


def resolve_out(site: Site, out: str | None) -> Path:
    """--out, else GEARLOOKY_OUT, else site.yaml output_dir; relative paths resolve from the repo root."""
    chosen = out or os.environ.get("GEARLOOKY_OUT")
    return (site.root / chosen).resolve() if chosen else site.output_dir.resolve()


def _safe_to_clean(site: Site, out_dir: Path) -> bool:
    protected = [site.root.resolve(), site.source_dir.resolve(), site.config_dir.resolve(), PACKAGE_DIR]
    return not any(p == out_dir or p.is_relative_to(out_dir) for p in protected)


def make_env() -> Environment:
    return Environment(loader=FileSystemLoader(PACKAGE_DIR / "templates"),
                       autoescape=select_autoescape(["html", "j2"], default_for_string=True),
                       trim_blocks=True, lstrip_blocks=True, keep_trailing_newline=True)


def copy_static(out_dir: Path, result: BuildResult) -> None:
    present = {p.name: p for p in STATIC_DIR.iterdir() if p.is_file()} if STATIC_DIR.is_dir() else {}
    for name in STATIC_TARGETS:
        if name not in present:
            result.warnings.append(f"static file gearlooky/static/{name} is missing; not copied")
    for name, src in present.items():
        dest = out_dir / STATIC_TARGETS.get(name, f"assets/{name}")
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)


def render_pages(site: Site, out_dir: Path, result: BuildResult) -> None:
    env = make_env()
    common = {"site": site, "categories": site.categories}
    pages = {"index.html": env.get_template("index.html.j2").render(page="home", current=None, **common)}
    category_tpl = env.get_template("category.html.j2")
    for cat in site.categories:
        pages[f"{cat.slug}.html"] = category_tpl.render(page="category", current=cat, **common)
    for name, html in pages.items():
        (out_dir / name).write_text(html, encoding="utf-8", newline="\n")
    result.pages = len(pages)


def process_images(site: Site, out_dir: Path, result: BuildResult) -> None:
    for cat in site.categories:
        for plugin in cat.plugins:
            dest = out_dir / plugin.asset
            if convert(plugin.source, dest, site.image):
                result.converted += 1
            else:
                result.skipped += 1
            plugin.width, plugin.height = image_size(dest)


def build(site: Site, out: str | None = None, clean: bool = False) -> BuildResult:
    out_dir = resolve_out(site, out)
    if clean and out_dir.exists():
        if not _safe_to_clean(site, out_dir):
            raise ValueError(f"refusing to --clean {out_dir}: it contains the repo, config or sources")
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    result = BuildResult(out_dir)
    process_images(site, out_dir, result)
    copy_static(out_dir, result)
    render_pages(site, out_dir, result)
    return result
