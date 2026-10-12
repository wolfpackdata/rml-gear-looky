"""Screenshot pipeline: downscale to max_width and encode as WebP / PNG / original format."""

from __future__ import annotations

import shutil
from pathlib import Path

from PIL import Image

from gearlooky.config import ImageSettings


def is_fresh(src: Path, dest: Path) -> bool:
    """True when `dest` exists and is at least as new as `src` (incremental skip)."""
    return dest.exists() and dest.stat().st_mtime >= src.stat().st_mtime


def _normalize_mode(img: Image.Image) -> Image.Image:
    """RGB or RGBA only, so WebP/PNG encoders never choke on P, LA, CMYK, I;16 ..."""
    has_alpha = img.mode in ("RGBA", "LA", "PA") or "transparency" in img.info
    target = "RGBA" if has_alpha else "RGB"
    return img if img.mode == target else img.convert(target)


def _resized(img: Image.Image, max_width: int) -> Image.Image:
    if img.width <= max_width:
        return img
    height = max(1, round(img.height * max_width / img.width))
    return img.resize((max_width, height), Image.Resampling.LANCZOS)


def image_size(path: Path) -> tuple[int, int]:
    """Pixel size of a written image (header read only)."""
    with Image.open(path) as img:
        return img.width, img.height


def convert(src: Path, dest: Path, settings: ImageSettings) -> bool:
    """Write `dest` from `src`. Returns False if skipped because the output is up to date."""
    if is_fresh(src, dest):
        return False
    dest.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(src) as img:
        if settings.format == "original" and img.width <= settings.max_width:
            shutil.copyfile(src, dest)
            return True
        out = _resized(_normalize_mode(img), settings.max_width)
        if settings.format == "webp":
            out.save(dest, "WEBP", quality=settings.quality, method=6)
        elif settings.format == "png":
            out.save(dest, "PNG", optimize=True)
        else:
            fmt = img.format or "PNG"
            if fmt == "JPEG" and out.mode == "RGBA":
                out = out.convert("RGB")
            out.save(dest, fmt, quality=settings.quality)
    return True
