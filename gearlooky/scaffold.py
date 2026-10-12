"""Create category YAML for new folders and append stub entries for new images. Never edits entries."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

from gearlooky.config import Report, Site, category_files, category_folders, folder_images, stub_name
from gearlooky.slug import slugify


@dataclass
class ScaffoldResult:
    added: list[str] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)


def stub_entry(image: Path) -> dict:
    return {"name": stub_name(image), "maker": "", "image": image.name, "tech": [], "uses": []}


def dump(data: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=100)
    path.write_text(text, encoding="utf-8", newline="\n")


def _scaffold_folder(folder: Path, existing: tuple[Path, dict] | None, categories_dir: Path,
                     result: ScaffoldResult, dry_run: bool) -> None:
    if existing:
        path, data = existing
    else:
        path = categories_dir / f"{slugify(folder.name)}.yaml"
        if path.exists():
            result.problems.append(f'{path} exists but its `name:` is not "{folder.name}"; fix it by hand')
            return
        data = {"name": folder.name, "blurb": "", "plugins": []}
        result.added.append(f"created {path}")
    if data.get("plugins") is None:
        data["plugins"] = []
    if not isinstance(data["plugins"], list):
        result.problems.append(f"{path}: `plugins:` is not a list; skipped")
        return
    known = {str(e.get("image")) for e in data["plugins"] if isinstance(e, dict)}
    stubs = [stub_entry(img) for img in folder_images(folder) if img.name not in known]
    data["plugins"].extend(stubs)
    result.added.extend(f'{path.name}: stub "{s["name"]}" ({s["image"]})' for s in stubs)
    if (stubs or not existing) and not dry_run:
        dump(data, path)


def scaffold(site: Site, dry_run: bool = False) -> ScaffoldResult:
    report = Report()
    files = category_files(site.categories_dir, report)
    result = ScaffoldResult(problems=list(report.errors))
    for folder in category_folders(site.source_dir):
        _scaffold_folder(folder, files.get(folder.name), site.categories_dir, result, dry_run)
    return result
