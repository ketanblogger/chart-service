"""/admin/wallet - who holds a balance, what we owe them, and the levers for the thank-you credit.

WHAT WE OWE, NOT WHAT WE EARNED. The headline figure on this page is a LIABILITY: every rupee of
unspent balance is a service somebody has paid for and not yet received. A wallet total shown beside
sales figures reads like income, which is why it is labelled money owed and why the GST invoice
belongs to the moment the balance is spent rather than the moment it is topped up.

THIS PAGE WRITES OUTSIDE THIS PACKAGE'S TABLES, which app/admin/offers_web.py was the first to do and
argues at length. The exception is the same shape and kept just as narrow: the thank-you credit's
switch, amount and eligible products are commercial decisions the proprietor makes and re-makes, and
an environment variable would mean a deploy for each of them. A manual adjustment writes a ledger
entry, which is the one thing on this page that moves money - so it requires a reason, records who
made it, and can never push a balance below zero.
"""

from __future__ import annotations

from urllib.parse import parse_qs, quote

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app.admin import audit, auth
from app.payments import catalogue, wallet, wallet_settings

router = APIRouter(prefix="/admin/wallet")

PATH = "/admin/wallet"
NO_STORE = {"Cache-Control": "no-store", "X-Robots-Tag": "noindex, nofollow",
            "Referrer-Policy": "no-referrer"}


async def _posted(request: Request) -> dict[str, str]:
    raw = (await request.body()).decode("utf-8", "replace")
    return {key: values[-1] for key, values in parse_qs(raw, keep_blank_values=True).items()}


def _sellable_products() -> list[dict]:
    """For the eligible-products checkboxes, so the list cannot contain a product that is not sold."""
    chosen = wallet_settings.bonus_products()
    out = []
    for entry in catalogue.all_items():
        slug = entry.product
        if catalogue.sellable(slug) is None:
            continue          # a retired id still works for people who bought one; it cannot earn a credit
        out.append({"slug": slug, "name": catalogue.product_name(slug),
                    "price_inr": catalogue.price_inr(slug), "chosen": slug in chosen})
    # Any product named in the setting that is NOT in the catalogue is still shown, so a slug typed
    # for something that does not exist yet - Jeevanpath, today - is visible rather than silently
    # missing from a list the proprietor believes he set.
    known = {row["slug"] for row in out}
    for slug in sorted(chosen - known):
        out.append({"slug": slug, "name": f"{slug} (not in the catalogue yet)",
                    "price_inr": None, "chosen": True})
    return out


def _view(notice: str = "", problem: str = "", email: str = "") -> dict:
    settings = wallet_settings.all_settings()
    statement = []
    if email:
        statement = [entry.public() | {"kind_label": entry.kind} for entry in wallet.entries(email, 100)]
    return {
        "notice": notice, "problem": problem,
        "balances": wallet.balances(200),
        "owed_inr": wallet.total_liability_paise() / 100,
        "bonus_enabled": wallet_settings.bonus_enabled(),
        "bonus_inr": wallet_settings.bonus_paise() / 100,
        # The named products as stored, so a slug for something not in the catalogue is still visible
        # rather than silently dropped from a list the proprietor believes he set.
        "bonus_products": sorted(wallet_settings.bonus_products()),
        "products": _sellable_products(),
        "settings": settings,
        "looking_at": email, "statement": statement,
        "min_inr": wallet.MIN_TOPUP_PAISE // 100, "max_inr": wallet.MAX_TOPUP_PAISE // 100,
    }


def _render(request: Request, actor: str, view: dict, status: int = 200) -> HTMLResponse:
    """Through app/admin/routes._page, so this page gets the same nav, clock and transport warning."""
    from app.admin.routes import _page

    response = _page(request, actor, "wallet", "wallet.html", {"view": view, "path": PATH})
    response.status_code = status
    return response


@router.get("", response_class=HTMLResponse)
@router.get("/", response_class=HTMLResponse)
def wallet_page(request: Request) -> HTMLResponse:
    actor = auth.require_admin(request)
    return _render(request, actor, _view(notice=request.query_params.get("saved", "")[:300],
                                         email=(request.query_params.get("email") or "").strip()[:120]))


@router.post("/settings")
async def save_settings(request: Request):
    actor = auth.require_admin(request)
    posted = await _posted(request)
    try:
        amount = float((posted.get("bonus_inr") or "0").strip() or 0)
        if amount < 0:
            raise ValueError("the credit cannot be a negative number of rupees")
        if amount > 500:
            # NOT A LIMIT ON HIS JUDGEMENT, a guard against a typed zero too many: Rs 5000 per report
            # would be five times the price of the product it rewards.
            raise ValueError("a credit over Rs 500 per report looks like a typing mistake - "
                             "if it is deliberate, say so in the audit note and raise this limit")
        products = [p.strip() for p in (posted.get("bonus_products") or "").split(",") if p.strip()]
        enabled = (posted.get("bonus_enabled") or "").strip() in ("1", "on", "true", "yes")
        if enabled and not products:
            raise ValueError("switching the credit on with no eligible products would pay nothing - "
                             "name the products that earn it")
        wallet_settings.set(wallet_settings.BONUS_PAISE, str(int(round(amount * 100))))
        wallet_settings.set(wallet_settings.BONUS_PRODUCTS, ",".join(products))
        wallet_settings.set(wallet_settings.BONUS_ENABLED, "1" if enabled else "0")
    except (ValueError, TypeError, wallet_settings.UnknownSetting) as problem:
        return _render(request, actor, _view(problem=str(problem)), status=400)
    audit.record(actor, "wallet-bonus-settings", "thank-you credit",
                 detail=f"Rs {amount:g}, {'ON' if enabled else 'OFF'}, products: "
                        f"{', '.join(products) or 'none'}", request=request)
    state = "ON" if enabled else "OFF"
    note = (f"Thank-you credit {state}: Rs {amount:g} on {', '.join(products) or 'no products'}.")
    return RedirectResponse(f"{PATH}?saved={quote(note, safe='')}", status_code=303, headers=NO_STORE)


@router.post("/adjust")
async def adjust(request: Request):
    """Move somebody's balance by hand. The one action here that moves money."""
    actor = auth.require_admin(request)
    posted = await _posted(request)
    email = (posted.get("email") or "").strip()
    reason = (posted.get("reason") or "").strip()
    try:
        rupees = float((posted.get("amount_inr") or "").strip())
        if not email:
            raise ValueError("which account?")
        if not reason:
            # THE REASON IS NOT PAPERWORK. A credit nobody can explain is one the customer asking
            # about it next month gets no answer to, and it is also how an adjustment made in error
            # becomes indistinguishable from one made on purpose.
            raise ValueError("an adjustment needs a reason - it is what the customer is told, and "
                             "what tells you later why you did it")
        from app.payments import wallet_credits

        entry = wallet_credits.goodwill(email, int(round(rupees * 100)), reason, by=actor)
    except wallet.InsufficientBalance as problem:
        return _render(request, actor,
                       _view(problem=f"that would take more than the balance: {problem}", email=email),
                       status=400)
    except (ValueError, TypeError, wallet.WalletError) as problem:
        return _render(request, actor, _view(problem=str(problem), email=email), status=400)
    audit.record(actor, "wallet-adjust", email,
                 detail=f"Rs {rupees:+g}: {reason}"[:300], request=request)
    note = (f"Rs {rupees:+g} for {email}; balance is now "
            f"Rs {wallet.balance_paise(email) / 100:g}. Reason recorded: {reason}")
    return RedirectResponse(f"{PATH}?saved={quote(note, safe='')}&email={quote(email, safe='')}",
                            status_code=303, headers=NO_STORE)
