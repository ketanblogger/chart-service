"""/order/{token} is rendered in the ORDER's language (words: app/payments/order_page.py, platform) inside the matching
language tree's layout. The payment flow itself is tested in tests/test_payments.py; here the route + template."""

import re

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.payments import order_page as order_text
from app.payments import service, store
from app.web import i18n
from tests.test_web import _Page

client = TestClient(app)
TOKEN = "T" * 32


def _serve(monkeypatch, lang: str, kind: str, fulfilment: str):
    order = {"status": "paid", "language": lang, "paid_at": 1790000000, "product": "consultation-pack" if kind == "pack" else "kundali-report",
             "kind": kind, "report_id": "r1", "token": TOKEN}
    view = {"kind": kind, "fulfilment": fulfilment, "retrying": False, "messages": 10 if kind == "pack" else 0,
            "includes_report": True, "order_id": "order_Web0000001", "amount_inr": 99.0 if kind == "pack" else 49.0,
            "product_name": "fallback name", "pdf_url": "/api/report/r1/pdf?token=x" if fulfilment == "ready" else None}
    monkeypatch.setattr(store, "by_token", lambda token: order if token == TOKEN else None)
    monkeypatch.setattr(service, "status", lambda found, reveal_token=False: view)
    response = client.get(f"/order/{TOKEN}")
    assert response.status_code == 200
    return response, order_text.context(order, view)


@pytest.mark.parametrize("lang", i18n.LANGS)
@pytest.mark.parametrize("kind, fulfilment", [("report", "ready"), ("report", "generating"), ("pack", "ready"), ("pack", "failed")])
def test_order_page_speaks_the_orders_language(monkeypatch, lang, kind, fulfilment):
    response, expected = _serve(monkeypatch, lang, kind, fulfilment)
    html, page = response.text, _Page(response.text)
    labels = expected["labels"]

    assert f'<html lang="{lang}">' in html and response.headers["content-language"] == lang
    assert page.title.startswith(labels["title"]) and page.h1 == [labels["heading"]]
    assert page.meta["description"] == labels["description"]
    for text in (labels["purchase"], labels["amount"], labels["paid_on"], labels["reference"].strip(), labels["keep"],
                 expected["product_name"], expected["paid_on"], expected["info"]["title"], expected["info"]["text"]):
        assert text in html or text.replace("'", "&#39;") in html, text
    assert "fallback name" not in html and ("₹99" if kind == "pack" else "₹49") in html
    if lang != "en":
        body = re.sub(r"<[^>]+>", " ", html.split("<main", 1)[1].split("</main>", 1)[0])
        for english in ("Your order", "Purchase", "Paid on", "Order reference", "Download your PDF", "Bookmark"):
            assert english not in body, english

    # never indexable, never cached, no referrer - and outside the registry: no hreflang
    assert "noindex" in page.meta["robots"] and response.headers["x-robots-tag"] == "noindex, nofollow"
    assert response.headers["cache-control"] == "private, no-store" and response.headers["referrer-policy"] == "no-referrer"
    assert 'rel="alternate"' not in html

    # hooks of pay.js / scripts/browser_check_payments.py
    status = page.ids["order-status"]
    assert status["data-order-id"] == "order_Web0000001" and status["data-order-token"] == TOKEN
    assert status["data-state"] == expected["info"]["state"] and status["data-poll"] == ("0" if expected["info"]["done"] else "1")
    assert f'pay-status--{expected["info"]["state"]}' in status["class"]
    assert ('class="btn btn--cta pay-status__download"' in html) == (fulfilment == "ready")
    if fulfilment == "ready":
        assert f">{labels['download']}</a>" in html
    assert any(src.startswith("/static/js/pay.js") for src in page.scripts) and "data-pay" in html

    # a consultation purchase leads back to the consultation in the order's language; header / footer follow it too
    target = f'href="{i18n.url_for("consultation", lang)}">{labels["continue"]}</a>'
    assert (target in html) == (kind == "pack")
    assert f'href="{i18n.url_for("kundali", lang)}"' in html and f'class="brand" href="{i18n.url_for("home", lang)}"' in html


def test_bundle_first_paint_mentions_the_questions_and_the_pdf(monkeypatch):
    response, expected = _serve(monkeypatch, "en", "pack", "generating")
    assert expected["info"]["state"] == "preparing" and "10 questions added" in response.text and "Kundali PDF" in response.text


def test_unknown_order_language_falls_back_to_english_and_bad_tokens_are_404(monkeypatch):
    response, _ = _serve(monkeypatch, "fr", "report", "ready")
    assert '<html lang="en">' in response.text and "Your report is ready" in response.text
    assert client.get("/order/" + "A" * 32).status_code == 404 and client.get("/order/short").status_code == 404


def test_the_customer_is_told_the_name_the_shop_sold_them():
    """The order page and every order e-mail call the product what the CATALOGUE calls it.

    THIS WAS WRONG ON 5 DECEMBER and nothing caught it. The products were renamed - Janam Kundali
    Report became Kundli Darshan, the detailed one became Jeevan Darpan - and `catalogue` was updated
    and pinned by a test. But the order page and the order e-mail read their own table, so a customer
    who had just bought "Jeevan Darpan" would have been e-mailed about a "Detailed Janam Kundali
    Report" and shown that name on the only permanent page they have. The rename was correct
    everywhere a test was looking and wrong in the two places the customer actually reads.

    The table is not redundant: the catalogue has Hindi and Marathi for exactly those two products and
    answers in English - or with the product id - for the rest, so it cannot replace a translation
    table. What it CAN do is be the authority wherever it has a real name, which is what this asserts.
    A future rename that touches only one of the two now fails here.
    """
    from app.payments import catalogue
    from app.payments.order_page import PRODUCT_NAMES

    disagreements = []
    for product, names in PRODUCT_NAMES.items():
        catalogued = catalogue.product_name(product, "en")
        if catalogued == product:
            continue        # the catalogue has no name for this one; the table is the only source
        if names.get("en") != catalogued:
            disagreements.append(f"{product}: the catalogue sells {catalogued!r}, "
                                 f"the customer is told {names.get('en')!r}")
    assert not disagreements, "the shop and the customer disagree about what was bought:\n  " + \
                              "\n  ".join(disagreements)


def test_every_product_the_catalogue_names_is_in_the_customers_language_table():
    """THE HOLE THE CHECK ABOVE LEAVES. It walks PRODUCT_NAMES, so it can only find products the
    table already has - a product the shop sells and the table omits is invisible to it, and that
    is exactly the state two products were in.

    Numerology was selling at the time: a Hindi buyer was e-mailed that their "Numerology Report"
    was being prepared, in Latin, in a Devanagari message, about a book whose own cover reads अंक
    ज्योतिष रिपोर्ट. Varsh Darpan would have launched the same way. With no name stored on the order
    the fallback is worse still - the raw product id.
    """
    from app.payments import catalogue
    from app.payments.order_page import PRODUCT_NAMES

    sold = set(catalogue.PRODUCTS) | set(catalogue.staged_products())
    missing = sorted(p for p in sold
                     if catalogue.product_name(p, "en") != p and p not in PRODUCT_NAMES)
    assert not missing, ("the shop sells these under a real name and the customer's e-mail has no "
                         f"words for them: {missing}")


@pytest.mark.parametrize("lang", ["hi", "mr"])
def test_no_customer_is_told_their_purchase_in_the_wrong_script(lang):
    """A Devanagari message naming the product in Latin is the thing SHOP_NAMES_BY_LANG exists to
    prevent, and the e-mail is where a buyer meets that name first."""
    import re

    from app.payments.order_page import PRODUCT_NAMES

    latin_only = []
    for product, names in PRODUCT_NAMES.items():
        text = names.get(lang) or ""
        # the consultation tiers legitimately keep "AI" and "PDF" as Latin acronyms
        stripped = re.sub(r"\b(AI|PDF)\b|\{n\}|[^\w\s]", " ", text)
        if re.search(r"[A-Za-z]{3,}", stripped):
            latin_only.append(f"{product}: {text!r}")
    assert not latin_only, f"{lang}: products named in Latin to a Devanagari reader:\n  " + \
                           "\n  ".join(latin_only)
