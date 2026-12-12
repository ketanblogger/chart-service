"""A paid Varsh Darpan order is fulfilled: webhook -> report -> PDF -> e-mail.

WHY THIS FILE EXISTS, and it is not a new lesson. On 5 November a customer paid Rs 199 for a Marathi
numerology report and fulfilment failed five times, because every test we had stopped at Razorpay's
door: the browser check drove the buy panel, asserted an order was created, then blocked checkout.js -
so not one step after payment had ever run for that product, and the suite was green throughout.

Varsh Darpan is about to be the next product sold to its first customer, and the decision asked for
exactly this: an end-to-end test PAST payment before launch. So these tests turn the staging flag on -
which is what the proprietor will do on launch morning - and then drive the whole path.

THE FLAG BEING ON IS PART OF WHAT IS UNDER TEST. With it off the product is deliberately unbuyable,
so a test that left it off would prove only that the gate works, which is already asserted elsewhere.
"""
import datetime as dt
import hashlib
import hmac
import json

import httpx
import pytest
from fastapi.testclient import TestClient

from app.ai import report as report_module
from app.main import app
from app.payments import catalogue, razorpay, service, store

KEY_ID, KEY_SECRET, WEBHOOK_SECRET = "rzp_test_varsh", "secret", "whsecret"
PRODUCT = "varsh-darpan-2027"
PLACE = "27"
#: Invented, like every fixture here.
BIRTH = {"date": "1990-06-15", "time": "09:20", "city": "Pune"}


@pytest.fixture
def live(tmp_path, monkeypatch):
    """Payments configured, Razorpay faked, the staging flag ON, and no real mail."""
    monkeypatch.setenv("RAZORPAY_KEY_ID", KEY_ID)
    monkeypatch.setenv("RAZORPAY_KEY_SECRET", KEY_SECRET)
    monkeypatch.setenv("RAZORPAY_WEBHOOK_SECRET", WEBHOOK_SECRET)
    # LAUNCH MORNING, simulated: the one thing he will change.
    monkeypatch.setitem(catalogue._STAGED, PRODUCT, lambda: True)

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        return httpx.Response(200, json={"id": "order_Varsh001", "entity": "order",
                                         "amount": body["amount"], "amount_paid": 0,
                                         "amount_due": body["amount"], "currency": body["currency"],
                                         "receipt": body["receipt"], "status": "created",
                                         "attempts": 0, "notes": body["notes"]})

    monkeypatch.setattr(razorpay, "_transport", httpx.MockTransport(handler))

    # THE SAME SEAM THE NUMEROLOGY TEST USES - service._email_order_link - rather than a guessed
    # module path. My first attempt patched "app.mail.send", which does not exist, and the fixture
    # errored out: six tests reported as errors rather than failures, which is its own small warning
    # that the harness was wrong and not the code.
    sent: list[dict] = []
    monkeypatch.setattr(service, "_email_order_link", lambda order: sent.append(order))

    seen = {}

    def fake_generate(product, language, births, *, as_of=None, **kw):
        """The writer, faked - but the ARGUMENTS it is handed are the thing under test."""
        seen["product"] = product
        seen["as_of"] = as_of
        seen["births"] = births
        # THE ASSERTION THIS PRODUCT EXISTS FOR: a year report cast as of the purchase date would
        # cover a rolling twelve months from the day of sale, not the year on the cover.
        #
        # ASSERTED ON WHAT FULFILMENT PASSES IN, which is the layer that mattered. The normalisation
        # first lived inside the generator only, so this fake - which replaces the generator - saw the
        # raw purchase date, and that was not a flaw in the test: it was the bug. service.py stores
        # `report_id` computed from the date it passes, so the order pointed at one id while the
        # report was saved under another, and the customer's order page would have hunted for a
        # report that does not exist. Both callers now ask report.as_of_for.
        assert as_of == dt.date(2027, 1, 1), f"fulfilment asked for the year as of {as_of}"
        full, _prompt = report_module.build_data(
            catalogue.PRODUCTS[product], births, as_of, language)
        seen["year"] = full.get("year")
        rid = report_module.report_id(product, language, births, as_of, None)
        windows = (full.get("year") or {}).get("windows") or []
        built = {"id": rid, "product": product, "language": language, "as_of": as_of.isoformat(),
                 "title": "Varsh Darpan 2027", "summary": "A year read from the chart.",
                 "data": {"chart": full.get("chart")},
                 "sections": [
                     {"id": "the_year_in_one_look", "heading": "The year at a glance",
                      "paragraphs": ["One look at the year, long enough to count as prose for the "
                                     "structure check which wants at least forty words, so this "
                                     "sentence carries on a little further than it otherwise would "
                                     "in order to clear that floor honestly rather than by accident."]},
                     {"id": "through_the_year", "heading": "Through the year",
                      "subsections": [{"heading": w["labels"]["en"],
                                       "paragraphs": ["What this stretch asks for, in enough words "
                                                      "to be a real paragraph rather than a label."]}
                                      for w in windows]},
                 ],
                 "remedies": [], "disclaimer": "For guidance only.", "meta": {"model": "fake"}}
        report_module._save_report(built)
        return built

    monkeypatch.setattr(service, "generate_report", fake_generate)
    # Fulfilment runs OFF the payment path in a daemon thread, so without this the webhook returns
    # while the work is still queued and the order reads "pending" - which is what my first run saw
    # and briefly looked like a dispatch bug. `_spawn` is the seam its own docstring offers for this.
    monkeypatch.setattr(service, "_spawn", lambda fn, *args: fn(*args))
    with TestClient(app) as client:
        yield client, sent, seen


def _buy(client, language: str) -> dict:
    reply = client.post("/api/payments/order", json={
        "product": PRODUCT, "language": language, "birth": BIRTH,
        "email": "buyer@example.invalid", "place_of_supply": PLACE})
    assert reply.status_code == 200, reply.text[:400]
    return store.by_razorpay_id(reply.json()["order_id"])


def _webhook(client, order_id: str, amount: int):
    payload = {"entity": "event", "account_id": "acc_Test", "event": "payment.captured",
               "contains": ["payment"], "created_at": 1790000000,
               "payload": {"payment": {"entity": {"id": "pay_Varsh01", "entity": "payment",
                                                  "amount": amount, "currency": "INR",
                                                  "status": "captured", "order_id": order_id,
                                                  "captured": True,
                                                  "email": "buyer@example.invalid"}}}}
    body = json.dumps(payload, separators=(",", ":")).encode()
    return client.post("/api/payments/webhook", content=body, headers={
        "Content-Type": "application/json",
        "X-Razorpay-Event-Id": f"evt_{order_id}",
        "X-Razorpay-Signature": hmac.new(WEBHOOK_SECRET.encode(), body,
                                         hashlib.sha256).hexdigest()})


def test_it_cannot_be_bought_while_the_flag_is_off(tmp_path, monkeypatch):
    """The gate, asserted through the buying API rather than through the catalogue - which is where a
    customer would meet it, and the only place that matters."""
    monkeypatch.setenv("RAZORPAY_KEY_ID", KEY_ID)
    monkeypatch.setenv("RAZORPAY_KEY_SECRET", KEY_SECRET)
    monkeypatch.setitem(catalogue._STAGED, PRODUCT, lambda: False)
    with TestClient(app) as client:
        reply = client.post("/api/payments/order", json={
            "product": PRODUCT, "language": "hi", "birth": BIRTH,
            "email": "buyer@example.invalid", "place_of_supply": PLACE})
    assert reply.status_code >= 400, f"a staged product was sold: {reply.text[:200]}"


@pytest.mark.parametrize("language", ["en", "hi", "mr"])
def test_a_paid_order_is_fulfilled_end_to_end(live, language):
    """Webhook to e-mail, in every language it is sold in."""
    client, sent, _seen = live
    order = _buy(client, language)
    assert order["product"] == PRODUCT
    reply = _webhook(client, order["razorpay_order_id"], order["amount_paise"])
    assert reply.status_code == 200, reply.text[:300]

    after = store.get_order(order["id"])
    assert after["status"] == "paid"
    assert after["fulfilment"] == "ready", (after["fulfilment"], after.get("error"))
    assert not after.get("error"), after.get("error")
    assert after["report_id"], "no report was recorded against the order"
    assert [one["id"] for one in sent] == [order["id"]], "no e-mail was queued for the buyer"


def test_the_year_written_is_the_year_on_the_cover(live):
    """THE ONE THING A YEAR PRODUCT CAN GET SILENTLY WRONG. Cast as of the purchase date, the engine's
    year is a rolling twelve months - so a December buyer would be sold Dec 2026 to Dec 2027 under a
    cover that says 2027. Asserted here through real fulfilment, not through build_data alone."""
    client, _sent, seen = live
    order = _buy(client, "hi")
    _webhook(client, order["razorpay_order_id"], order["amount_paise"])
    after = store.get_order(order["id"])
    assert seen, (f"the writer was never called: fulfilment={after['fulfilment']!r} "
                  f"error={after.get('error')!r}")
    assert seen["as_of"] == dt.date(2027, 1, 1)
    year = seen["year"]
    assert year and year["start"] == "2027-01-01" and year["end"] == "2028-01-01"


def test_the_writer_was_handed_the_year_s_own_windows(live):
    """A year report written from a natal chart alone is the model inventing twelve months."""
    client, _sent, seen = live
    order = _buy(client, "en")
    _webhook(client, order["razorpay_order_id"], order["amount_paise"])
    windows = seen["year"]["windows"]
    assert windows, "fulfilment wrote the year with no windows in front of it"
    for window in windows:
        assert window["labels"]["en"] and window["mahadasha"]


def test_the_pdf_is_rendered_for_a_paid_order(live):
    """The customer's deliverable is a PDF, so "fulfilled" has to mean one exists - and this renders
    it from the saved report through the real `ensure_pdf`, the way the numerology test does, rather
    than hunting for a file in a directory and guessing at the naming."""
    from app.ai.report import load_report
    from app.pdf.service import ensure_pdf

    client, _sent, _seen = live
    order = _buy(client, "mr")
    _webhook(client, order["razorpay_order_id"], order["amount_paise"])
    after = store.get_order(order["id"])

    report = load_report(after["report_id"])
    assert report, f"the generated report was not saved under {after['report_id']}"
    pdf = ensure_pdf(report, after.get("names"))
    assert pdf.exists() and pdf.stat().st_size > 1000, pdf

    # DECISION 41 REQUIRES THE CLOSING PAGE FROM DAY ONE, even though the per-order chat link it
    # will eventually carry is later work. "A PDF exists" does not prove the page is in it, and this
    # is the book that page was ordered for. The printed URL is Latin, so it survives text
    # extraction from a Devanagari document, where the heading does not.
    #
    # pypdf, NOT pypdfium2: mixing the two in one process once aborted the interpreter mid-suite.
    import io

    import pypdf

    from app.web import i18n, site

    text = "\n".join(page.extract_text() for page in pypdf.PdfReader(io.BytesIO(pdf.read_bytes())).pages)
    expected = f"{site.base_url()}{i18n.url_for('consultation', 'mr')}"
    assert expected in text.replace(" ", ""), (
        f"the closing 'ask about your kundli' page is not in the delivered book ({expected})")


def test_the_order_points_at_the_report_that_was_actually_written(live):
    """THE SILENT ONE. app/payments/service.py computes and STORES `report_id` when the order is
    created; the generator saves the report under an id it computes itself. For a year-scoped product
    those two came from different dates - the purchase date and 1 January - so they could never match,
    and the customer's order page would have gone looking for a report that does not exist. No error
    anywhere: a paid order, a written report, and nothing joining them.

    Asserted on the ROW the order carries, because that is the id every later lookup uses.
    """
    from app.ai.report import load_report, report_id

    client, _sent, _seen = live
    order = _buy(client, "en")
    assert order["as_of"] == "2027-01-01", "the order was pinned to the day of sale"
    _webhook(client, order["razorpay_order_id"], order["amount_paise"])

    after = store.get_order(order["id"])
    assert load_report(after["report_id"]) is not None, (
        f"the order points at {after['report_id']}, which no report was saved under")
    # and the id is the one the year's own date produces, not the purchase date's
    births = [report_module.Birth(dt.date(1990, 6, 15), dt.time(9, 20, 0),
                                  after["request"]["births"][0]["lat"],
                                  after["request"]["births"][0]["lon"],
                                  after["request"]["births"][0]["timezone"],
                                  after["request"]["births"][0].get("city"))]
    assert after["report_id"] == report_id(PRODUCT, "en", births, dt.date(2027, 1, 1), None)


# ---- what the advertising tags are told about the sale -------------------------------------------

def test_the_order_page_reports_the_amount_that_was_actually_charged(live, monkeypatch):
    """THE ONLY NUMBER THE AD ACCOUNTS WILL EVER SEE. If it is wrong, every cost-per-acquisition
    figure built on it is wrong, and nothing on the page looks broken while that happens.

    It comes from the ORDER, in rupees, because that is what the card was debited - not from the
    catalogue (which can change under a running offer) and not from anything computed in the browser
    (which a reader can edit)."""
    monkeypatch.setenv("META_PIXEL_ID", "1234567890123456")
    monkeypatch.setenv("GOOGLE_ADS_CONVERSION_ID", "AW-000000000")
    monkeypatch.setenv("GOOGLE_ADS_PURCHASE_LABEL", "testLabel")

    client, _sent, _seen = live
    order = _buy(client, "hi")
    _webhook(client, order["razorpay_order_id"], order["amount_paise"])
    after = store.get_order(order["id"])

    client.cookies.set("ad_consent", "yes")
    page = client.get(f"/order/{after['token']}").text

    expected = f"{int(after['amount_paise']) / 100:.2f}"
    assert f'data-purchase-value="{expected}"' in page, "the purchase value is not on the order page"
    assert 'data-purchase-currency="INR"' in page
    assert "ad-tags.js" in page


def test_a_reader_who_refused_gets_no_tag_on_their_order_page(live, monkeypatch):
    """The order page is the one page where there is a conversion worth reporting, which makes it
    the page where a consent gate is most tempting to quietly skip."""
    monkeypatch.setenv("META_PIXEL_ID", "1234567890123456")

    client, _sent, _seen = live
    order = _buy(client, "hi")
    _webhook(client, order["razorpay_order_id"], order["amount_paise"])
    after = store.get_order(order["id"])

    client.cookies.set("ad_consent", "no")
    page = client.get(f"/order/{after['token']}").text
    assert "ad-tags.js" not in page
    assert "1234567890123456" not in page


def test_the_sales_page_never_reports_a_purchase(live, monkeypatch):
    """Purchase belongs on the paid order page and nowhere else. A sales page that fires it reports
    a conversion for every visitor who reads the FAQ."""
    monkeypatch.setenv("META_PIXEL_ID", "1234567890123456")

    from app.web import i18n

    client, _sent, _seen = live
    client.cookies.set("ad_consent", "yes")
    for path in (i18n.PAGES["varsh-darpan"]["en"], i18n.PAGES["varsh-darpan"]["hi"],
                 i18n.url_for("kundali", "en")):
        page = client.get(path).text
        assert 'data-purchase-value=""' in page or "data-purchase-value" not in page, path


@pytest.mark.parametrize("language", ["hi", "mr"])
def test_the_buyer_is_told_what_they_bought_in_their_own_script(live, language):
    """THE FIRST THING A BUYER SEES AFTER PAYING, and until today it was in the wrong alphabet.

    The fixture stubs the SEND so no mail escapes, which also means nothing was ever asserting what
    the message says. It said "Varsh Darpan 2027" in a Devanagari e-mail - or, with no name stored
    on the order, "varsh-darpan-2027". This builds the real message from the real order and reads
    it.
    """
    from app.payments import order_email

    client, _sent, _seen = live
    order = _buy(client, language)
    _webhook(client, order["razorpay_order_id"], order["amount_paise"])
    after = store.get_order(order["id"])

    to, subject, body = order_email.compose(after)
    assert to == "buyer@example.invalid"
    # THE NAME COMES FROM THE CATALOGUE, not from a spelling typed here: (55)-(57) renamed what the
    # buyer sees, and a test that types the name asserts the spelling instead of the property. The
    # property is that a Hindi or Marathi buyer is told in their own script and never shown the raw id.
    expected = catalogue.product_name("varsh-darpan-2027", language)
    assert any("ऀ" <= ch <= "ॿ" for ch in expected), (language, expected)
    assert expected in body, f"the buyer is not told what they bought:\n{body}"
    assert "varsh-darpan-2027" not in body, "the raw product id reached the customer"
    assert after["token"] in body, "the e-mail does not carry the order link"
