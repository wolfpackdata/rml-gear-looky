"""Command line: python -m gearlooky build|check|scaffold."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from gearlooky.build import build
from gearlooky.config import ConfigError, Report, Site, find_config, load, load_site
from gearlooky.scaffold import scaffold


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--config", type=Path, help="path to site.yaml (default: find config/site.yaml upward)")
    parser = argparse.ArgumentParser(prog="gearlooky", description="Build the RML Gear Looky site.")
    sub = parser.add_subparsers(dest="command", required=True)
    b = sub.add_parser("build", parents=[common], help="validate, then build the site")
    b.add_argument("--out", help="output directory (default: GEARLOOKY_OUT or site.yaml output_dir)")
    b.add_argument("--clean", action="store_true", help="delete the output directory first")
    sub.add_parser("check", parents=[common], help="validate config against the image folders")
    s = sub.add_parser("scaffold", parents=[common], help="add YAML/stub entries for new folders/images")
    s.add_argument("--dry-run", action="store_true", help="report what would be added, write nothing")
    return parser.parse_args(argv)


def print_report(report: Report) -> None:
    for msg in report.warnings:
        print(f"warning: {msg}", file=sys.stderr)
    for msg in report.errors:
        print(f"error: {msg}", file=sys.stderr)


def run_check(config: Path) -> tuple[Site, Report]:
    site, report = load(config)
    print_report(report)
    plugins = sum(len(c.plugins) for c in site.categories)
    print(f"check: {len(site.categories)} categories, {plugins} plugins, "
          f"{len(report.errors)} errors, {len(report.warnings)} warnings")
    return site, report


def run_build(config: Path, out: str | None, clean: bool) -> int:
    site, report = run_check(config)
    if report.errors:
        print("build stopped: fix the errors above", file=sys.stderr)
        return 1
    result = build(site, out, clean)
    for msg in result.warnings:
        print(f"warning: {msg}", file=sys.stderr)
    plugins = sum(len(c.plugins) for c in site.categories)
    print(f"built {result.out_dir}: {len(site.categories)} categories, {plugins} plugins, "
          f"{result.pages} pages, images {result.converted} converted / {result.skipped} skipped, "
          f"{len(report.warnings) + len(result.warnings)} warnings")
    return 0


def run_scaffold(config: Path, dry_run: bool) -> int:
    result = scaffold(load_site(config), dry_run)
    prefix = "would add" if dry_run else "added"
    for line in result.added:
        print(f"{prefix}: {line}")
    for msg in result.problems:
        print(f"error: {msg}", file=sys.stderr)
    print(f"scaffold: {len(result.added)} additions{' (dry run)' if dry_run else ''}, "
          f"{len(result.problems)} problems")
    return 1 if result.problems else 0


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        config = args.config or find_config(Path.cwd())
        if args.command == "check":
            return 1 if run_check(config)[1].errors else 0
        if args.command == "build":
            return run_build(config, args.out, args.clean)
        return run_scaffold(config, args.dry_run)
    except (ConfigError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
