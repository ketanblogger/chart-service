"""The twelve rashi glyphs as standalone SVG files, for renderers that cannot run our CSS.

WHY THESE FILES AND NOT THE UNICODE CHARACTER. A video render server has no DOM, no CSS and often no
font: U+2648 comes out as a blank box wherever the font does not cover it, and our inline markup
needs a stylesheet to pick up `currentColor`. So the pipeline gets files.

WHAT THESE TESTS ARE FOR. Generated assets rot: somebody redraws a glyph on the site and the exported
file keeps the old shape for months, because nothing looks at it. --check compares every file against
design_v2.SIGN_GLYPHS, and the test below runs it.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from app.web.design_v2 import SIGN_GLYPHS
from app.web.i18n import RASHI_KEYS, RASHI_SLUGS

SIGNS = Path("app/static/brand/signs")
SLUGS = list(RASHI_SLUGS["hi"])


def test_the_files_match_the_glyphs_the_site_draws():
    """THE POINT OF THE WHOLE EXERCISE. One source of truth, checked rather than hoped at - if a
    glyph is redrawn in design_v2 and this is not re-run, this fails and names the files."""
    from scripts.export_sign_glyphs import main

    assert main(["--check"]) == 0, "the exported SVGs no longer match design_v2.SIGN_GLYPHS"


@pytest.mark.parametrize("slug", SLUGS)
def test_both_versions_exist_for_every_sign(slug):
    assert (SIGNS / f"{slug}.svg").is_file(), f"no gold {slug}.svg"
    assert (SIGNS / "mono" / f"{slug}.svg").is_file(), f"no mono {slug}.svg"


def test_the_slugs_are_the_hindi_url_slugs():
    """So a pipeline holding a feed entry's url can build the asset path from it with no second
    mapping - /hi/rashifal/mesh/aaj and /static/brand/signs/mesh.svg."""
    assert SLUGS == ["mesh", "vrishabh", "mithun", "kark", "singh", "kanya",
                     "tula", "vrishchik", "dhanu", "makar", "kumbh", "meen"]
    assert len(SLUGS) == len(RASHI_KEYS) == 12


@pytest.mark.parametrize("slug", SLUGS)
def test_each_file_is_a_stroked_glyph_not_a_filled_blob(slug):
    """STROKED, NOT FILLED. These are open paths - Mesha is two arcs - so `fill` turns a sign into a
    lump. The site draws them with fill="none" and a 1.5 stroke, and so must these."""
    for path in (SIGNS / f"{slug}.svg", SIGNS / "mono" / f"{slug}.svg"):
        body = path.read_text(encoding="utf-8")
        assert 'fill="none"' in body, path
        assert 'stroke-width="1.5"' in body, path
        assert 'viewBox="0 0 24 24"' in body, f"{path} is not resolution-free"
        # One path, and it is the one the site draws.
        paths = re.findall(r'<path d="([^"]+)"', body)
        assert len(paths) == 1, path
        key = RASHI_KEYS[SLUGS.index(slug)]
        assert paths[0] == SIGN_GLYPHS[key], f"{path} has a different shape from the site"


@pytest.mark.parametrize("slug", SLUGS)
def test_the_gold_is_the_sites_accent_and_the_mono_is_inheritable(slug):
    """The gold is written as a literal because a video renderer cannot read a CSS custom property -
    so the literal has to be checked against the stylesheet, or the two drift apart silently."""
    accent = re.search(r"--color-accent:\s*(#[0-9A-Fa-f]{6})",
                       Path("app/static/css/site.css").read_text(encoding="utf-8")).group(1)
    gold = (SIGNS / f"{slug}.svg").read_text(encoding="utf-8")
    assert f'stroke="{accent}"' in gold, f"{slug}.svg is not the site's accent ({accent})"

    mono = (SIGNS / "mono" / f"{slug}.svg").read_text(encoding="utf-8")
    assert 'stroke="currentColor"' in mono, f"mono/{slug}.svg cannot be recoloured by the caller"
    assert accent not in mono, "the mono version has a colour baked into it"


@pytest.mark.parametrize("slug", SLUGS)
def test_each_file_is_served(slug):
    from fastapi.testclient import TestClient

    from app.main import app

    client = TestClient(app)
    for url in (f"/static/brand/signs/{slug}.svg", f"/static/brand/signs/mono/{slug}.svg"):
        answer = client.get(url)
        assert answer.status_code == 200, url
        assert "svg" in answer.headers.get("content-type", ""), url


def test_every_file_names_its_sign_for_a_screen_reader():
    """They are also used on the site and in e-mail, where an unlabelled icon is an unlabelled
    icon."""
    for slug in SLUGS:
        for path in (SIGNS / f"{slug}.svg", SIGNS / "mono" / f"{slug}.svg"):
            body = path.read_text(encoding="utf-8")
            assert f"<title>{slug}</title>" in body and f'aria-label="{slug}"' in body, path
