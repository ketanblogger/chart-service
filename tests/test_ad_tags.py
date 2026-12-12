"""Meta Pixel and Google Ads: off until configured, and not loaded until the reader says yes.

WHAT THESE ARE REALLY GUARDING. Every one of these is about something NOT happening - no tag
fetched, no identifier in the markup, no cookie set, no host allowed by the policy - and absence is
the thing a test suite is worst at noticing. A feature that is simply switched off passes every test
that asks whether it misbehaves, which is why each test here configures the thing and then checks
that it still holds.
"""
import os

import pytest
from fastapi.testclient import TestClient

from app import hardening
from app.main import app
from app.web import ad_tags, i18n

PIXEL, ADS, LABEL = "1234567890123456", "AW-000000000", "abcDEF_ghi"
PAGE = i18n.PAGES["varsh-darpan"]["hi"]   # read, not typed: (58) moved this URL once already


@pytest.fixture
def unconfigured(monkeypatch):
    for name in ("META_PIXEL_ID", "GOOGLE_ADS_CONVERSION_ID", "GOOGLE_ADS_PURCHASE_LABEL"):
        monkeypatch.delenv(name, raising=False)
    return TestClient(app)


@pytest.fixture
def configured(monkeypatch):
    monkeypatch.setenv("META_PIXEL_ID", PIXEL)
    monkeypatch.setenv("GOOGLE_ADS_CONVERSION_ID", ADS)
    monkeypatch.setenv("GOOGLE_ADS_PURCHASE_LABEL", LABEL)
    return TestClient(app)


# ---- with nothing configured, which is the live site today ---------------------------------------

def test_no_identifiers_are_written_into_this_repository():
    """THE DECISION SAYS THE IDENTIFIERS ARE HIS AND COME FROM THE ENVIRONMENT. A placeholder that
    looks like one is worse than none: it reports conversions into somebody else's account, or into
    nowhere, and nothing about the page would look wrong."""
    import pathlib
    import re

    source = pathlib.Path(ad_tags.__file__).read_text(encoding="utf-8")
    assert not re.search(r"\bAW-\d{6,}", source), "a Google Ads id is hardcoded in the module"
    assert not re.search(r"\b\d{15,16}\b", source), "something shaped like a Pixel id is hardcoded"


def test_an_unconfigured_site_renders_nothing_at_all(unconfigured):
    page = unconfigured.get(PAGE).text
    assert 'id="ad-consent"' not in page
    assert "ad-tags.js" not in page
    assert "ad-consent.js" not in page


def test_an_unconfigured_site_does_not_widen_its_content_policy(unconfigured):
    """Allowing Facebook and DoubleClick on a site that loads neither costs nothing today and
    quietly permits them the day somebody pastes in a snippet by hand."""
    assert ad_tags.csp_additions() == {}
    assert hardening._csp() == hardening._CSP


def test_an_unconfigured_site_never_asks(unconfigured):
    """A consent strip for a site that runs no ad tags asks permission for nothing, and trains the
    reader to dismiss the next one without reading it."""
    assert ad_tags.should_ask(_request_with(cookies={})) is False


# ---- configured, but the reader has not answered -------------------------------------------------

def test_the_strip_appears_and_the_identifiers_do_not(configured):
    """THE ONE THAT MATTERS MOST. Before an answer, the identifiers must not be in the HTML at all -
    not merely unused by a script that has decided to wait."""
    page = configured.get(PAGE).text
    assert 'id="ad-consent"' in page
    assert PIXEL not in page and ADS not in page
    assert "ad-tags.js" not in page, "a tag loader is on the page before consent"
    assert "connect.facebook.net" not in page


@pytest.mark.parametrize("lang,path", [(lang, i18n.PAGES["varsh-darpan"][lang])
                                       for lang in ("en", "hi", "mr")])
def test_the_strip_speaks_the_page_s_language(configured, lang, path):
    page = configured.get(path).text
    assert ad_tags.CONSENT_COPY[lang]["yes"] in page
    assert ad_tags.CONSENT_COPY[lang]["no"] in page


def test_the_strip_links_to_the_policy_that_names_the_cookies(configured):
    """The policy promised to name the partner and the cookies BEFORE advertising starts. The strip
    is useless if the reader cannot get to that from it."""
    page = configured.get(PAGE).text
    assert 'href="/privacy"' in page
    policy = configured.get("/privacy").text
    for named in ("Meta (Facebook) Pixel", "Google Ads", "_fbp", "_gcl", "ad_consent"):
        assert named in policy, f"the policy does not name {named}"


# ---- the answer ----------------------------------------------------------------------------------

def test_saying_yes_loads_the_tags_and_saying_no_does_not(configured):
    configured.cookies.set("ad_consent", "yes")
    yes = configured.get(PAGE).text
    assert "ad-tags.js" in yes and PIXEL in yes and ADS in yes
    assert 'id="ad-consent"' not in yes, "it asked again after being answered"

    configured.cookies.set("ad_consent", "no")
    no = configured.get(PAGE).text
    assert "ad-tags.js" not in no, "a reader who said no is served the tag loader"
    assert PIXEL not in no and ADS not in no
    assert 'id="ad-consent"' not in no, "it asked again after being told no"


def test_the_endpoint_records_only_yes_or_no_and_never_errors(unconfigured):
    """It answers 204 whatever it is sent: a reader clicking "no" must never see an error, and a
    malformed body is a no-op rather than a 400 somebody could make noise with."""
    for payload, expected in (({"choice": "yes"}, "yes"), ({"choice": "no"}, "no")):
        answer = unconfigured.post("/api/ad-consent", json=payload)
        assert answer.status_code == 204
        assert answer.cookies.get(ad_tags.CONSENT_COOKIE) == expected
    for junk in ({"choice": "maybe"}, {"choice": ""}, {}):
        answer = unconfigured.post("/api/ad-consent", json=junk)
        assert answer.status_code == 204
        assert answer.cookies.get(ad_tags.CONSENT_COOKIE) is None
    assert unconfigured.post("/api/ad-consent", content=b"not json at all").status_code == 204


def test_a_configured_site_widens_the_policy_for_exactly_what_it_loads(configured):
    """And in all three directives. The comment in app/hardening.py is there because a script-src
    entry on its own silently drops every hit - the pixel reports through an IMAGE and the tag talks
    back over connect-src."""
    policy = {d.split(" ", 1)[0]: d for d in hardening._csp().split("; ")}
    assert "connect.facebook.net" in policy["script-src"]
    assert "www.facebook.com" in policy["img-src"]
    assert "www.facebook.com" in policy["connect-src"]
    assert "googleadservices.com" in policy["script-src"]


def test_removing_the_identifiers_narrows_the_policy_again(configured, monkeypatch):
    """A flag whose rollback leaves the exceptions behind is not a rollback."""
    assert hardening._csp() != hardening._CSP
    for name in ("META_PIXEL_ID", "GOOGLE_ADS_CONVERSION_ID", "GOOGLE_ADS_PURCHASE_LABEL"):
        monkeypatch.delenv(name, raising=False)
    assert hardening._csp() == hardening._CSP


def test_google_needs_both_halves_to_report_anything():
    """A conversion id without the label for this particular conversion reports nothing, and says
    nothing about it."""
    assert not ad_tags.AdConfig(ads_id=ADS).can_report_purchase
    assert not ad_tags.AdConfig(purchase_label=LABEL).can_report_purchase
    assert ad_tags.AdConfig(ads_id=ADS, purchase_label=LABEL).can_report_purchase


def test_a_page_that_depends_on_the_consent_cookie_varies_on_it(configured):
    """Without this a shared cache could hand a consenting reader's page - tags and identifiers and
    all - to the next person, who may have said no."""
    answer = configured.get(PAGE)
    assert "Cookie" in (answer.headers.get("Vary") or "")


def test_an_unconfigured_page_is_as_cacheable_as_it_ever_was(unconfigured):
    answer = unconfigured.get(PAGE)
    assert "Cookie" not in (answer.headers.get("Vary") or "")


# ---- helpers ---------------------------------------------------------------------------------------

def _request_with(cookies: dict):
    class _Fake:
        def __init__(self, jar):
            self.cookies = jar
    return _Fake(cookies)


def test_the_context_itself_withholds_the_identifiers_without_consent(configured):
    """BOTH GATES, TESTED SEPARATELY, because defence in depth hides the loss of either half.

    The identifiers are withheld twice: `context` returns empty strings until the cookie says yes,
    and base.html renders the loader only when it has them. I proved the template gate by deleting
    it - two tests failed. Deleting the CONTEXT gate instead changed nothing: all sixteen passed,
    because the template was still covering for it. A guard whose removal no test notices is a guard
    that will be removed one day by somebody simplifying, and the remaining one will be removed the
    week after by somebody who finds it redundant.
    """
    asked = _request_with(cookies={})
    assert ad_tags.context(asked)["ads_pixel_id"] == ""
    assert ad_tags.context(asked)["ads_ads_id"] == ""
    assert ad_tags.context(asked)["ads_purchase_label"] == ""

    refused = _request_with(cookies={ad_tags.CONSENT_COOKIE: "no"})
    assert ad_tags.context(refused)["ads_pixel_id"] == ""

    agreed = _request_with(cookies={ad_tags.CONSENT_COOKIE: "yes"})
    assert ad_tags.context(agreed)["ads_pixel_id"] == PIXEL
    assert ad_tags.context(agreed)["ads_ads_id"] == ADS


def test_pages_that_do_not_go_through_respond_still_render(configured):
    """THIS BROKE 124 TESTS. `respond` sets the ad context, and most pages go through it - but the
    error page and a few others build their own, so base.html met an undefined `ads` and raised
    inside the template. A 500 on the 404 page, caused by advertising machinery, on a site that has
    no advertising configured.

    The template now reads `ads|default({})`, the idiom base.html already used for `json_ld` two
    blocks above - which is where I should have looked first. Checked with advertising CONFIGURED,
    because the unconfigured path was green throughout the breakage."""
    missing = configured.get("/this-page-does-not-exist-at-all")
    assert missing.status_code == 404
    assert "<html" in missing.text, "the error page did not render"


# ---- the purchase event, which is the only one that is worth money -------------------------------


def _paid_order_page(client, monkeypatch, *, status="paid", amount_paise=29900, order_id="ord_abc123"):
    """The order page as a buyer sees it, with consent already given."""
    from app.payments import service, store

    token = "P" * 32
    order = {"id": order_id, "status": status, "language": "hi", "paid_at": 1790000000,
             "product": "varsh-darpan-2027", "kind": "report", "report_id": "r1", "token": token,
             "currency": "INR"}
    # THE KEY IS ABSENT, not present and empty - that is the shape the question packs and the bundle
    # really have, and the shape that raised a KeyError on fifteen order-page tests once.
    if amount_paise is not None:
        order["amount_paise"] = amount_paise
    view = {"kind": "report", "fulfilment": "ready", "retrying": False, "messages": 0,
            "includes_report": True, "order_id": order_id,
            "amount_inr": (amount_paise / 100) if amount_paise else 99.0,
            "product_name": "Varsh Darpan 2027", "pdf_url": "/api/report/r1/pdf?token=x"}
    monkeypatch.setattr(store, "by_token", lambda t: order if t == token else None)
    monkeypatch.setattr(service, "status", lambda found, reveal_token=False: view)
    client.cookies.set(ad_tags.CONSENT_COOKIE, "yes")
    return client.get(f"/order/{token}")


def _attr(html, name):
    import re

    found = re.search(rf'{name}="([^"]*)"', html)
    return found.group(1) if found else None


def test_the_purchase_event_carries_the_order_id_so_a_reload_counts_once(configured, monkeypatch):
    """DECISION (44): transaction_id = order id, dedupe on refresh.

    The order page used to hand the partners a value and a currency and nothing to recognise the sale
    by, and the code said so: "Double-counting is still possible if somebody reloads it, which is a
    known and accepted limit of client-side conversion tracking". It is a tokenised page a buyer can
    sit on and refresh, and every refresh was another conversion - so the cost-per-sale that every ad
    decision is taken on would read better than the truth, in our favour, invisibly.

    Both partners deduplicate on an id WE supply: Meta on eventID, Google on transaction_id.
    """
    reply = _paid_order_page(configured, monkeypatch)
    assert reply.status_code == 200, reply.text[:300]
    html = reply.text
    assert _attr(html, "data-purchase-value") == "299.00"
    assert _attr(html, "data-purchase-currency") == "INR"
    assert _attr(html, "data-purchase-id") == "ord_abc123", \
        "no id reaches the partners, so a reload is a second conversion"


def test_an_unpaid_order_reports_no_purchase_at_all(configured, monkeypatch):
    """The event is worth money, so it fires where money actually changed hands and nowhere else.

    The route refuses an unpaid order outright - 404, no page at all - which is a stronger guarantee
    than a page that merely leaves the attribute off, and this asserts the guarantee that exists."""
    reply = _paid_order_page(configured, monkeypatch, status="created")
    assert reply.status_code == 404, \
        f"an unpaid order rendered an order page: {reply.status_code}"


def test_a_paid_order_with_no_amount_reports_nothing_rather_than_a_guess(configured, monkeypatch):
    """The question packs and the bundle carry no amount_paise. A conversion never reported costs a
    row in a dashboard; one reported with a made-up value corrupts every decision taken on it."""
    reply = _paid_order_page(configured, monkeypatch, amount_paise=None)
    assert reply.status_code == 200, reply.text[:300]
    assert not _attr(reply.text, "data-purchase-value")
    assert not _attr(reply.text, "data-purchase-id")


def test_an_ordinary_page_reports_no_purchase(configured):
    """Everything that is not an order page: a PageView and nothing else."""
    configured.cookies.set(ad_tags.CONSENT_COOKIE, "yes")
    html = configured.get(PAGE).text
    assert not _attr(html, "data-purchase-value")
    assert not _attr(html, "data-purchase-id")


def test_nothing_about_the_person_is_in_any_event(configured, monkeypatch):
    """DECISION (44): never put names, birth details, e-mail or phone into any pixel event.

    The order the page is built from carries a language, a product and an amount; this asserts that
    the only identifier that leaves is the order id, by checking the script tag's own attributes
    rather than trusting that nobody will add one later.
    """
    import re

    reply = _paid_order_page(configured, monkeypatch)
    assert reply.status_code == 200, reply.text[:300]
    tag = re.search(r"<script[^>]*ad-tags\.js[^>]*>", reply.text)
    assert tag, "the ad script is not on a page that should carry it"
    attrs = set(re.findall(r'(data-[a-z-]+)="', tag.group(0)))
    assert attrs == {"data-pixel-id", "data-ads-id", "data-purchase-label",
                     "data-purchase-value", "data-purchase-currency", "data-purchase-id",
                     # The sales-page view event. A product slug and a price, both the catalogue's.
                     "data-view-product", "data-view-value"}, attrs


def test_the_real_identifiers_are_not_in_any_tracked_file():
    """HIS ACCOUNTS, AND THEY LIVE IN THE ENVIRONMENT. The existing guard reads one module; this one
    asks git what is tracked, because the identifiers arrived while this feature was being wired and
    a value pasted into a template or a fixture is the way they would reach a public repository."""
    import subprocess

    import pathlib as _pathlib
    import re as _re

    # FROM .env, NOT FROM THE ENVIRONMENT. os.getenv here would return whatever the `configured`
    # fixture set, which is a placeholder that lives in this very file - so the test would either
    # find itself and fail, or pass while proving nothing. The real values live in .env, which is
    # gitignored, and they are the ones that must never appear in a tracked file.
    env_file = _pathlib.Path(__file__).resolve().parents[1] / ".env"
    if not env_file.exists():
        pytest.skip("no .env on this machine to check against")
    values = []
    for name in ("META_PIXEL_ID", "GOOGLE_ADS_CONVERSION_ID", "GOOGLE_ADS_PURCHASE_LABEL"):
        found = _re.search(rf"^{name}=(.+)$", env_file.read_text(encoding="utf-8"), _re.M)
        if found and found.group(1).strip():
            values.append(found.group(1).strip())
    if not values:
        pytest.skip("no advertising identifiers configured on this machine")
    tracked = subprocess.run(["git", "ls-files", "-z"], capture_output=True, text=True, check=True)
    import pathlib

    for name in tracked.stdout.split("\0"):
        if not name:
            continue
        path = pathlib.Path(name)
        if not path.is_file():
            continue
        try:
            body = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for value in values:
            assert value not in body, f"a live advertising identifier is committed in {name}"


def test_the_varsh_darpan_page_reports_a_product_view(configured):
    """DECISION (44): ViewContent on the Varsh Darpan page, with the price the page is showing."""
    configured.cookies.set(ad_tags.CONSENT_COOKIE, "yes")
    html = configured.get(PAGE).text
    assert _attr(html, "data-view-product") == "varsh-darpan-2027"
    value = _attr(html, "data-view-value")
    assert value and float(value) > 0, f"the view event carries no price: {value!r}"


def test_the_view_price_is_the_price_the_page_prints(configured):
    """The advertising value and the price in the box are the same number, or the cost-per-sale is
    computed against a figure nobody was ever charged. Read from the catalogue, not typed twice."""
    from app.payments import catalogue

    configured.cookies.set(ad_tags.CONSENT_COOKIE, "yes")
    html = configured.get(PAGE).text
    assert float(_attr(html, "data-view-value")) == float(catalogue.price_inr("varsh-darpan-2027"))


def test_an_ordinary_page_reports_no_product_view(configured):
    """Only a sales page says it is one."""
    configured.cookies.set(ad_tags.CONSENT_COOKIE, "yes")
    html = configured.get("/hi/").text
    assert not _attr(html, "data-view-product")


def test_no_event_is_declared_on_a_page_the_reader_has_not_consented_to(configured):
    """The attributes live on the script tag, and the tag is not written at all without consent -
    so this is really asking that the product and its price are not in the markup either."""
    configured.cookies.set(ad_tags.CONSENT_COOKIE, "no")
    html = configured.get(PAGE).text
    assert "ad-tags.js" not in html
    assert not _attr(html, "data-view-product")


def test_the_checkout_event_is_fired_through_the_one_guarded_hook():
    """InitiateCheckout is fired by pay.js, which knows when a checkout opens and nothing about
    advertising. The partners' names, the consent rule and the configured check stay in ad-tags.js,
    so this asserts the seam rather than the pixel: pay.js calls the hook and never fbq or gtag."""
    import pathlib

    pay = pathlib.Path("app/static/js/pay.js").read_text(encoding="utf-8")
    assert "rkAdEvent(\"InitiateCheckout\"" in pay, "pay.js does not report a checkout at all"
    assert "window.rkAdEvent" in pay
    for forbidden in ("fbq(", "gtag("):
        assert forbidden not in pay, f"pay.js talks to a partner directly: {forbidden}"

    tags = pathlib.Path("app/static/js/ad-tags.js").read_text(encoding="utf-8")
    assert "window.rkAdEvent = function" in tags, "the hook pay.js calls does not exist"


def test_no_advertising_tag_is_loaded_on_an_admin_page(configured, monkeypatch):
    """DECISION (44): public pages only, NOT /admin.

    The admin templates extend an admin base that has no ad block, so this holds by construction -
    but construction is what a template search path can quietly change, and an unauthenticated 404
    proves only that the page needs a login. So this signs in as an administrator, gives consent,
    and asks the pages themselves.

    What it is really guarding: an operator browsing their own site with the pixel live reports
    their own page views as an audience, and the conversion figures every ad decision rests on are
    then partly us.
    """
    from app.web import accounts, site

    admin = "boss@rashikundli-test.com"
    monkeypatch.setattr(site, "ADMIN_EMAILS", (admin,))
    configured.cookies.set(accounts.COOKIE_NAME, accounts.sign(admin))
    configured.cookies.set(ad_tags.CONSENT_COOKIE, "yes")

    seen = 0
    for path in ("/admin/usage", "/admin/quality", "/admin/work-report"):
        reply = configured.get(path)
        if reply.status_code != 200:
            continue
        seen += 1
        assert "ad-tags.js" not in reply.text, f"{path} loads the advertising tags"
        assert "connect.facebook.net" not in reply.text, f"{path} loads the Meta pixel"
        assert "googletagmanager.com" not in reply.text, f"{path} loads the Google tag"
    assert seen, "no admin page answered 200, so this asserted nothing"
