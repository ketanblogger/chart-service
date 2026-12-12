"""Meta Pixel and Google Ads conversion tracking: configured by environment, off until it is.

WHY THERE ARE NO IDENTIFIERS IN THIS FILE. The decision is explicit that the Pixel and Ads
identifiers come from the proprietor and are read from the environment - they are not ours to invent,
and a placeholder that looks like an ID is worse than none, because it reports conversions into
somebody else's account or silently into nowhere. So every function here returns None or False until
the environment says otherwise, and the whole feature is invisible on a site that has not been given
them. Nothing about the live site changes on the commit that adds this.

WHAT "AFTER CONSENT" MEANS HERE, because it is the part that is easy to get subtly wrong. The tags
are not loaded and then told not to fire: they are not fetched at all until a reader has said yes.
A script that has loaded has already set its cookies and already phoned home; asking it afterwards to
behave is not consent, it is theatre. `app/static/js/ad-tags.js` therefore inserts nothing until the
stored answer is yes, and the CSP below does not even permit the hosts until the IDs exist.

WHAT IS NOT GATED, and why it is not this module's call. Google Analytics already loads on every page
and has since long before this, and the privacy policy names its cookies. Whether GA should also move
behind the same gate is a real question with a real cost - it would put a hole in the measurement the
shop runs on - and it is the proprietor's to answer, not a decision to slip in alongside a feature
that was asked for. It is in the report with the rest.

THE PURCHASE EVENT GOES ON THE PAID ORDER PAGE ONLY. Not on the chart result, not on a thank-you
redirect that a reader can reach twice by pressing back: the page that knows an order is paid and
knows what it was worth.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

from fastapi import APIRouter, Request, Response

#: The cookie that records the reader's answer. First-party, no personal data in it: one of exactly
#: "yes" or "no", and absent until they have been asked.
CONSENT_COOKIE = "ad_consent"
CONSENT_MAX_AGE = 60 * 60 * 24 * 180      # six months, then ask again


@dataclass(frozen=True)
class AdConfig:
    """What the environment has been told. Every field may be empty."""

    pixel_id: str = ""
    ads_id: str = ""
    purchase_label: str = ""

    @property
    def any_configured(self) -> bool:
        return bool(self.pixel_id or self.ads_id)

    @property
    def can_report_purchase(self) -> bool:
        """Google needs BOTH halves: the conversion id and the label for this particular conversion.
        One without the other reports nothing and says nothing about it, which is the failure mode
        this property exists to make impossible to ship."""
        return bool(self.ads_id and self.purchase_label)


def config() -> AdConfig:
    """Read every time rather than cached at import: a deployment that adds the IDs and restarts
    should not depend on anybody remembering that this was frozen at module load."""
    return AdConfig(
        pixel_id=os.getenv("META_PIXEL_ID", "").strip(),
        ads_id=os.getenv("GOOGLE_ADS_CONVERSION_ID", "").strip(),
        purchase_label=os.getenv("GOOGLE_ADS_PURCHASE_LABEL", "").strip(),
    )


def consent_of(request) -> str:
    """"yes", "no", or "" when they have not been asked."""
    value = (request.cookies.get(CONSENT_COOKIE) or "").strip().lower()
    return value if value in ("yes", "no") else ""


def should_ask(request) -> bool:
    """Ask ONLY when there is something to ask about. A consent banner on a site that runs no ad
    tags is a banner that asks permission for nothing, annoys every reader, and trains them to click
    it away - and it would have shipped tonight, before any identifier existed, if this read only
    the cookie."""
    return config().any_configured and not consent_of(request)


def context(request) -> dict:
    """What base.html needs. Safe to call on every page."""
    settings = config()
    consented = consent_of(request) == "yes"
    return {
        "ads_configured": settings.any_configured,
        "ads_ask_consent": should_ask(request),
        "ads_consent_given": consented,
        # The identifiers reach the browser ONLY once consent is given. Before that they are not
        # even in the HTML: an identifier in the markup of a page whose reader said no is a thing
        # somebody can point at, and there is no reason for it to be there.
        "ads_pixel_id": settings.pixel_id if consented else "",
        "ads_ads_id": settings.ads_id if consented else "",
        "ads_purchase_label": settings.purchase_label if consented else "",
    }


#: The hosts each partner needs, by CSP directive. The comment in app/hardening.py is the reason
#: this is three lists and not one: a script-src entry on its own silently drops every hit, because
#: the pixel reports through an image and the tag talks back over connect-src.
META_HOSTS = {"script-src": ("https://connect.facebook.net",),
              "img-src": ("https://www.facebook.com",),
              "connect-src": ("https://www.facebook.com",)}
ADS_HOSTS = {"script-src": ("https://www.googleadservices.com",
                            "https://googleads.g.doubleclick.net"),
             "img-src": ("https://googleads.g.doubleclick.net", "https://www.google.com",
                         "https://www.google.co.in"),
             "connect-src": ("https://googleads.g.doubleclick.net",)}


def csp_additions() -> dict[str, tuple[str, ...]]:
    """The hosts to add to the policy, given what is configured - nothing when nothing is.

    THE POLICY STAYS AS TIGHT AS THE SITE ACTUALLY IS. Allowing Facebook and DoubleClick on a site
    that loads neither costs nothing today and quietly permits them the day somebody adds a snippet
    by hand, which is exactly the kind of thing a content policy exists to stop.
    """
    settings = config()
    out: dict[str, list[str]] = {}
    for configured, hosts in ((settings.pixel_id, META_HOSTS), (settings.ads_id, ADS_HOSTS)):
        if not configured:
            continue
        for directive, values in hosts.items():
            out.setdefault(directive, []).extend(values)
    return {k: tuple(dict.fromkeys(v)) for k, v in out.items()}


#: The strip's own words. Short on purpose: it says who the cookies belong to, what they are for, and
#: that saying no costs the reader nothing - which is true, and is the only honest reason a reader
#: has to say yes.
CONSENT_COPY = {'en': {'aria': 'Advertising cookies', 'text': 'We would like to use advertising cookies from Meta and Google to see which ads bring people here. Nothing is loaded unless you say yes, and the site works the same either way.', 'privacy_label': 'What we collect', 'yes': 'Allow', 'no': 'No thanks'}, 'hi': {'aria': 'विज्ञापन कुकीज़', 'text': 'हम Meta और Google की विज्ञापन कुकीज़ इस्तेमाल करना चाहेंगे, ताकि पता चले कि कौन-सा विज्ञापन लोगों को यहाँ लाया। आपकी हाँ के बिना कुछ भी लोड नहीं होता, और साइट दोनों ही हालत में एक जैसी चलती है।', 'privacy_label': 'हम क्या इकट्ठा करते हैं', 'yes': 'ठीक है', 'no': 'नहीं, धन्यवाद'}, 'mr': {'aria': 'जाहिरात कुकीज', 'text': 'कोणती जाहिरात लोकांना इथे आणते हे पाहण्यासाठी आम्हाला Meta आणि Google च्या जाहिरात कुकीज वापरायच्या आहेत. तुमच्या होकाराशिवाय काहीही लोड होत नाही, आणि साइट दोन्ही बाबतीत सारखीच चालते.', 'privacy_label': 'आम्ही काय गोळा करतो', 'yes': 'ठीक आहे', 'no': 'नको, धन्यवाद'}}


def consent_copy(lang: str, privacy_href: str) -> dict:
    """The strip's words plus the link to the policy that names the partners and their cookies."""
    words = dict(CONSENT_COPY.get(lang) or CONSENT_COPY["en"])
    words["privacy_href"] = privacy_href
    return words


# ---- the reader's answer -------------------------------------------------------------------------

def _router():
    """One endpoint: record the answer. Built lazily so importing this module costs no FastAPI."""
    from fastapi import APIRouter, Request, Response

    router = APIRouter()

    # UNDER /api/, NOT AT THE ROOT. tests/test_no_hardcoded_paths.py allows a JavaScript path
    # literal only when it starts with /api/ or /static/ - every page URL comes from the registry -
    # and this is an endpoint rather than a page, so /api/ is where it belonged in the first place.
    @router.post("/api/ad-consent")
    async def record(request: Request) -> Response:
        """Store yes or no. The cookie is set HERE rather than in the browser so that its lifetime,
        its SameSite and its Secure flag are decided in one place and cannot drift per page.

        IT ANSWERS 204 WHATEVER HAPPENS, like the other beacons on this site: a reader clicking
        "no" must never be shown an error, and a reader clicking "yes" must never have their page
        broken by our bookkeeping.
        """
        choice = ""
        try:
            body = await request.json()
            choice = str(body.get("choice", "")).strip().lower()
        except Exception:  # noqa: BLE001 - a malformed body is a no-op, not a 400
            choice = ""
        response = Response(status_code=204)
        if choice in ("yes", "no"):
            response.set_cookie(
                CONSENT_COOKIE, choice,
                max_age=CONSENT_MAX_AGE, httponly=False, samesite="lax",
                secure=(request.url.scheme == "https"), path="/",
            )
        return response

    return router


router = _router()
