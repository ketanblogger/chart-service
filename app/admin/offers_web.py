"""/admin/offers - start, re-price and end the shop's named offers, without a deploy.

WHY THIS PAGE EXISTS. The proprietor's 5 December decision is to run offers back to back: "New Year
offer till 31 Jan 2027", then the next festival one, each with a real end date. If the only way to
change a price were a commit, every festival would need a candidate, a publish and a deploy - and
the predictable result is a "launch price" that never ends, because ending it is work. The price
list in app/payments/catalogue.py stays in version control; WHICH offer is running is his to set.

THE FIRST PAGE IN /admin THAT WRITES OUTSIDE THE ADMIN PACKAGE'S OWN TABLES, and the docstring of
app/admin/routes.py says that package is read-only - so this is a deliberate exception and it is kept
narrow: it writes `offers` and nothing else, it cannot touch an order, a customer or a price list,
and app/payments/offers.save is what validates every row (below list price, dates the right way
round, a product that exists). The admin page is a form over that function, not a second opinion
about what a valid offer is.

NO JAVASCRIPT AND NO MULTIPART, following app/admin/work_report_web.py: a plain urlencoded form
parsed with stdlib, because adding python-multipart to a live commercial site for one admin page is
the wrong trade. Every write is audited by actor, and every change is announced on the page in terms
of what a customer will now be charged - "Kundli Darshan: Rs 99 until 31 January 2027" - rather than
as a row count, because that is the sentence worth checking before closing the tab.
"""

from __future__ import annotations

import datetime as dt
from urllib.parse import parse_qs

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app.admin import audit, auth
from app.payments import catalogue, offers

router = APIRouter(prefix="/admin/offers")

PATH = "/admin/offers"
NO_STORE = {"Cache-Control": "no-store", "X-Robots-Tag": "noindex, nofollow",
            "Referrer-Policy": "no-referrer"}


async def _posted(request: Request) -> dict[str, str]:
    """The fields of a plain urlencoded form. See the module docstring for why it is parsed by hand."""
    raw = (await request.body()).decode("utf-8", "replace")
    return {key: values[-1] for key, values in parse_qs(raw, keep_blank_values=True).items()}


def _sellable_products() -> list[dict]:
    """Everything that has a list price, with what it charges today. The page offers these and
    nothing else, so an offer cannot be written against a product id that does not exist."""
    rows = []
    live = offers.live()
    for entry in catalogue.all_items():
        listed = catalogue.list_price_inr(entry.product)
        if listed is None:
            continue
        offer = live.get(entry.product)
        rows.append({"product": entry.product, "name": catalogue.product_name(entry.product),
                     "list_price_inr": listed, "price_inr": entry.price_inr,
                     "offer_name": offer.name if offer else "",
                     "offer_ends": offer.ends.isoformat() if offer else "",
                     "on_offer": bool(offer)})
    return rows


def _view(notice: str = "", problem: str = "") -> dict:
    ending = offers.ending_within(14)
    return {
        "products": _sellable_products(),
        "rows": offers.all_rows(),
        "today": offers.live(),
        "notice": notice,
        "problem": problem,
        # WHAT HAPPENS WHEN THIS ENDS, stated on the page. When the launch offer runs out, Kundli
        # Darshan goes from Rs 99 to Rs 299 - correctly, because that is what the list price means -
        # but it happens at midnight from a date typed weeks earlier.
        "ending_soon": [{"name": offer.name, "product": offer.product,
                         "name_text": catalogue.product_name(offer.product),
                         "ends": offer.ends.isoformat(),
                         "then_inr": catalogue.list_price_inr(offer.product)} for offer in ending],
    }


def _render(request: Request, actor: str, view: dict, status: int = 200) -> HTMLResponse:
    """Through app/admin/routes._page, not a second renderer. The admin base template needs the nav,
    the actor, the IST clock and the insecure-transport warning; building a parallel context here is
    how one admin page ends up without the warning that the others have."""
    from app.admin.routes import _page

    response = _page(request, actor, "offers", "offers.html", {"view": view, "path": PATH})
    response.status_code = status
    return response


@router.get("", response_class=HTMLResponse)
@router.get("/", response_class=HTMLResponse)
def offers_page(request: Request) -> HTMLResponse:
    actor = auth.require_admin(request)
    # The notice survives the redirect-after-post in the query string rather than in a flash cookie:
    # this page sets no cookies, and the sentence it carries is about prices, not about the viewer.
    return _render(request, actor, _view(notice=request.query_params.get("saved", "")[:300]))


@router.post("/save")
async def save(request: Request):
    actor = auth.require_admin(request)
    posted = await _posted(request)
    try:
        name = (posted.get("name") or "").strip()
        product = (posted.get("product") or "").strip()
        price = int((posted.get("price_inr") or "").strip())
        starts = dt.date.fromisoformat((posted.get("starts") or "").strip())
        ends = dt.date.fromisoformat((posted.get("ends") or "").strip())
        if not name:
            raise ValueError("an offer needs a name - it is printed on the page beside the price")
        offers.save(name, product, price, starts, ends)
    except (ValueError, TypeError) as problem:
        # THE FORM COMES BACK WITH THE REASON, not a 400. The reasons are the honest ones -
        # "an offer of Rs 299 is not below the Rs 299 list price" - and they are what should be read.
        return _render(request, actor, _view(problem=str(problem)), status=400)
    # subject = what was changed, detail = what it was changed TO, and the request so the row gets
    # an ip_key like every other audited action. The third positional argument is `subject`, which is
    # where my first version put the whole sentence - leaving `detail` empty on a row whose entire
    # purpose is to record what a price became.
    audit.record(actor, "offer-save", product,
                 detail=f"Rs {price} as '{name}', {starts} to {ends}", request=request)
    charged = catalogue.price_inr(product)
    note = (f"{catalogue.product_name(product)}: Rs {charged} today"
            f" (list Rs {catalogue.list_price_inr(product)}); {name} runs {starts} to {ends}.")
    return RedirectResponse(f"{PATH}?saved={_quote(note)}", status_code=303, headers=NO_STORE)


@router.post("/delete")
async def delete(request: Request):
    actor = auth.require_admin(request)
    posted = await _posted(request)
    name = (posted.get("name") or "").strip()
    product = (posted.get("product") or "").strip()
    offers.delete(name, product)
    audit.record(actor, "offer-delete", product,
                 detail=f"ended '{name}'; now Rs {catalogue.price_inr(product)}", request=request)
    # ENDING AN OFFER IS A PRICE RISE, so the notice says what the customer now pays rather than
    # "deleted". It stays ended across a restart: app/payments/offers.py keeps a seed marker.
    note = (f"{catalogue.product_name(product)} now costs Rs {catalogue.price_inr(product)}"
            f" - {name} no longer applies.")
    return RedirectResponse(f"{PATH}?saved={_quote(note)}", status_code=303, headers=NO_STORE)


def _quote(text: str) -> str:
    from urllib.parse import quote

    return quote(text, safe="")
