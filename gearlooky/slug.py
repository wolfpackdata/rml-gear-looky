"""Slug helpers shared by category and plugin slugs (and the content writers' file names)."""

import re
import unicodedata


def slugify(text: str) -> str:
    """ASCII, lowercase, hyphen-separated: 'Compressors & Limiters' -> 'compressors-limiters'."""
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")


def unique_slug(text: str, taken: set[str]) -> str:
    """Slugify and de-duplicate against `taken` with -2, -3 suffixes; records the result."""
    base = slugify(text) or "item"
    slug, n = base, 2
    while slug in taken:
        slug, n = f"{base}-{n}", n + 1
    taken.add(slug)
    return slug
