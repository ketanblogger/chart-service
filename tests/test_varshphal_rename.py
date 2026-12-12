"""The product is called Varshphal 2027, and no customer ever sees the old name.

DECISIONS (55)(56)(57)(58). The product shipped internally as "Varsh Darpan 2027"; Keyword Planner says
"varshphal" is searched 5,000 times a month in India and "Varsh Darpan" is searched by nobody, so the
name a buyer and Google see is now "Varshphal 2027 - Detailed Yearly Report". (57) draws the line: the
PUBLIC PAGES and the BUYER PATH change, and the book does not - its cover, headers, chapter text, prompts
and judges keep the name they have, so no book has to be regenerated and no prompt is touched.

That line is the whole reason this file tests what it tests. A grep for the old name across the repo
would fail on app/ai and app/pdf, where it is still correct; a grep that excluded those directories would
pass while a template printed it. So this asks the only question that matters: does the old name reach a
reader, on a page a reader can open?
"""
import re

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.web import i18n

client = TestClient(app, follow_redirects=False)

OLD_NAME = "Varsh Darpan"
OLD_DEVANAGARI = "वर्ष दर्पण"

#: What (55) named, and the two Devanagari spellings (53) was explicit about: Hindi ends in LA, Marathi
#: in LLA. Checked letter by letter with unicodedata before they were written here, because a single
#: wrong consonant makes a non-word that still looks right to someone who does not read the script.
NEW_NAME = "Varshphal 2027"
NEW_HI = "वर्षफल 2027"
NEW_MR = "वर्षफळ 2027"


def public_paths() -> list[str]:
    """Every page in the URL registry, in every tree - the pages Google and a reader can reach."""
    out = []
    for key in i18n.PAGES:
        for lang in i18n.LANGS:
            try:
                out.append(i18n.url_for(key, lang))
            except Exception:
                continue
    return sorted(set(out))


@pytest.mark.parametrize("lang", ["en", "hi", "mr"])
def test_the_sales_page_is_at_the_new_url_and_carries_the_new_name(lang):
    path = i18n.url_for("varsh-darpan", lang)
    assert path.rstrip("/").endswith("/varshphal/2027"), path
    answer = client.get(path)
    assert answer.status_code == 200, path
    body = answer.text
    assert {"en": NEW_NAME, "hi": NEW_HI, "mr": NEW_MR}[lang] in body
    assert OLD_NAME not in body and OLD_DEVANAGARI not in body


def test_the_hub_redirects_to_the_year_page_and_is_temporary():
    """(58): /varshphal becomes a real hub page later, so this is a 302 and not a 301 - a 301 would be
    cached by every browser that saw it and would outlive the redirect itself."""
    answer = client.get("/varshphal")
    assert answer.status_code == 302, answer.status_code
    assert answer.headers["location"] == i18n.url_for("varsh-darpan", "en")


def test_every_old_url_still_works_and_lands_in_one_hop():
    """THE URLS THAT WERE LIVE, not only the one (56) remembered. The English page was
    /2027-horoscope-report and the other two were /hi/varshphal-2027 and /mr/varshphal-2027; the
    bio-link URL /varsh-darpan-2027 is a fourth. All four have to keep working, and none of them may
    arrive at another redirect, which is how a rename quietly costs a ranking."""
    for old in ("/varsh-darpan-2027", "/2027-horoscope-report",
                "/hi/varshphal-2027", "/mr/varshphal-2027"):
        answer = client.get(old)
        assert answer.status_code == 301, (old, answer.status_code)
        target = answer.headers["location"]
        assert target != old, (old, "a redirect to itself")
        onward = client.get(target)
        assert onward.status_code == 200, (old, target, onward.status_code, "not a single hop")


def test_no_public_page_shows_the_old_name_to_anybody():
    """The population is every registered page in all three trees, not a hand-written list of the ones
    that were remembered - which is how four language bugs passed every per-page test once before."""
    guilty = []
    for path in public_paths():
        answer = client.get(path)
        if answer.status_code != 200 or "html" not in answer.headers.get("content-type", ""):
            continue
        text = re.sub(r"<!--.*?-->", " ", answer.text, flags=re.S)
        if OLD_NAME in text or OLD_DEVANAGARI in text:
            guilty.append(path)
    assert not guilty, f"the old product name still reaches a reader on: {guilty}"


def test_the_catalogue_and_the_order_page_agree_with_the_pages():
    """THE BUYER PATH, which (57) names separately from the public pages: somebody who clicked
    "Varshphal 2027" must not find "Varsh Darpan 2027" on the order page or the invoice line."""
    from app.payments import catalogue, order_page
    from app.ai.products import PRODUCTS

    slug = "varsh-darpan-2027"
    names = order_page.PRODUCT_NAMES[slug]
    assert names["en"] == NEW_NAME and names["hi"] == NEW_HI and names["mr"] == NEW_MR
    assert catalogue.product_name(slug) == NEW_NAME
    assert catalogue.product_name(slug, "hi") == NEW_HI
    assert catalogue.product_name(slug, "mr") == NEW_MR
    # AND THE ENGINE'S NAME IS DELIBERATELY STILL THE OLD ONE. It is interpolated into the writing brief
    # by app/ai/prompts.py, and (57) says not to change prompts or judges at all - so the rename had to
    # go through catalogue.SHOP_NAMES, which exists to override exactly this. Asserting it the other way
    # round, as this test first did, would have quietly pulled the rename into the prompt.
    assert PRODUCTS[slug].name == "Varsh Darpan 2027"


def test_the_book_itself_was_deliberately_left_alone():
    """(57) WITHDREW the book rename and the Rs 62 it would have cost to prove it. This asserts the
    thing that was decided, so a later tidy-up cannot quietly extend the rename into the PDF and the
    prompts - which would make every book already generated inconsistent with the pipeline."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    kept = [p for p in (root / "app" / "ai").rglob("*.py") if OLD_NAME in p.read_text(encoding="utf-8")]
    assert kept, ("the book pipeline no longer mentions the old name anywhere, so either the rename "
                  "reached the PDF - which (57) forbade - or this test is now measuring nothing")
