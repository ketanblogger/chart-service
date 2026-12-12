"""Payment API. Shapes are documented in docs/API.md ("Payments"); the operator's guide is docs/PAYMENTS.md.

Trust model: nothing is unlocked because a browser says so. `/verify` needs Razorpay's HMAC over (our stored
order id | payment id) made with the key secret; `/webhook` needs Razorpay's HMAC over the raw body made with the
webhook secret. Neither endpoint acts on cookies, so they need no CSRF token; `/order` only creates an unpaid
order (the uid cookie is SameSite=Lax + httpOnly) and is rate-limited.
"""

import datetime as dt
import json
import logging
import time
from typing import Literal

from fastapi import APIRouter, HTTPException, Query, Request, Response
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel, Field, model_validator

from app import analytics
from app.ai import chat_identity as identity
from app.web import accounts, site
from app.ai import chat_store
from app.ai.report import Birth
from app.api import BirthDetails

from . import catalogue, credit_note, gst, invoice, razorpay, service, states, store

log = logging.getLogger(__name__)
router = APIRouter(prefix="/api/payments")

ORDERS_PER_HOUR_PER_USER = 10
ORDERS_PER_HOUR_PER_IP = 30
VERIFIES_PER_HOUR_PER_IP = 60
MAX_WEBHOOK_BYTES = 256 * 1024  # real events are a few KB; this endpoint is unauthenticated until the HMAC is checked
_NAME = Field(default=None, max_length=60)


# A BIRTH DATE THAT CANNOT BE WHAT THE BUYER MEANT, refused BEFORE any money moves - and that is now
# ONE case, not three.
#
# THE CUSTOMER WAS RIGHT AND I WAS WRONG. A paid report failed six times for a chart whose stored birth
# date was the day of the sale, and I read that as a mistyped field: nobody, I reasoned, buys a reading
# of a person who is hours old. So this refused any date inside the last year and said so in three
# languages. The customer has since confirmed the date was CORRECT - the chart is a newborn's - and
# gave the birth time. The failure was entirely the current-month bug in the timeline, fixed in
# 3b2e365, and nothing was mistyped at all.
#
# A newborn's kundali is not an edge case; it is one of the commonest readings there is, asked for at
# the naming. This check would have refused that customer at the Razorpay button and called their
# correct date a mistake, which is worse than the crash it was meant to prevent: a crash gets refunded
# and retried, while a refusal turns a real buyer away and tells them they are wrong.
#
# What is left is the only thing that cannot be a date of birth: one in the future. A date today is
# allowed, because a baby born this morning has a chart and someone may well want it read.

_BIRTH_DATE_REFUSALS = {
    "en": {
        "future": "A birth date cannot be in the future. Please check the date you entered.",
    },
    "hi": {
        "future": "\u091c\u0928\u094d\u092e \u0924\u093f\u0925\u093f \u092d\u0935\u093f\u0937\u094d\u092f \u0915\u0940 \u0928\u0939\u0940\u0902 \u0939\u094b \u0938\u0915\u0924\u0940\u0964 \u0915\u0943\u092a\u092f\u093e \u0926\u0930\u094d\u091c \u0915\u0940 \u0917\u0908 \u0924\u093e\u0930\u0940\u0916\u093c \u091c\u093e\u0901\u091a \u0932\u0947\u0902\u0964",
    },
    "mr": {
        "future": "\u091c\u0928\u094d\u092e\u0924\u093e\u0930\u0940\u0916 \u092d\u0935\u093f\u0937\u094d\u092f\u093e\u0924\u0940\u0932 \u0905\u0938\u0942 \u0936\u0915\u0924 \u0928\u093e\u0939\u0940. \u0915\u0943\u092a\u092f\u093e \u0924\u0941\u092e\u094d\u0939\u0940 \u0926\u093f\u0932\u0947\u0932\u0940 \u0924\u093e\u0930\u0940\u0916 \u0924\u092a\u093e\u0938\u093e.",
    },
}


def birth_date_refusal(born, *, today, language: str = "en") -> str | None:
    """The reason this date cannot be a date of birth, in `language`, or None if it can.

    ONE case. See the note above: the "recent" and "today" refusals were written from a wrong reading
    of a real order and would have turned away the very customer who prompted them. `today` is passed
    in rather than read here so the rule is testable without the clock.
    """
    words = _BIRTH_DATE_REFUSALS.get(language) or _BIRTH_DATE_REFUSALS["en"]
    return words["future"] if born > today else None


class OrderRequest(BaseModel):
    """`product` decides everything about the price. There is deliberately no amount field."""

    # Every id the catalogue sells. A retired id (`consultation-pack`) is deliberately absent: it still
    # works for the people who bought one, but it cannot be bought again.
    product: Literal["kundali-report", "kundali-report-simple", "matching-report", "mangal-dosha-remedy",
                     "sade-sati-guide", "numerology-report", "biodata-premium",
                     "consultation-basic", "consultation-premium",
                     # The numerology consultation's own tiers: questions only, no bundled report.
                     # Without them here the paywall offered two products the API refused with 422.
                     "numerology-mini", "numerology-pack",
                     # Varsh Darpan. Being here does NOT make it buyable - catalogue.item() consults
                     # its staging flag and `service` refuses anything `sellable()` returns None for -
                     # it makes it buyable ON THE DAY HE TURNS THE FLAG ON. Left out, launch morning
                     # would be a flag flip followed by a 422 for every customer, which is precisely
                     # how the two numerology tiers failed above. tests/test_payments.py now asserts
                     # this list covers everything the catalogue sells, so the next one cannot.
                     "varsh-darpan-2027"]
    language: Literal["en", "hi", "mr"] = "en"  # reports only; a consultation purchase uses the consultation's language
    # PAY FROM THE BALANCE, if there is one. Opt-in, never a default: a balance quietly consumed is a
    # balance the customer was saving for something else. The server decides how much it covers - the
    # browser cannot send an amount here any more than it can send a price.
    use_wallet: bool = False
    birth: BirthDetails | None = None
    boy: BirthDetails | None = None
    girl: BirthDetails | None = None
    session_id: str | None = Field(default=None, min_length=10, max_length=80)
    # THE NUMEROLOGY REPORT'S OWN FIELDS. It is bought with a name and a date of birth; `birth` is
    # deliberately absent, because the report casts no chart and will not ask for an hour or a city
    # it does not use. The same shape the muhurta order takes, for the same reason.
    born: dt.date | None = None
    numbers: list[str] | None = Field(default=None, max_length=4)
    name: str | None = _NAME
    boy_name: str | None = _NAME
    girl_name: str | None = _NAME
    # REQUIRED since 2026-09-26. It was optional, and the buyers who skipped it were exactly the ones who
    # could not be helped when they lost the tab - the order-link e-mail exists for that moment, so the
    # address it needs cannot be optional. The browser also asks for it twice (pay.js `validateForm`): a
    # typo here stops being a bad receipt and becomes, once accounts arrive, someone else's account.
    email: str = Field(max_length=120, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    phone: str | None = Field(default=None, pattern=r"^\+?[0-9]{10,13}$")
    # REQUIRED since 2026-09-28: the buyer's state, as a two-digit GST state code. It is the place of supply,
    # which decides whether the tax is CGST+SGST or IGST, and nothing can derive it - so a sale without it is a
    # sale that cannot be invoiced correctly. A two-digit string, not an int: "07" is Delhi and 7 is nothing.
    #
    # Making a checkout field required is the change that broke the consultation for two days in September: the
    # API began refusing orders without an e-mail while the paywall button still collected none, and the tests
    # passed a hand-written form no page produced. So this field arrives in the SAME commit as the select that
    # collects it on every path, and scripts/browser_check_payments.py asserts it for all seven products in a
    # real browser - a green unit suite is not evidence for this class of failure.
    place_of_supply: str = Field(min_length=2, max_length=2, pattern=r"^[0-9]{2}$")

    @model_validator(mode="after")
    def _right_shape(self):
        item = catalogue.sellable(self.product)
        if item is None:
            raise ValueError(f"{self.product} is not on sale")
        if not states.sells_to(self.place_of_supply):
            # The pattern above only proves it is two digits. 25 and 28 are retired codes and 99 is nothing:
            # a place of supply no return accepts has to be refused here rather than printed on an invoice.
            #
            # `sells_to`, not `is_known`, is also what keeps the EXPORT code ("96", Outside India) out while
            # `EXPORT_SALES_ENABLED` is off. That entry bills at 0% GST, so refusing it on the SERVER is the
            # whole of the protection: the option is absent from the dropdown, but a dropdown is a suggestion -
            # anyone can post `"place_of_supply": "96"` at this endpoint, and a validator that trusted the page
            # would hand them the zero rate for the price of opening devtools. This is that check.
            raise ValueError(f"place_of_supply {self.place_of_supply!r} is not a GST state code we sell to")
        if item.kind == "download":
            # A DOWNLOAD IS BOUGHT, NOT GENERATED. There is no chart, no report and no session: the
            # buyer unlocks something they then make themselves, as often as they like. Asking for
            # birth details here would be collecting them for no purpose, and for the biodata
            # premium designs it would also contradict that page's own privacy line.
            if self.birth is not None or self.boy is not None or self.girl is not None:
                raise ValueError(f"{self.product} takes no birth details - nothing is computed")
        elif item.kind == "pack":
            if not self.session_id:
                raise ValueError(f"{self.product} needs `session_id`")
        elif self.product == "numerology-report":
            if not self.born:
                raise ValueError("numerology-report needs `born` (the date of birth)")
            if not (self.name or "").strip():
                raise ValueError("numerology-report needs `name`")
            if self.birth is not None:
                raise ValueError(
                    "numerology-report takes `name` and `born`, not `birth` - it casts no chart and "
                    "has no use for a birth time or place")
        elif self.product == "matching-report":
            if self.boy is None or self.girl is None:
                raise ValueError("matching-report needs `boy` and `girl` birth details")
        elif self.birth is None:
            raise ValueError(f"{self.product} needs `birth` details")
        # EVERY DATE THIS ORDER CARRIES, before any money moves - `birth`, both halves of a matching
        # report, and the numerology report's `born`, which is the only date that product has.
        from app.ai.report import today_ist

        today = today_ist()
        for field, value in (("birth", self.birth), ("boy", self.boy), ("girl", self.girl)):
            if value is not None:
                refusal = birth_date_refusal(value.date, today=today, language=self.language)
                if refusal:
                    raise ValueError(refusal)
        if self.born is not None:
            refusal = birth_date_refusal(self.born, today=today, language=self.language)
            if refusal:
                raise ValueError(refusal)
        return self

    def births(self) -> list[Birth]:
        if self.product == "matching-report":
            people = [self.boy, self.girl]
        elif self.birth is None:
            # NO BIRTH DETAILS AT ALL, which for the numerology report is not a missing field but
            # the rule: the validator above REFUSES a `birth` on it, because it casts no chart.
            # This method dereferenced self.birth regardless, so every numerology order raised
            # AttributeError and the Rs 199 report could not be bought even with a perfect browser.
            # The report generator asks for exactly zero births for this product.
            return []
        else:
            people = [self.birth]
        return [Birth(p.date, p.time, p.lat, p.lon, p.timezone, p.city) for p in people]

    def numerology_inputs(self) -> dict | None:
        """The name and date a numerology report is WRITTEN FROM, to be stored on the order.

        WHY THE ORDER MUST CARRY THESE. Fulfilment regenerates the report after payment, and a
        numerology report is written from its numbers - which are a function of the name and the
        date of birth. The order stored only `subject`, a one-way digest of those numbers, so after
        a real customer paid on 5 November there was nothing on the order to rebuild them from:
        fulfilment raised "needs numerology_facts" five times and could never have succeeded on any
        retry, because the inputs were gone. A chart order has always stored its births for exactly
        this reason; this is the same record for a product that has no births.
        """
        if self.product != "numerology-report" or not self.born:
            return None
        return {"name": (self.name or "").strip()[:60], "born": self.born.isoformat()}

    def subject(self) -> str | None:
        """What identifies this report when it is not about a chart. None for every other product,
        whose ids are then exactly what they always were."""
        if self.product != "numerology-report" or not self.born:
            return None
        from app.ai.report import facts_digest
        from app.numerology import core

        return facts_digest(core.for_chat(self.born, (self.name or "").strip()))

    def names(self) -> dict:
        raw = {"boy": self.boy_name, "girl": self.girl_name} if self.product == "matching-report" else {"self": self.name}
        return {key: " ".join(value.split())[:60] for key, value in raw.items() if value and value.strip()}


class VerifyRequest(BaseModel):
    razorpay_order_id: str = Field(min_length=8, max_length=64, pattern=r"^[A-Za-z0-9_]+$")
    razorpay_payment_id: str = Field(min_length=8, max_length=64, pattern=r"^[A-Za-z0-9_]+$")
    razorpay_signature: str = Field(min_length=32, max_length=128)


def _error(status: int, code: str, message: str, headers: dict | None = None) -> HTTPException:
    return HTTPException(status_code=status, detail={"error": code, "message": message}, headers=headers)


def _not_configured() -> HTTPException:
    return _error(503, "payments_not_configured", "Online payment is launching soon.")


def _limit(key: str, limit: int) -> None:
    try:
        chat_store.check_rate(key, limit, 3600)
    except chat_store.RateLimited as exc:
        raise _error(429, "rate_limited", "Too many payment attempts. Please wait a little and try again.",
                     {"Retry-After": str(exc.retry_after)}) from exc


def _chart_pack(packs: list[dict]) -> dict:
    """The entry CHART consultation tier in `packs`, or {} when none is on sale.

    Chosen by what it is, never by position: `packs` carries the numerology consultation's
    questions-only tiers too, and those are appended rather than sorted in by price for exactly this
    reason - so that a cheaper entry cannot change what an existing caller is told a consultation
    costs. Reading packs[0] gave that away the moment the chart tiers came off sale.
    """
    numerology = set(catalogue.NUMEROLOGY_PACKS)
    for entry in packs:
        if entry["product"] not in numerology:
            return {**entry, "messages": entry["messages"]}
    return {}


@router.get("/config")
def config() -> dict:
    """What the page may know: whether payments are on, the public key id, and the price list."""
    packs = [{"product": entry.product, "price_inr": entry.price_inr, "messages": entry.messages,
              "includes_report": entry.bundled_report} for entry in catalogue.all_items() if entry.kind == "pack"]
    settings = gst.get_settings()
    # Split once per product and reuse. `entry.gst` re-reads the setting on every access, and a response that
    # read it seven times could describe two different rates in one payload if it changed mid-request.
    taxed = [(entry.product, gst.split(entry.base_paise, settings)) for entry in catalogue.all_items()]
    return {"enabled": razorpay.configured(), "key_id": razorpay.key_id() if razorpay.configured() else None,
            "test_mode": razorpay.is_test_mode(), "currency": catalogue.CURRENCY, "prices_inr": catalogue.prices_inr(),
            "packs": packs,
            # `prices_inr` above is and stays the LISTED price, because that is what every existing caller
            # reads it as. The tax sits in its own block: the rate, whether the list prices contain it, and
            # the charge each product actually produces - so a caller can show a total without recomputing
            # one. `charged_paise` is what Razorpay will be asked for, to the paisa.
            "gst": {"rate": settings.rate_text, "inclusive": settings.inclusive,
                    "amounts_inr": {product: {"base": tax.base_inr, "gst": tax.gst_inr, "total": tax.total_inr}
                                    for product, tax in taxed},
                    "charged_paise": {product: tax.total_paise for product, tax in taxed}},
            # `pack` IS THE CHART CONSULTATION OR IT IS NOTHING, and never whatever happens to be first.
            # It stayed as the Basic tier for older callers; both chart tiers have since been withdrawn
            # from sale - a question is paid for from the wallet at Rs 9 - so all_items() stops yielding
            # them and packs[0] became `numerology-mini`, Rs 29 for 3 questions. An older caller reading
            # `pack` would have been told THAT is what a consultation costs: a different product, a
            # different price, and one that cannot produce the chart report this field implies.
            #
            # {} is what the field already answers when nothing is sold, so a caller that copes with
            # today's empty pack list has nothing new to learn.
            "pack": _chart_pack(packs)}


# The public paths of a purchase, in ONE place - and built from the ROUTER'S OWN PREFIX, never spelled out.
#
# Spelled out, they were wrong: this router is mounted at `/api/payments`, so the invoice really lives at
# `/api/payments/invoice/{token}` and the credit note at `/api/payments/credit-note/{token}/{refund_id}`.
# "My orders" offered the unprefixed versions and both answered the site's 404 page, because nothing had
# ever matched them. The order page did not show the fault: `/order/{token}` is served by the WEB router,
# which has no prefix, so that one link was right by accident.
#
# Deriving from `router.prefix` means a remount moves these with it. The same class of mistake as the
# `order_id` key: a value invented in one module instead of taken from the module that owns it.
def public_paths(token: str) -> dict[str, str]:
    return {"order": f"/order/{token}",                      # the web router's page, deliberately unprefixed
            "invoice": f"{router.prefix}/invoice/{token}",
            "invoice_pdf": f"{router.prefix}/invoice/{token}/pdf"}


def credit_note_path(token: str, refund_id: str, pdf: bool = False) -> str:
    return f"{router.prefix}/credit-note/{token}/{refund_id}" + ("/pdf" if pdf else "")


def _buyer_id(request: Request, response: Response) -> str:
    """Who is buying, for entitlements and credits: the signed-in account, else the cookie.

    Always (re)sets the uid cookie as before, so a buyer who later signs out, or a server with
    `CHAT_LOGIN=off`, still has the identity the previous behaviour gave them."""
    cookie_user = identity.user_id_from_request(request) or identity.new_user_id()
    identity.set_user_cookie(response, cookie_user)
    if site.CHAT_LOGIN:
        email = accounts.session_email(request)
        if email:
            return accounts.account_id(email)
    return cookie_user


@router.post("/order")
def create_order(body: OrderRequest, request: Request, response: Response) -> dict:
    if not razorpay.configured():
        raise _not_configured()
    # ONE IDENTITY, the same one the consultation uses. A purchase credits questions and records who owns a
    # report; the chat reads both back. While the chat's identity was the cookie and this one was too, they
    # agreed by construction. Since sign-in became compulsory the chat's identity is the ACCOUNT, and a
    # purchase still keyed to the cookie would mean a bundle whose questions land on one identity and whose
    # report is owned by another - which showed up as "buy the PDF you already own" being offered twice.
    # The cookie is still set and still used when nobody is signed in, which is what CHAT_LOGIN=off restores.
    user_id = _buyer_id(request, response)
    _limit(f"order:ip:{identity.ip_bucket(identity.client_ip(request))}", ORDERS_PER_HOUR_PER_IP)
    _limit(f"order:uid:{user_id}", ORDERS_PER_HOUR_PER_USER)
    item = catalogue.sellable(body.product)
    if item is None:  # the model validator already refused it; belt and braces if the two ever disagree
        raise _error(422, "not_on_sale", "This product is not on sale.")
    # WHERE THIS BUYER STARTED, read from the cookie the visit middleware set, and stored on the order.
    # One of six words; the cookie carries nothing else and this is the only thing read off it. An order
    # placed by a browser that never saw a page - an API caller, a test - simply has none, and NULL means
    # "not recorded" rather than "other".
    entry = (request.cookies.get(analytics.ENTRY_COOKIE) or "").strip() or None
    if entry not in analytics.ENTRY_VALUES:
        entry = None
    try:
        if item.kind == "download":
            return service.create_order(item, user_id, entry=entry, language=body.language,
                                        email=body.email, phone=body.phone,
                                        place_of_supply=body.place_of_supply,
                                        use_wallet=body.use_wallet)
        if item.kind == "pack":
            return service.create_order(item, user_id, entry=entry, session_id=body.session_id,
                                        email=body.email, phone=body.phone,
                                        place_of_supply=body.place_of_supply,
                                        use_wallet=body.use_wallet)
        return service.create_order(item, user_id, entry=entry, language=body.language, births=body.births(),
                                    names=body.names(), subject=body.subject(),
                                    numerology=body.numerology_inputs(),
                                    email=body.email, phone=body.phone, place_of_supply=body.place_of_supply,
                                    use_wallet=body.use_wallet)
    except service.OrderError as exc:
        raise _error(exc.status, exc.code, str(exc)) from exc
    except razorpay.RazorpayError as exc:
        log.error("could not create a Razorpay order for %s: %s", body.product, exc)
        raise _error(503, "payment_service_unavailable", exc.public_message) from exc


@router.post("/verify")
def verify(body: VerifyRequest, request: Request) -> dict:
    """Checkout's success handler posts here. The signature is checked BEFORE anything is unlocked."""
    if not razorpay.configured():
        raise _not_configured()
    _limit(f"verify:ip:{identity.ip_bucket(identity.client_ip(request))}", VERIFIES_PER_HOUR_PER_IP)
    order = store.by_razorpay_id(body.razorpay_order_id)  # the id we stored when we created the order
    if order is None:
        raise _error(404, "order_not_found", "We could not find this order.")
    if not razorpay.verify_payment_signature(order["razorpay_order_id"], body.razorpay_payment_id, body.razorpay_signature):
        log.warning("REJECTED payment signature for order %s (payment id %s)", order["id"], body.razorpay_payment_id)
        raise _error(400, "bad_signature", "This payment could not be verified. If money was deducted, it will be "
                                           "confirmed automatically within a few minutes.")
    order = service.confirm_payment(order["razorpay_order_id"], body.razorpay_payment_id, via="verify")
    return service.public_view(order, reveal_token=True)  # a valid signature proves this caller is the payer


def _webhook_result(name: str, order_id: str | None, status: str) -> dict:
    """ONE INFO line per webhook event, whatever happens to it, and the body Razorpay gets back.

    Every exit from the handler goes through here, so "the journal shows nothing for that event" can only mean
    the event never arrived or the signature failed (both of which log a WARNING of their own). Before this,
    the only webhook that left a trace was one that went wrong - so the live refund on 2026-09-29 was
    diagnosed from the database rather than from the journal, and an `ignored` event left no evidence at all
    that it had been received. `status` is the word we return to Razorpay, so the journal and the HTTP
    response cannot disagree.

    OUR order id, never a customer detail: no e-mail, no name, no birth data, no amount for a payment we
    refused to fulfil. The amounts that do belong in the journal are logged by service.py against the same
    order id.
    """
    log.info("webhook %s: order %s -> %s", name or "(no event name)", order_id or "-", status)
    return {"status": status}


def _credit_wallet_topup(name: str, razorpay_order_id: str, payment_id: str,
                         amount, currency) -> dict | None:
    """One verified recharge -> one ledger credit. None means this was not a recharge at all.

    THE AMOUNT CHECK IS THE SAME ONE A SALE GETS, and for the same reason: the webhook is signed, so
    the event is genuinely Razorpay's, but nothing in that signature says the amount matches what we
    asked for. Crediting whatever arrived would make the wallet a place to deposit one rupee and be
    credited for the order's thousand.
    """
    from app.payments import wallet_topup

    topup = wallet_topup.by_razorpay_id(razorpay_order_id)
    if topup is None:
        return None
    if amount != topup["amount_paise"] or currency != topup["currency"]:
        log.error("webhook %s for wallet topup %s: amount %r %r does not match %s %s - NOT crediting",
                  name, topup["id"], amount, currency, topup["amount_paise"], topup["currency"])
        return _webhook_result(name, topup["id"], "amount_mismatch")
    entry = wallet_topup.credit_paid(topup, payment_id)
    return _webhook_result(name, topup["id"], "wallet_credited" if entry else "wallet_already_credited")


@router.post("/webhook")
async def webhook(request: Request) -> dict:
    """Razorpay -> us. Same idempotent fulfilment as /verify, so closing the tab after paying loses nothing."""
    if not razorpay.webhook_configured():
        raise _error(503, "webhook_not_configured", "RAZORPAY_WEBHOOK_SECRET is not set.")
    if int(request.headers.get("content-length") or 0) > MAX_WEBHOOK_BYTES:
        raise _error(413, "too_large", "Webhook body too large.")
    raw = await request.body()  # the exact bytes Razorpay signed - never re-serialise before checking
    if len(raw) > MAX_WEBHOOK_BYTES:
        raise _error(413, "too_large", "Webhook body too large.")
    if not razorpay.verify_webhook_signature(raw, request.headers.get("x-razorpay-signature")):
        # TWO DIFFERENT EVENTS, and only one of them is worth waking somebody for.
        #
        # A body that is not a Razorpay event at all - `{}`, a scan, the deploy smoke check proving this
        # endpoint rejects a bad signature - tells us nothing except that something knocked. A body that
        # LOOKS like a real event but is signed wrongly is the one that means either the secret has
        # drifted from the dashboard or somebody is trying to fulfil orders for free, and that is what the
        # alert is counting. Logged at INFO and WARNING respectively; `app/admin/errors.py` counts the
        # warning. The distinction is in the BODY, not in a header, because a header anybody can send
        # would be a way to switch the alert off from outside.
        if _looks_like_an_event(raw):
            log.warning("REJECTED webhook: bad or missing X-Razorpay-Signature on a well-formed event")
        else:
            log.info("webhook knocked with a body that is not an event (%d bytes); rejected", len(raw))
        raise _error(400, "bad_signature", "Invalid webhook signature.")
    try:
        event = json.loads(raw)
        name = str(event.get("event", ""))
        payload = event.get("payload") or {}
        payment = ((payload.get("payment") or {}).get("entity")) or {}
        # A REFUND EVENT CARRIES A REFUND ENTITY, not a payment one, and that entity has `payment_id` and NO
        # `order_id`. Assuming symmetry with payment.captured here would read an empty dict and silently ignore
        # every refund - which is what happened until 2026-09-29, when refund.processed fell through to
        # "ignored" while being subscribed on the live webhook.
        refund = ((payload.get("refund") or {}).get("entity")) or {}
    except (ValueError, AttributeError):
        raise _error(400, "bad_payload", "Webhook body is not the expected JSON.")
    event_id = request.headers.get("x-razorpay-event-id")
    if event_id and not await _in_thread(store.record_webhook_event, event_id, name):
        return _webhook_result(name, None, "duplicate")
    if name == "refund.processed":
        return await _refund_processed(name, refund)
    razorpay_order_id, payment_id = payment.get("order_id"), payment.get("id")
    if not razorpay_order_id or not payment_id:
        return _webhook_result(name, None, "ignored")
    order = await _in_thread(store.by_razorpay_id, razorpay_order_id)
    if order is None:
        # A WALLET RECHARGE IS NOT IN `orders`, deliberately - a top-up is money in, not a supply, so
        # it is neither invoiced nor fulfilled (app/payments/wallet_topup.py says why). It still
        # arrives down this same signed webhook, so it has to be looked for HERE, before the event is
        # written off as somebody else's order on the same Razorpay account. Missing this would take
        # the customer's money and credit nothing.
        if name in ("payment.captured", "order.paid"):
            handled = await _in_thread(_credit_wallet_topup, name, razorpay_order_id, payment_id,
                                       payment.get("amount"), payment.get("currency"))
            if handled is not None:
                return handled
        return _webhook_result(name, None, "ignored")  # some other order on the same Razorpay account
    if name in ("payment.captured", "order.paid"):
        # WHAT THE GATEWAY WAS ASKED FOR, which is not always the price. An order part-paid from the
        # wallet asks Razorpay for the shortfall only, so comparing against the full `amount_paise`
        # would declare a mismatch on a perfectly good payment and leave a paid order unfulfilled.
        # `wallet_paise` is 0 for every ordinary sale, so this is the same check it has always been.
        due_from_gateway = int(order["amount_paise"]) - int(order["wallet_paise"] or 0)
        if payment.get("amount") != due_from_gateway or payment.get("currency") != order["currency"]:
            log.error("webhook %s for order %s: amount %r %r does not match the %s %s due from the "
                      "gateway (price %s, wallet %s) - NOT fulfilling", name, order["id"],
                      payment.get("amount"), payment.get("currency"), due_from_gateway,
                      order["currency"], order["amount_paise"], order["wallet_paise"] or 0)
            return _webhook_result(name, order["id"], "amount_mismatch")
        await _in_thread(service.confirm_payment, razorpay_order_id, payment_id, "webhook")
        return _webhook_result(name, order["id"], "ok")
    if name == "payment.failed":
        await _in_thread(store.mark_attempt_failed, razorpay_order_id, str(payment.get("error_description") or "payment failed"))
        return _webhook_result(name, order["id"], "noted")
    return _webhook_result(name, order["id"], "ignored")


async def _refund_processed(name: str, refund: dict) -> dict:
    """A refund Razorpay has actually paid back. Bookkeeping only - nothing is un-delivered.

    Deliberately NOT sharing the amount check that guards `payment.captured`: there the amount must equal the
    charge or we refuse to fulfil, whereas a PARTIAL refund legitimately differs, and copying that check across
    would have rejected exactly the case this exists to record.
    """
    refund_id, payment_id = refund.get("id"), refund.get("payment_id")
    amount = refund.get("amount")
    if not refund_id or not payment_id or not isinstance(amount, int) or amount <= 0:
        return _webhook_result(name, None, "ignored")
    order = await _in_thread(store.by_payment_id, payment_id)
    if order is None:
        return _webhook_result(name, None, "ignored")   # a refund on another order of this Razorpay account
    updated = await _in_thread(_record_refund, order["id"], refund_id, amount, refund.get("created_at"))
    if updated is None:
        return _webhook_result(name, order["id"], "ignored")
    # The credit note for this refund: its own consecutive series, reducing the taxable value and the tax
    # proportionally (app/payments/credit_note.py). Issued here rather than when the document is first opened,
    # for the same reason the invoice number is allocated at payment: the series has to be consecutive in the
    # thing being numbered, not in the order somebody happens to click. Idempotent, so a retried delivery
    # neither renumbers nor duplicates it.
    note = await _in_thread(credit_note.issue, updated, refund_id)
    if note:
        log.info("order %s: credit note %s for refund %s", order["id"], note, refund_id)
    else:
        log.warning("order %s: refund %s recorded with NO credit note (no invoice, or no GST on the sale) - "
                    "if this sale carried GST it has to be issued by hand", order["id"], refund_id)
    log.warning("REFUND %s on order %s: Rs %s of Rs %s refunded (%s). The reading is NOT withdrawn; issuing a "
                "credit note is a separate, open accounting decision.", refund_id, order["id"],
                (updated["refunded_paise"] or 0) / 100, (updated["amount_paise"] or 0) / 100,
                updated["refund_state"])
    return _webhook_result(name, order["id"], updated["refund_state"])


def _looks_like_an_event(raw: bytes) -> bool:
    """Is this shaped like a Razorpay webhook at all? Used only to decide how loudly to log a rejection.

    Deliberately cheap and structural: an `event` name and a `payload` object. It never decides whether to
    ACCEPT anything - the signature does that, before this is called and regardless of what this says.
    """
    try:
        body = json.loads(raw.decode("utf-8") or "{}")
    except (ValueError, UnicodeDecodeError):
        return False
    return isinstance(body, dict) and bool(body.get("event")) and isinstance(body.get("payload"), dict)


def _record_refund(order_id: str, refund_id: str, amount: int, created_at) -> dict | None:
    at = float(created_at) if isinstance(created_at, (int, float)) else time.time()
    recorded = store.record_refund(order_id, refund_id=refund_id, amount_paise=amount, at=at)
    if recorded:
        try:
            from app import analytics

            order = store.get_order(order_id) or {}
            # A refund is NEGATIVE revenue, so the margin on the dashboard is the real one rather than the
            # one before anybody asked for their money back.
            analytics.record_event("report", "refund", account_id=order.get("user_id") or "",
                                   revenue_inr=-(amount or 0) / 100, lang=order.get("language") or "",
                                   detail=order.get("product") or "")
        except Exception:  # noqa: BLE001 - counting never touches a refund
            log.exception("refund not counted")
    return recorded


async def _in_thread(function, *args):
    from starlette.concurrency import run_in_threadpool

    return await run_in_threadpool(function, *args)


class RatingRequest(BaseModel):
    """A tap. The token is the credential, exactly as it is for the download on the same page."""

    token: str = Field(min_length=20, max_length=80)
    score: int = Field(ge=1, le=5)
    language: str | None = Field(default=None, max_length=2)


class TopupRequest(BaseModel):
    """A recharge. `amount_inr` is the only thing the customer chooses, and it is bounded server-side."""

    amount_inr: int = Field(ge=1, le=100_000)


@router.get("/wallet")
def wallet_summary(request: Request) -> dict:
    """The balance and the recent entries, for the signed-in account only.

    NO EMAIL IN, EVER. Taking an address from the request would let anyone read anyone's balance and
    their purchase history with it; the account is read from the session the same way the chat reads
    it. Signed out, the honest answer is a zero balance and `signed_in: false`, not a 401 - the buy
    panel asks this on every load and a 401 there is an error in a console for a state that is normal.
    """
    from app.payments import wallet

    email = accounts.session_email(request)
    if not email:
        return {"signed_in": False, "balance_paise": 0, "balance_inr": 0, "entries": []}
    return {"signed_in": True, "balance_paise": wallet.balance_paise(email),
            "balance_inr": wallet.balance_paise(email) / 100,
            "quick_inr": list(wallet.QUICK_TOPUP_INR),
            "min_inr": wallet.MIN_TOPUP_PAISE // 100, "max_inr": wallet.MAX_TOPUP_PAISE // 100,
            "entries": [entry.public() for entry in wallet.entries(email, limit=25)]}


@router.post("/wallet/topup")
def wallet_topup_start(body: TopupRequest, request: Request) -> dict:
    """Start a recharge. Returns what Checkout needs; the balance moves only on the verified webhook."""
    from app.payments import wallet, wallet_topup

    if not razorpay.configured():
        raise _not_configured()
    email = accounts.session_email(request)
    if not email:
        raise _error(401, "sign_in_required", "Please sign in to add money to your wallet.")
    _limit(f"topup:uid:{email}", ORDERS_PER_HOUR_PER_USER)
    try:
        started = wallet_topup.start(email, int(body.amount_inr) * 100)
    except wallet.WalletError as exc:
        raise _error(422, "amount_not_allowed", str(exc)) from exc
    except razorpay.RazorpayError as exc:
        log.error("could not create a Razorpay order for a wallet recharge: %s", exc)
        raise _error(503, "payment_service_unavailable", exc.public_message) from exc
    return {"order_id": started["razorpay_order_id"], "amount": started["amount_paise"],
            "currency": "INR", "key_id": razorpay.key_id(), "merchant": site.SITE_NAME,
            "description": f"Wallet recharge Rs {started['amount_paise'] // 100}"}


@router.post("/order/rating", status_code=200)
def rate_order(body: RatingRequest) -> dict:
    """Records how a customer rated the report they just downloaded.

    THE TOKEN IS THE CREDENTIAL, the same one that authorises the download on that page - no login, on
    any device, which is the whole design of the order page. An unknown token is refused with the same
    404 as a wrong one so it cannot be used to find out which tokens exist.

    ONLY A PAID ORDER CAN BE RATED. An unpaid one has had nothing delivered, so a rating on it would be
    an opinion about a document nobody has - and the figure it would move is the only one here meant to
    say something about the product.

    Never a reason to fail the page: pay.js treats any error as "not recorded" and leaves the row alone.
    """
    from app.payments import ratings

    order = store.by_token(body.token)
    if order is None or order.get("status") != "paid":
        raise _error(404, "not_found", "No delivered order for that reference.")
    return {"ok": True, **ratings.record(order["id"], body.score, language=body.language)}


@router.get("/order/{razorpay_order_id}")
def order_status(razorpay_order_id: str, request: Request, response: Response,
                 token: str | None = Query(default=None, max_length=80)) -> dict:
    """Polled by the page after paying. Only the buyer (uid cookie) or the holder of the order token may look."""
    order = store.by_razorpay_id(razorpay_order_id)
    owner = order is not None and (
        (token and _same(token, order["token"]))
        or identity.user_id_from_request(request) == order["user_id"]
        # ...or the account, for an order placed while signed in (the token link keeps working either way)
        or (site.CHAT_LOGIN and (email := accounts.session_email(request))
            and accounts.account_id(email) == order["user_id"]))
    if not owner:
        raise _error(404, "order_not_found", "We could not find this order.")
    response.headers["Cache-Control"] = "private, no-store"
    return service.status(order, reveal_token=True)


@router.get("/invoice/{token}", response_class=HTMLResponse)
def tax_invoice(token: str) -> HTMLResponse:
    """The GST tax invoice for a paid order, as HTML (app/payments/invoice.py says why not a PDF).

    The order token is the credential, exactly as it is for the order page and the report download - the
    customer reaches this from /order/{token}, and it works on any device without a login the site does not
    have yet. Not the uid cookie: an invoice outlives a cookie by years, and the whole point of the token is
    that the purchase survives losing one.

    404, never 403, for a bad token, an unpaid order, or a paid order with no invoice (a sale from before GST
    was charged has no tax document). Distinguishing those in the response would let someone with a wrong
    token learn that a right one exists.
    """
    order = store.by_token(token) if 20 <= len(token) <= 80 else None
    document = invoice.render(order) if order else None
    if document is None:
        raise _error(404, "invoice_not_found", "We could not find an invoice for this order.")
    # Same headers as the order page it is linked from: this document names the buyer and what they bought.
    return HTMLResponse(document, headers={"Cache-Control": "private, no-store",
                                           "X-Robots-Tag": "noindex, nofollow", "Referrer-Policy": "no-referrer"})


def _document_pdf(document: str | None, kind: str, number: str) -> FileResponse:
    """One of the two frozen documents, as a PDF file. 404 when there is no document to print.

    A DOWNLOAD, not a page: `Content-Disposition: attachment` with an ASCII file name, because the thing a
    customer actually does with an invoice is forward it to somebody who files it. The HTML stays where it is
    and stays the source this prints - it is what the order page links to for reading, and its text can be
    copied, which the Devanagari in a Chromium PDF cannot (37e5e62). Both exist deliberately.

    The render is BOUNDED, like the free chart sheet: this runs Chromium for a document that was already
    served as HTML a moment ago, so it must never be the request that queues behind a book. When the bound
    runs out it is a 503 saying to try again, not a failed download - and the HTML link on the order page is
    still there, which is why that failure is survivable.
    """
    if document is None:
        raise _error(404, "document_not_found", "We could not find this document.")
    from app.pdf import PdfError
    from app.pdf.browser import PdfBusy
    from app.pdf.service import document_download_name, ensure_document_pdf, free_wait_seconds

    try:
        path = ensure_document_pdf(document, wait=free_wait_seconds())
    except PdfBusy as exc:
        raise _error(503, "pdf_busy", "The PDF could not be prepared just now - the server is printing "
                                     "something else. Please try again in a moment.") from exc
    except PdfError as exc:
        log.error("%s PDF render failed: %s", kind, exc)
        raise _error(503, "pdf_unavailable", "The PDF could not be prepared right now. Please try again "
                                             "in a minute.") from exc
    return FileResponse(path, media_type="application/pdf",
                        filename=document_download_name(kind, number),
                        headers={"Cache-Control": "private, no-store", "X-Robots-Tag": "noindex, nofollow",
                                 "Referrer-Policy": "no-referrer"})


@router.get("/invoice/{token}/pdf", response_class=FileResponse)
def tax_invoice_pdf(token: str) -> FileResponse:
    """The tax invoice as a PDF file. Same credential and the same 404 rules as the HTML above."""
    order = store.by_token(token) if 20 <= len(token) <= 80 else None
    document = invoice.render(order, for_print=True) if order else None
    return _document_pdf(document, "invoice", (order or {}).get("invoice_no") or "invoice")


@router.get("/credit-note/{token}/{refund_id}/pdf", response_class=FileResponse)
def credit_note_pdf(token: str, refund_id: str) -> FileResponse:
    """The credit note as a PDF file. Same credential and the same 404 rules as the HTML below."""
    order = store.by_token(token) if 20 <= len(token) <= 80 else None
    refund = store.get_refund(refund_id) if order else None
    if not (order and refund and refund["order_id"] == order["id"]):
        raise _error(404, "credit_note_not_found", "We could not find a credit note for this refund.")
    return _document_pdf(credit_note.render(order, refund, for_print=True), "credit-note",
                         refund.get("credit_no") or "credit-note")


@router.get("/credit-note/{token}/{refund_id}", response_class=HTMLResponse)
def credit_note_document(token: str, refund_id: str) -> HTMLResponse:
    """The GST credit note for one refund on a paid order, as HTML.

    The order token is the credential, exactly as for the invoice and the report download. The refund id is
    in the path because an order can have several refunds and therefore several notes; it is not a second
    credential - a wrong refund id on a right token is a 404, and a right refund id on a wrong token is the
    same 404, so neither can be used to learn that the other exists.
    """
    order = store.by_token(token) if 20 <= len(token) <= 80 else None
    refund = store.get_refund(refund_id) if order else None
    document = credit_note.render(order, refund) if order and refund and refund["order_id"] == order["id"] else None
    if document is None:
        raise _error(404, "credit_note_not_found", "We could not find a credit note for this refund.")
    return HTMLResponse(document, headers={"Cache-Control": "private, no-store",
                                           "X-Robots-Tag": "noindex, nofollow", "Referrer-Policy": "no-referrer"})


def _same(a: str, b: str) -> bool:
    import hmac

    return hmac.compare_digest(a.encode(), b.encode())
