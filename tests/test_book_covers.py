"""The book covers: our own text layer, and the ways it can silently go wrong.

THE FAILURE THAT PROMPTED MOST OF THESE. The first render wrote six files, reported no error, and
produced covers whose titles were rows of empty rectangles: the fonts were referenced by file:// URI
and a page with an opaque origin cannot fetch them, so every Devanagari glyph fell back to a font
this machine does not have. "Six covers written" was a green that meant nothing. The checks here are
therefore about the glyphs and the provenance of the image, not about the function returning a
string.
"""

import re
import subprocess
import sys
from pathlib import Path

import pytest

from app.web import book_cover
from app.web.i18n import LANGS

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "build_book_covers.py"


def _targets():
    return [(product, lang) for product in book_cover.COVER_PRODUCTS for lang in LANGS]


def test_every_cover_carries_the_name_in_the_readers_own_script():
    """The whole reason the title is a text layer rather than an AI image: जीवन दर्पण has to be
    spelled right, because it is the product's name on the thing that sells it."""
    assert "Jeevan Darpan" in book_cover.cover_html("kundali-report", "en")
    for lang in ("hi", "mr"):
        html = book_cover.cover_html("kundali-report", lang)
        assert "जीवन दर्पण" in html
        assert f'<html lang="{lang}"' in html


def test_the_fonts_are_embedded_not_linked():
    """A file:// reference is what produced six covers of empty boxes. Fonts are fetched under CORS
    rules and the render page has an opaque origin, so the only reliable form is a data: URI."""
    html = book_cover.cover_html("kundali-report", "hi")
    assert "data:font/ttf;base64," in html
    assert "file://" not in html, "a cover font is linked by path again"
    assert html.count("@font-face") == 4


def test_the_renderer_refuses_to_shoot_an_unshaped_title():
    """The guard that would have caught the boxes. It is asserted in the build script's source
    because running a browser here would make the suite depend on Chromium."""
    source = SCRIPT.read_text(encoding="utf-8")
    assert "document.fonts.check" in source
    assert "await document.fonts.ready" in source
    assert "would have rendered as boxes" in source


def test_the_brand_colours_match_the_stylesheet():
    """The cover hard-codes the palette so a rendered image cannot drift silently when CSS moves.
    That trade is only honest if something fails when they diverge - this is that something."""
    css = (ROOT / "app" / "static" / "css" / "site.css").read_text(encoding="utf-8")
    for token, value in (("--color-primary", book_cover.PRIMARY), ("--color-accent", book_cover.ACCENT),
                         ("--color-saffron", book_cover.SAFFRON)):
        found = re.search(rf"{token}:\s*(#[0-9A-Fa-f]{{6}})", css)
        assert found, token
        assert found.group(1).upper() == value.upper(), f"{token} moved; re-render the covers"


@pytest.mark.parametrize("product,lang", _targets())
def test_the_committed_image_exists_in_both_formats(product, lang):
    for suffix, floor in (("webp", 4_000), ("png", 40_000)):
        path = book_cover.image_path(product, lang, suffix)
        assert path.exists(), f"{path.name} was never rendered"
        assert path.stat().st_size > floor, f"{path.name} is too small to be a cover"


def test_the_committed_images_are_current():
    """A cover is generated FROM the product's shop name, so renaming a product leaves last week's
    title on the homepage with nothing to notice it. --check compares the hash of each cover's HTML
    with what was recorded when the image was written."""
    done = subprocess.run([sys.executable, str(SCRIPT), "--check"], capture_output=True, text=True, cwd=ROOT)
    assert done.returncode == 0, done.stdout + done.stderr


def test_renaming_a_product_makes_the_check_fail(monkeypatch):
    """The guard above is worth having only if it actually notices. This renames Jeevan Darpan and
    asserts the check goes red."""
    import importlib

    script = importlib.import_module("scripts.build_book_covers") if "scripts" in sys.modules else None
    if script is None:
        sys.path.insert(0, str(ROOT))
        script = importlib.import_module("scripts.build_book_covers")
    monkeypatch.setitem(book_cover.SUBTITLES["kundali-report"], "en", "Something else entirely")
    assert script.check() == 1


def test_the_image_is_rendered_at_twice_the_css_size():
    """A cover shown 210px wide on a phone card has to stay sharp."""
    from PIL import Image

    with Image.open(book_cover.image_path("kundali-report", "en", "png")) as image:
        assert image.size == (book_cover.WIDTH * 2, book_cover.HEIGHT * 2)
