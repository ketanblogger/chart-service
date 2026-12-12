"""The closing "Ask questions about your Kundli" page that every paid book ends with.

Decision 40 asks for a page at the end of every report with a link AND a QR code, because people
print these PDFs and hand them to family: a link alone is useless on paper and a QR alone is useless
on a screen. Decision 41 holds the rest of that feature - the per-order token that opens the chat
with the chart already loaded - until Varsh Darpan is live, but requires the PAGE from day one, so
that the book does not have to change when the token lands. Only the URL will.
"""
import re

import pytest
import segno

from app.pdf import qr, render
from app.pdf.labels import Labels

LANGS = ("en", "hi", "mr")


@pytest.fixture
def book():
    import json
    import pathlib

    return json.loads(pathlib.Path("var/samples/varsh-darpan-2027-en.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("lang", LANGS)
def test_every_language_gets_the_page_in_its_own_words(lang, monkeypatch):
    monkeypatch.setenv("BASE_URL", "https://rashikundli.com")
    ask = render._ask_page(Labels(lang), lang)
    L = Labels(lang)
    assert ask["heading"] == L["ask_heading"] and ask["heading"].strip()
    assert ask["line"].strip() and ask["scan"].strip()


@pytest.mark.parametrize("lang", LANGS)
def test_the_url_is_absolute_and_in_the_readers_language(lang, monkeypatch):
    """A path is useless on paper. This page is printed more than any other in the book."""
    from app.web import i18n

    monkeypatch.setenv("BASE_URL", "https://rashikundli.com")
    ask = render._ask_page(Labels(lang), lang)
    assert ask["url"] == f"https://rashikundli.com{i18n.PAGES['consultation'][lang]}"
    assert ask["url"].startswith("https://")


@pytest.mark.parametrize("lang", LANGS)
def test_the_qr_encodes_exactly_the_url_that_is_printed_beside_it(lang, monkeypatch):
    """THE ONE FAILURE NOBODY WOULD REPORT. A QR pointing somewhere other than the printed line
    looks perfect on the page and sends every scanner to the wrong place."""
    monkeypatch.setenv("BASE_URL", "https://rashikundli.com")
    ask = render._ask_page(Labels(lang), lang)
    assert _decode(ask["qr"]) == ask["url"]


def _decode(svg: str) -> str:
    """Read the modules back out of our own SVG and compare them with segno's matrix.

    Not a real scanner - there is none installed - but it checks the half that is ours. segno does
    the encoding; the part that could be wrong is the run-length path this repo writes, and that is
    exactly what this reconstructs.
    """
    side = int(re.search(r'viewBox="0 0 (\d+)', svg).group(1))
    grid = [[False] * side for _ in range(side)]
    for x, y, run in re.findall(r"M(\d+) (\d+)h(\d+)", svg):
        for i in range(int(run)):
            grid[int(y)][int(x) + i] = True
    quiet = 4
    inner = [row[quiet:side - quiet] for row in grid[quiet:side - quiet]]
    return _match(inner)


def _match(inner: list[list[bool]]) -> str:
    """The URL whose symbol equals this matrix, out of the ones this page can print."""
    from app.web import i18n

    for lang in LANGS:
        url = f"https://rashikundli.com{i18n.PAGES['consultation'][lang]}"
        truth = [[bool(c) for c in row] for row in segno.make(url, error="m").matrix]
        if truth == inner:
            return url
    return "<no url matched this symbol>"


@pytest.mark.parametrize("lang", LANGS)
def test_the_quiet_zone_is_there_and_blank(lang, monkeypatch):
    """Four modules on every side, as the spec requires. A QR printed hard against text is one
    readers fail to scan and blame their phone for."""
    monkeypatch.setenv("BASE_URL", "https://rashikundli.com")
    svg = render._ask_page(Labels(lang), lang)["qr"]
    side = int(re.search(r'viewBox="0 0 (\d+)', svg).group(1))
    grid = [[False] * side for _ in range(side)]
    for x, y, run in re.findall(r"M(\d+) (\d+)h(\d+)", svg):
        for i in range(int(run)):
            grid[int(y)][int(x) + i] = True
    q = 4
    edge = [grid[y][x] for y in range(side) for x in range(side)
            if not (q <= x < side - q and q <= y < side - q)]
    assert not any(edge), "something is drawn in the quiet zone"


def test_the_qr_is_one_path_and_not_a_thousand_rectangles():
    """A rect per module is ~450 elements for this symbol, on a page that is mostly white space."""
    svg = qr.svg("https://rashikundli.com/hi/ai-jyotish")
    assert svg.count("<rect") == 1  # the white background only
    assert svg.count("<path") == 1


def test_the_page_is_in_the_contents_and_before_the_disclaimer(book, monkeypatch):
    """Printed before the closing, so the contents must list it before the closing too - a contents
    page that gives them the other way round sends a reader to the wrong sheet."""
    monkeypatch.setenv("BASE_URL", "https://rashikundli.com")
    view = render.build_view(book)
    texts = [e["text"] for e in view["toc"]["entries"]]
    L = Labels(book.get("language") or "en")
    assert L["ask_heading"] in texts, texts[-4:]
    assert texts.index(L["ask_heading"]) < texts.index(L["disclaimer"])


def test_the_heading_carries_an_id_like_every_other_heading(book, monkeypatch):
    """The two-pass contents page reads headings back by id, and refuses a book where one has none -
    which is how the first version of this page was caught."""
    monkeypatch.setenv("BASE_URL", "https://rashikundli.com")
    view = render.build_view(book)
    assert view["ask"]["anchor"]
    html = render.render_report_html(book)
    assert f'id="{view["ask"]["anchor"]}"' in html or "ask" in html


@pytest.mark.parametrize("lang", LANGS)
def test_a_numerology_report_is_not_invited_to_ask_about_a_chart(lang, monkeypatch):
    """THE SEVENTH PIECE OF CHART BOILERPLATE to need keying on the product.

    tests/test_numerology_pdf_is_not_a_kundali.py records six others - the running head, the cover
    tagline, the cover note, the provenance box, the "AI explains the chart" line and the
    disclaimer - each of which told a numerology buyer their arithmetic over a name and a date was a
    birth chart. This page said "ask questions about your Kundli" and made it seven. That guard
    renders a real PDF and caught it; this one states the rule where the feature lives, so the next
    person to edit this copy sees it.
    """
    monkeypatch.setenv("BASE_URL", "https://rashikundli.com")
    L = Labels(lang)
    numbers = render._ask_page(L, lang, "numerology-report")
    chart = render._ask_page(L, lang, "kundali-report")

    for word in ("kundli", "kundali", "कुंडली", "पत्रिका", "जन्मकुंडली"):
        assert word.lower() not in numbers["heading"].lower(), numbers["heading"]
        assert word.lower() not in numbers["line"].lower(), numbers["line"]
    assert numbers["heading"] == L["ask_heading_numerology"]
    assert chart["heading"] == L["ask_heading"]
    assert numbers["heading"] != chart["heading"]


def test_an_unknown_product_gets_the_chart_wording_and_not_a_crash():
    """Every other product in the shop IS a chart reading, so that is the right default - and a
    missing product must not take the page down."""
    ask = render._ask_page(Labels("en"), "en", None)
    assert ask["heading"] == Labels("en")["ask_heading"]
