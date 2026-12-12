"""Sign in with an e-mail code, and the list of what this address has bought.

Four endpoints and two pages. There is no password to set, reset, leak or phish, and a session can do exactly
two things: spend credits the address already has, and read orders the address already placed. That is the
whole of the account, and it is why losing a session cookie is not a security event here - it can do nothing
a forwarded order e-mail could not.

THE FORM MUST NOT BECOME AN ORACLE. `request-code` answers the same for an address with twenty orders, an
address with none, and an address this site has never seen: anything else turns a public form into a way to
ask "is this person a customer of yours". The only answers that differ are the ones the person at the keyboard
caused themselves - a malformed address, a throwaway domain, or too many requests.
"""

import datetime as dt
import logging
from zoneinfo import ZoneInfo

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import BaseModel, Field

from app import mailer
from app.ai import chat_identity as identity
from app.ai import chat_store
from app.payments import catalogue
from app.payments import routes as payment_routes
from app.payments import store as payment_store
from app.rashifal import i18n as words
from app.web import accounts, google_auth, i18n, pages, site
from app.web.routes import page_context, respond

log = logging.getLogger("app.auth")
router = APIRouter()
IST = ZoneInfo("Asia/Kolkata")


class CodeRequest(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    name: str = Field(default="", max_length=60)
    language: str = Field(default="en", max_length=2)


class CodeVerify(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    code: str = Field(min_length=4, max_length=8)


@router.post("/api/auth/request-code")
def request_code(body: CodeRequest, request: Request) -> dict:
    ip_key = identity.ip_bucket(identity.client_ip(request))
    try:
        code = accounts.request_code(body.email, body.name, ip_key)
    except accounts.Rejected as rejected:
        raise HTTPException(status_code=400, detail={"reason": rejected.reason}) from None
    except accounts.RateLimited as limited:
        raise HTTPException(status_code=429, detail={"reason": "rate_limited",
                                                     "retry_after": limited.retry_after}) from None
    language = body.language if body.language in ("en", "hi", "mr") else "en"
    mailer.send_login_code(body.email, code, language, body.name)
    # The code is never returned to the browser. The journal records that one was sent, not what it was.
    log.info("sign-in code sent")
    # THE STEP BETWEEN WANTING AN ACCOUNT AND HAVING ONE. There is no sign-in PAGE on this site - the form
    # is inline on the page somebody is already reading - so "reached the login page" cannot be measured
    # and asking for a code is the real moment. The gap between this and a completed sign-up is the
    # e-mail round trip, which is exactly where people are lost.
    try:
        from app import analytics

        analytics.record_event("auth", "code-requested", lang=language, cost_inr=0.0)
    except Exception:  # noqa: BLE001 - counting never blocks a sign-in
        log.exception("code request not counted")
    return {"sent": True}


@router.post("/api/auth/verify-code")
def verify_code(body: CodeVerify, request: Request, response: Response) -> dict:
    ip_key = identity.ip_bucket(identity.client_ip(request))
    try:
        email = accounts.verify_code(body.email, body.code, ip_key)
    except accounts.RateLimited:
        raise HTTPException(status_code=429, detail={"reason": "too_many_accounts"}) from None
    if not email:
        raise HTTPException(status_code=400, detail={"reason": "bad_code"})

    # THE ADOPTION, and the only moment it can happen: the cookie that is about to stop being this person's
    # identity is still on the request. Anyone who bought a pack before sign-in was compulsory has their
    # balance on that cookie, and without this it becomes unreadable - paid credits lost, for customers who
    # already paid. Once per cookie, enforced in the store by a primary key rather than a check.
    # Whether this address has ever signed in before, read BEFORE the session is set: afterwards there is
    # no way to tell a new account from a returning one, and "sign-ups" is a different number from
    # "sign-ins".
    first_time = not chat_store.account_seen_before(accounts.account_id(email))
    cookie_user = identity.user_id_from_request(request)
    moved = chat_store.adopt_paid_balance(cookie_user, accounts.account_id(email)) if cookie_user else 0
    if moved:
        log.info("adopted %d paid message(s) from a pre-login cookie", moved)

    accounts.set_session(response, email)
    # A sign-in, and whether it was the first one for this address. No address is recorded - the account
    # id is already a hash - and nothing about the code is kept.
    try:
        from app import analytics

        # FIRST TOUCH, settled here and never again: the source of this visitor's first arrival today.
        # Written onto the account so a sale months from now can still be read against the channel that
        # brought them, rather than against whatever page they happened to buy from.
        source = analytics.source_of_visitor(
            request.client.host if request.client else "", request.headers.get("user-agent", ""))
        if first_time and source:
            accounts.set_source(email, source)
        analytics.record_event("auth", "sign-up" if first_time else "sign-in",
                               account_id=accounts.account_id(email),
                               is_admin=accounts.is_admin(email),
                               source=source or accounts.source_of(email))
    except Exception:  # noqa: BLE001 - counting never blocks a sign-in
        log.exception("sign-in not counted")
    return {"signed_in": True, "adopted": moved}


@router.post("/api/auth/google")
async def google_sign_in(request: Request, response: Response) -> dict:
    """Continue with Google. Grants exactly the session the e-mail code grants, for the same account.

    404 WHILE THE FLAG IS OFF, rather than 400 or 403: a route that answers is a feature that exists, and
    a half-configured sign-in is worse than none. Same reasoning as /muhurta while MUHURTA is off.

    The body is read BY HAND, after the flag, rather than through a Pydantic parameter. A declared model
    is validated before the endpoint runs, so a wrong-shaped request got a 422 while the feature was off -
    which tells anybody probing that the route is there and what it wants. Nothing is parsed until the
    feature is on.
    """
    if not site.GOOGLE_SIGNIN or not site.GOOGLE_CLIENT_ID:
        raise HTTPException(status_code=404, detail={"reason": "not_found"})

    try:
        payload = await request.json()
    except Exception:  # noqa: BLE001 - a body that is not JSON is simply a bad request
        raise HTTPException(status_code=400, detail={"reason": "bad_token"}) from None
    credential = (payload or {}).get("credential") if isinstance(payload, dict) else None
    if not isinstance(credential, str) or not 20 <= len(credential) <= 4000:
        raise HTTPException(status_code=400, detail={"reason": "bad_token"})

    email = google_auth.verify_id_token(credential, site.GOOGLE_CLIENT_ID)
    if not email:
        raise HTTPException(status_code=400, detail={"reason": "bad_token"})
    try:
        email = accounts.check(email)
    except accounts.Rejected as rejected:
        raise HTTPException(status_code=400, detail={"reason": rejected.reason}) from None

    # EVERYTHING BELOW IS THE E-MAIL PATH'S, deliberately. The adoption of a pre-login cookie, the
    # first-time read taken before the session is set, the source attribution and the event - a second
    # way in must not mean a second set of rules about what a sign-in does.
    first_time = not chat_store.account_seen_before(accounts.account_id(email))
    cookie_user = identity.user_id_from_request(request)
    moved = chat_store.adopt_paid_balance(cookie_user, accounts.account_id(email)) if cookie_user else 0
    if moved:
        log.info("adopted %d paid message(s) from a pre-login cookie", moved)

    accounts.ensure_account(email, name="")
    accounts.set_session(response, email)
    try:
        from app import analytics

        source = analytics.source_of_visitor(
            request.client.host if request.client else "", request.headers.get("user-agent", ""))
        if first_time and source:
            accounts.set_source(email, source)
        analytics.record_event("auth", "sign-up" if first_time else "sign-in",
                               account_id=accounts.account_id(email),
                               is_admin=accounts.is_admin(email),
                               source=source or accounts.source_of(email), detail="google")
    except Exception:  # noqa: BLE001 - counting never blocks a sign-in
        log.exception("google sign-in not counted")
    return {"signed_in": True, "adopted": moved}


@router.post("/api/auth/sign-out")
def sign_out(response: Response) -> dict:
    accounts.clear_session(response)
    return {"signed_out": True}


def _add_pages() -> None:
    for lang in i18n.LANGS:
        _add_login(lang)
        _add_orders(lang)
        _add_wallet(lang)


def _login_path(lang: str) -> str:
    return "/login" if lang == "en" else f"/{lang}/login"


def _orders_path(lang: str) -> str:
    return "/orders" if lang == "en" else f"/{lang}/orders"


def _wallet_path(lang: str) -> str:
    return "/wallet" if lang == "en" else f"/{lang}/wallet"


def _add_login(lang: str) -> None:
    def login_page(request: Request) -> HTMLResponse:
        if accounts.session_email(request):
            return RedirectResponse(_orders_path(lang), status_code=303)
        context = page_context(None, lang, path=_login_path(lang))
        context.update(auth=pages.auth_copy(lang), orders_path=_orders_path(lang),
                       chat_path=i18n.url_for("consultation", lang),
                       free_messages=pages.chat_offer()["free_messages"], robots="noindex, nofollow",
                       # Both must be true: a button with no client id behind it is a button that fails.
                       google_signin=bool(site.GOOGLE_SIGNIN and site.GOOGLE_CLIENT_ID),
                       google_client_id=site.GOOGLE_CLIENT_ID,
                       next_path=(request.query_params.get("next") or "")[:200])
        return respond(request, "login.html", context)

    router.add_api_route(_login_path(lang), login_page, methods=["GET"],
                         response_class=HTMLResponse, name=f"login_{lang}", include_in_schema=False)


def _add_orders(lang: str) -> None:
    def orders_page(request: Request) -> HTMLResponse:
        email = accounts.session_email(request)
        if not email:
            # ...and BACK to the orders page afterwards. A sign-in that lands the visitor on a different
            # page has made them navigate twice for something they already asked for.
            return RedirectResponse(f"{_login_path(lang)}?next={_orders_path(lang)}", status_code=303)
        context = page_context(None, lang, path=_orders_path(lang))
        # EVERY DISPLAY FIELD IS BUILT HERE, not reached for in the template.
        #
        # "My orders" was a 500 for every customer who actually had one. The order row's primary key is `id`
        # - there is no `order_id` - so `refunds_for(order["order_id"])` raised KeyError the moment the list
        # was not empty, and the template then reached for `product_label`, `created_label` and `amount_inr`,
        # none of which exist on an order either. An empty list exercises none of it, which is exactly what
        # the tests had: no orders in the database, so the loop never ran and the page always rendered.
        orders = []
        for order in payment_store.orders_for_email(email):
            refunds = payment_store.refunds_for(order["id"])
            item = catalogue.item(order["product"])
            orders.append({
                "token": order["token"],
                "product_label": item.name if item else order["product"],
                "created_label": words.format_date(
                    dt.datetime.fromtimestamp(order["created_at"], dt.timezone.utc)
                    .astimezone(IST).date().isoformat(), lang),
                "amount_inr": order["amount_paise"] // 100,
                "refunded_paise": order.get("refunded_paise") or 0,
                "paths": payment_routes.public_paths(order["token"]),
                "credit_notes": [payment_routes.credit_note_path(order["token"], refund["refund_id"])
                                 for refund in refunds if refund.get("credit_no")],
            })
        context.update(auth=pages.auth_copy(lang), email=email, orders=orders,
                       login_path=_login_path(lang), robots="noindex, nofollow")
        return respond(request, "orders.html", context)

    router.add_api_route(_orders_path(lang), orders_page, methods=["GET"],
                         response_class=HTMLResponse, name=f"orders_{lang}", include_in_schema=False)


def _add_wallet(lang: str) -> None:
    """The page a customer reaches their own balance on.

    THERE WAS NO SUCH PAGE. The ledger, the four top-up tiers, the gateway split and the admin screen
    all went live working, and the site said nothing about any of it: /wallet was a 404, no template
    mentioned the word, and the only way in was to POST JSON to /api/payments/wallet/topup by hand.

    EVERY DISPLAY FIELD IS BUILT HERE, not reached for in the template - the same rule the orders page
    learned the hard way, where `refunds_for(order["order_id"])` raised on the first customer who
    actually had an order because an empty list had exercised none of it. So the tests for this page
    run against a ledger with entries of every kind in it, not an empty one.
    """
    def wallet_page(request: Request) -> HTMLResponse:
        from app.payments import razorpay, wallet

        email = accounts.session_email(request)
        if not email:
            return RedirectResponse(f"{_login_path(lang)}?next={_wallet_path(lang)}", status_code=303)
        copy = pages.auth_copy(lang)
        context = page_context(None, lang, path=_wallet_path(lang))
        rows = []
        for entry in wallet.entries(email, limit=50):
            shown = entry.public()  # NEVER the raw row: `key` is the idempotency token.
            paise = shown["delta_paise"]
            rows.append({
                "label": copy.get(f"wallet_kind_{shown['kind']}", shown["kind"]),
                "amount_inr": abs(paise) // 100,
                "incoming": paise > 0,
                "note": shown["note"],
                "when": words.format_date(
                    dt.datetime.fromtimestamp(shown["at"], dt.timezone.utc)
                    .astimezone(IST).date().isoformat(), lang),
            })
        context.update(auth=copy, email=email, entries=rows,
                       balance_inr=wallet.balance_paise(email) // 100,
                       quick_amounts=list(wallet.QUICK_TOPUP_INR),
                       # A button with no gateway behind it is a button that fails: the API answers 503
                       # when Razorpay is not configured, so the page must not offer the amounts at all.
                       topup_available=razorpay.configured(),
                       orders_path=_orders_path(lang), login_path=_login_path(lang),
                       robots="noindex, nofollow")
        return respond(request, "wallet.html", context)

    router.add_api_route(_wallet_path(lang), wallet_page, methods=["GET"],
                         response_class=HTMLResponse, name=f"wallet_{lang}", include_in_schema=False)


_add_pages()
