"""Load site.yaml and the category YAML files, discover image folders, validate (plan section 6)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from gearlooky.slug import slugify, unique_slug

SUPPORTED_EXTS = {".png", ".jpg", ".jpeg", ".webp"}
IMAGE_FORMATS = {"webp", "png", "original"}


class ConfigError(Exception):
    """A fatal problem reading configuration (missing or unparseable file)."""


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def error(self, msg: str) -> None:
        self.errors.append(msg)

    def warn(self, msg: str) -> None:
        self.warnings.append(msg)


@dataclass
class ImageSettings:
    max_width: int = 1600
    format: str = "webp"
    quality: int = 85

    def output_ext(self, source: Path) -> str:
        return source.suffix.lower() if self.format == "original" else f".{self.format}"


@dataclass
class Plugin:
    name: str
    slug: str
    maker: str
    source: Path
    asset: str  # path relative to the output dir, e.g. assets/img/fx/foo.webp
    tech: list[str]
    uses: list[str]
    stub: bool = False
    width: int = 0   # output image size, filled by the build after the image pipeline runs
    height: int = 0


@dataclass
class Category:
    name: str
    slug: str
    blurb: str
    folder: Path
    plugins: list[Plugin] = field(default_factory=list)

    @property
    def count_label(self) -> str:
        n = len(self.plugins)
        return f"{n} plugin" if n == 1 else f"{n} plugins"


@dataclass
class Site:
    title: str
    subtitle: str
    root: Path
    config_dir: Path
    source_dir: Path
    output_dir: Path
    image: ImageSettings
    categories: list[Category] = field(default_factory=list)

    @property
    def categories_dir(self) -> Path:
        return self.config_dir / "categories"


def find_config(start: Path) -> Path:
    """Walk up from `start` to the first directory holding config/site.yaml."""
    for d in [start, *start.parents]:
        if (d / "config" / "site.yaml").is_file():
            return d / "config" / "site.yaml"
    raise ConfigError(f"config/site.yaml not found in {start} or any parent directory")


def load_yaml(path: Path) -> Any:
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ConfigError(f"{path}: cannot read ({exc})") from exc
    except yaml.YAMLError as exc:
        raise ConfigError(f"{path}: invalid YAML ({exc})") from exc


def load_site(config_path: Path) -> Site:
    """Read site.yaml; paths resolve relative to the repo root (the directory containing config/)."""
    config_path = config_path.resolve()
    data = load_yaml(config_path)
    if not isinstance(data, dict):
        raise ConfigError(f"{config_path}: expected a mapping at the top level")
    root = config_path.parent.parent
    img = data.get("image") or {}
    try:
        image = ImageSettings(int(img.get("max_width", 1600)), str(img.get("format", "webp")).lower(),
                              int(img.get("quality", 85)))
    except (TypeError, ValueError, AttributeError) as exc:
        raise ConfigError(f"{config_path}: bad `image:` settings ({exc})") from exc
    if image.format not in IMAGE_FORMATS:
        raise ConfigError(f"{config_path}: image.format must be one of {sorted(IMAGE_FORMATS)}")
    return Site(title=str(data.get("title", "RML Gear Looky")), subtitle=str(data.get("subtitle") or ""),
                root=root, config_dir=config_path.parent,
                source_dir=root / str(data.get("source_dir", "plugin_screenshot_raw")),
                output_dir=root / str(data.get("output_dir", "dist")), image=image)


def _visible(path: Path) -> bool:
    return not path.name.startswith(".")


def category_folders(source_dir: Path) -> list[Path]:
    if not source_dir.is_dir():
        raise ConfigError(f"source_dir {source_dir} does not exist")
    folders = [p for p in source_dir.iterdir() if p.is_dir() and _visible(p)]
    return sorted(folders, key=lambda p: p.name.casefold())


def folder_images(folder: Path, report: Report | None = None) -> list[Path]:
    """Supported image files in a category folder; unsupported files warn and are ignored."""
    images = []
    for p in sorted(folder.iterdir(), key=lambda p: p.name.casefold()):
        if not p.is_file() or not _visible(p):
            continue
        if p.suffix.lower() in SUPPORTED_EXTS:
            images.append(p)
        elif report is not None:
            report.warn(f"{folder.name}/{p.name}: unsupported image extension, file ignored")
    return images


def category_files(categories_dir: Path, report: Report) -> dict[str, tuple[Path, dict]]:
    """Map each category YAML's `name:` to (file, data). Matched by name, not by file name."""
    found: dict[str, tuple[Path, dict]] = {}
    if not categories_dir.is_dir():
        return found
    for path in sorted(categories_dir.glob("*.y*ml")):
        try:
            data = load_yaml(path)
        except ConfigError as exc:
            report.error(str(exc))
            continue
        if not isinstance(data, dict) or not isinstance(data.get("name"), str):
            report.error(f"{path}: expected a mapping with a `name:` string")
            continue
        name = data["name"]
        if name in found:
            report.error(f'{path}: duplicate category name "{name}" (also in {found[name][0]})')
            continue
        found[name] = (path, data)
    return found


def _str_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(v) for v in value if v is not None and str(v).strip()]


def stub_name(image: Path) -> str:
    """Display name for an image with no entry: file stem, whitespace runs collapsed and trimmed."""
    return re.sub(r"\s+", " ", image.stem).strip()


def _plugin(site: Site, cat: Category, name: str, maker: str, src: Path, tech: list[str],
            uses: list[str], taken: set[str], report: Report, path: Path, stub: bool = False) -> Plugin:
    slug = unique_slug(name, taken)
    if slug != slugify(name):
        report.warn(f'{path}: slug for "{name}" collides with another plugin; using "{slug}"')
    asset = f"assets/img/{cat.slug}/{slug}{site.image.output_ext(src)}"
    return Plugin(name, slug, maker, src, asset, tech, uses, stub)


def _build_category(site: Site, folder: Path, path: Path, data: dict, report: Report) -> Category:
    cat = Category(name=folder.name, slug=slugify(folder.name), blurb=str(data.get("blurb") or ""),
                   folder=folder)
    on_disk = {p.name: p for p in folder_images(folder, report)}
    used: set[str] = set()
    names: set[str] = set()
    taken: set[str] = set()
    entries = data.get("plugins") or []
    if not isinstance(entries, list):
        report.error(f"{path}: `plugins:` must be a list")
        entries = []
    for i, entry in enumerate(entries, 1):
        if not isinstance(entry, dict) or not str(entry.get("name") or "").strip():
            report.error(f"{path}: plugin #{i} needs a `name:`")
            continue
        name, image = str(entry["name"]).strip(), str(entry.get("image") or "")
        if name.casefold() in names:
            report.error(f'{path}: duplicate plugin name "{name}"')
            continue
        names.add(name.casefold())
        if image not in on_disk:
            report.error(f'{path}: image "{image}" not found for plugin "{name}" in {folder}')
            continue
        used.add(image)
        tech, uses = _str_list(entry.get("tech")), _str_list(entry.get("uses"))
        if not tech or not uses:
            report.warn(f'{path}: plugin "{name}" has empty `tech` or `uses`')
        cat.plugins.append(_plugin(site, cat, name, str(entry.get("maker") or ""), on_disk[image],
                                   tech, uses, taken, report, path))
    for fname, src in on_disk.items():
        if fname not in used:
            report.warn(f'{folder.name}/{fname}: image has no plugin entry in {path.name}; rendered as a stub')
            cat.plugins.append(_plugin(site, cat, stub_name(src), "", src, [], [], taken, report, path, True))
    cat.plugins.sort(key=lambda p: p.name.casefold())
    return cat


def load(config_path: Path) -> tuple[Site, Report]:
    """Load and validate. Unreadable site config raises ConfigError; rule violations go to the Report."""
    site = load_site(config_path)
    report = Report()
    files = category_files(site.categories_dir, report)
    folder_names: set[str] = set()
    cat_slugs: set[str] = set()
    for folder in category_folders(site.source_dir):
        folder_names.add(folder.name)
        slug = slugify(folder.name)
        if slug in cat_slugs:
            report.error(f'category folder "{folder.name}" has the same slug "{slug}" as another folder')
            continue
        cat_slugs.add(slug)
        if folder.name not in files:
            report.error(f'category folder "{folder.name}" has no config (run `python -m gearlooky scaffold`)')
            continue
        path, data = files[folder.name]
        site.categories.append(_build_category(site, folder, path, data, report))
    for name, (path, _) in files.items():
        if name not in folder_names:
            report.error(f'{path}: category name "{name}" does not match any folder in {site.source_dir}')
    return site, report
