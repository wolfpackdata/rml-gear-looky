from gearlooky.slug import slugify, unique_slug


def test_slugify_basic() -> None:
    assert slugify("Compressors & Limiters") == "compressors-limiters"
    assert slugify("FabFilter Pro-C 2") == "fabfilter-pro-c-2"
    assert slugify("  Dawn Alchemy Reverb ") == "dawn-alchemy-reverb"


def test_slugify_unicode_and_symbols() -> None:
    assert slugify("Soundtoys Décapitator™") == "soundtoys-decapitatortm"  # NFKD: ™ -> TM
    assert slugify("EQ & Filter") == "eq-filter"
    assert slugify("!!!") == ""


def test_unique_slug_suffixes() -> None:
    taken: set[str] = set()
    assert unique_slug("Foo+", taken) == "foo"
    assert unique_slug("Foo-", taken) == "foo-2"
    assert unique_slug("foo", taken) == "foo-3"
    assert unique_slug("???", taken) == "item"
