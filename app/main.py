import logging

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app import hardening, logs
from app.admin import router as admin_router
from app.admin.offers_web import router as offers_router
from app.admin.tickets_web import router as tickets_router
from app.web.support import router as support_router
from app.admin.wallet_web import router as admin_wallet_router
from app.admin.work_report_web import router as work_report_router
from app.ai.chat_routes import router as consultation_router
from app.ai.routes import router as report_router
from app.ai.entitlement import warn_if_unlocked_in_production
from app.api import router as api_router
from app.blog import admin_router as blog_admin_router
from app.mantra.admin import router as mantra_admin_router
from app.blog import api_router as blog_api_router
from app.blog import pages_router as blog_router
from app.web.rashi_english import router as rashi_english_router
from app.web.sade_sati_pages import router as sade_sati_router
from app.web.festival_pages import router as festival_router
from app.web.indexnow import router as indexnow_router
from app.payments import service as payments_service
from app.payments.routes import router as payments_router
from app.pdf.routes import router as pdf_router
from app.rashifal import scheduler as rashifal_scheduler
from app.web import STATIC_DIR
from app.web import router as web_router
from app.web.rashifal import router as rashifal_router
from app.web.seo import router as seo_router

logs.configure()  # before anything else logs: see app/logs.py - without this every log.info() is dropped
_docs = not hardening.is_production()  # no Swagger UI on the public site (it also needs a CDN the CSP forbids)
app = FastAPI(title="AI Astrology Platform", docs_url="/docs" if _docs else None, redoc_url=None,
              openapi_url="/openapi.json" if _docs else None)
app.include_router(api_router)
app.include_router(report_router)
app.include_router(consultation_router)
app.include_router(rashi_english_router)
app.include_router(sade_sati_router)
app.include_router(festival_router)
app.include_router(indexnow_router)
app.include_router(pdf_router)
app.include_router(payments_router)
app.include_router(admin_router)  # /admin: basic auth, noindex, not in the sitemap (app/admin)
# The blog (app/blog). THE PUBLISHING API AND THE ADMIN PAGE GO IN HERE, BESIDE THEIR NEIGHBOURS; the
# public /blog pages go in below, before the web router, because that router owns the language trees and
# a late /blog route would be shadowed by them - the same reason the sign-in and the muhurta pages sit
# where they do.
app.include_router(blog_api_router)    # /api/blog: token auth, posts arrive as DRAFTS
app.include_router(offers_router)
app.include_router(tickets_router)
app.include_router(support_router)       # /admin/offers: start, re-price and end a named offer
app.include_router(admin_wallet_router) # /admin/wallet: balances, what we owe, manual adjust, credit settings
app.include_router(work_report_router)  # /admin/work-report: both teams, and the decisions box
app.include_router(blog_admin_router)  # /admin/blog: preview a draft and publish it
app.include_router(mantra_admin_router)  # /admin/mantra: what is live, what is next, what is stuck
warn_if_unlocked_in_production()
app.router.on_startup.append(payments_service.resume_unfinished)  # paid orders interrupted by a restart


log = logging.getLogger(__name__)


async def _seed_offers() -> None:
    """THE ANNOUNCED PRICE HAS TO BE IN THE DATABASE OR THE SHOP SELLS AT LIST. The launch offer is
    what the proprietor announced (Rs 99 and Rs 299); the list prices behind it are Rs 299 and
    Rs 599. Nothing was calling the seeder, so a fresh or restored database would have quietly sold
    at list - consistently on the page and at checkout, so nothing would have looked broken, which is
    why this is wired at startup rather than left to the deploy. It runs once per named offer and
    never overwrites a price somebody chose."""
    from app.payments import offers

    try:
        written = offers.seed_launch_offer()
    except Exception:  # a shop that cannot seed an offer must still open
        log.exception("seeding the launch offer failed")
        return
    if written:
        log.info("launch offer seeded for %d products", written)


app.router.on_startup.append(_seed_offers)
app.router.on_startup.append(rashifal_scheduler.start_if_enabled)  # no-op unless RASHIFAL_SCHEDULER=1
app.router.on_shutdown.append(rashifal_scheduler.stop)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


# Three files browsers and phones fetch from the ROOT whatever the <head> says, so a /static/ URL alone is
# not enough: a bare /favicon.ico request is made by every browser before it has parsed any markup, iOS asks
# for /apple-touch-icon.png when a page has no apple-touch link, and the manifest is conventionally at the
# root so its scope covers the whole site. They are the same bytes the /static/ mount serves.
_ROOT_FILES = {
    "/favicon.ico": ("icons/favicon.ico", "image/x-icon"),
    "/apple-touch-icon.png": ("icons/apple-touch-icon-180.png", "image/png"),
    "/site.webmanifest": ("site.webmanifest", "application/manifest+json"),
}


def _root_file(path: str):
    name, media = _ROOT_FILES[path]
    return FileResponse(STATIC_DIR / name, media_type=media,
                        headers={"Cache-Control": "public, max-age=86400"})


for _path in _ROOT_FILES:
    app.add_api_route(_path, (lambda p=_path: (lambda: _root_file(p)))(), include_in_schema=False)


# Sign-in and "My orders", BEFORE the web router: the web router owns the catch-all language trees, so a
# late /login would be shadowed by them.
from app.web.auth_routes import router as auth_router
app.include_router(auth_router)
# The muhurta pages, for the same reason and in the same place: they live outside the URL registry, so the
# web router's language trees would otherwise swallow them. With MUHURTA off the module registers no page
# routes at all and only the search endpoint exists, which refuses every unknown purpose anyway.
from app.web.muhurta_routes import router as muhurta_router
app.include_router(muhurta_router)

# /links and the Varsh Darpan holding page. Both are standalone, noindex and outside the URL registry;
# see app/web/links_page.py for why a bio link is not an SEO page.
from app.web.links_page import router as links_router
app.include_router(links_router)
from app.web.ad_tags import router as ad_consent_router
from app.web.varsh_darpan import router as varsh_darpan_router
app.include_router(ad_consent_router)
app.include_router(varsh_darpan_router)
app.include_router(blog_router)   # /blog, /blog/<slug>, /blog/media/<id>: English only (app/blog)
app.include_router(seo_router)
app.include_router(web_router)
app.include_router(rashifal_router)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
hardening.install(app)  # config check, security headers + CSP, gzip, static caching, /health/ready, 404/500 pages
