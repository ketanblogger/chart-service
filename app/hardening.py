"""Production hardening (Phase 8): security headers + CSP, gzip, static caching, config check, readiness, error pages.

`install(app)` is called once from app/main.py. Everything is env-driven:

| Env var | Default | Meaning |
|---|---|---|
| `APP_ENV` | `development` | `production` turns the config check from warnings into a refusal to start, and hides /docs |
| `CSP_MODE` | `enforce` | `enforce` / `report-only` / `off`. If the real Razorpay popup is ever blocked, switch to `report-only`, read the browser console, extend `_CSP`, switch back |
| `TRUST_PROXY` | `0` | `1` behind your own reverse proxy: client IP for rate limits comes from X-Forwarded-For (app/ai/chat_identity.py) |

The site has no inline scripts and loads exactly one third-party script (Razorpay's checkout.js, on the Pay click),
so the policy can be strict: scripts only from self + checkout.razorpay.com. Razorpay's popup is an iframe served
from api.razorpay.com / checkout.razorpay.com that talks to *.razorpay.com; `style-src 'unsafe-inline'` is needed for
the width of the guna-milan meter (a style attribute written by render.js) and for checkout.js's injected styles.
scripts/browser_check_payments.py runs the whole purchase flow with this CSP enforced and fails on any violation.
"""

import logging
import os
import time
from pathlib import Path
from urllib.parse import urlparse

from fastapi import FastAPI, Request
from fastapi.exception_handlers import http_exception_handler
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.gzip import GZipMiddleware

log = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parents[1]

# Third parties, and only these: Razorpay for checkout, Google Analytics for measurement. GA sends its hits
# with fetch/beacon to *.google-analytics.com (region1.* included) and falls back to an image, so it needs
# connect-src and img-src as well as the script host - a script-src line alone silently drops every pageview.
_CSP = "; ".join([
    "default-src 'self'",
    "script-src 'self' https://checkout.razorpay.com https://www.googletagmanager.com",
    "style-src 'self' 'unsafe-inline'",
    "img-src 'self' data: https://*.razorpay.com https://*.google-analytics.com https://*.googletagmanager.com",
    "font-src 'self' data:",
    "connect-src 'self' https://api.razorpay.com https://lumberjack.razorpay.com https://*.razorpay.com"
    " https://*.google-analytics.com https://*.analytics.google.com https://*.googletagmanager.com",
    "frame-src https://api.razorpay.com https://checkout.razorpay.com https://*.razorpay.com",
    "form-action 'self' https://api.razorpay.com",
    "frame-ancestors 'none'",
    "base-uri 'self'",
    "object-src 'none'",
])


def _csp() -> str:
    """The policy, widened for Google's sign-in ONLY while that sign-in is switched on.

    A policy is a list of what is allowed to run, so adding Google's script host unconditionally would
    widen it on every page for a feature that is off - and a flag whose rollback leaves the exceptions
    behind is not really a rollback. Turning GOOGLE_SIGNIN off narrows the policy again at the next
    restart, exactly as it widens it.
    """
    from app.web import ad_tags, site

    # THE ADVERTISING HOSTS WIDEN IT THE SAME WAY AND ON THE SAME ARGUMENT, and come back out when
    # the identifiers do. There is nothing to add until the proprietor supplies a Pixel or an Ads
    # identifier, so this is the empty dict on today's site and the policy is unchanged by it.
    widen: dict[str, list[str]] = {k: list(v) for k, v in ad_tags.csp_additions().items()}
    if site.GOOGLE_SIGNIN:
        widen.setdefault("script-src", []).extend(
            ["https://accounts.google.com", "https://apis.google.com"])
        widen.setdefault("frame-src", []).append("https://accounts.google.com")
        widen.setdefault("connect-src", []).append("https://accounts.google.com")
    if not widen:
        return _CSP
    parts = []
    for directive in _CSP.split("; "):
        name = directive.split(" ", 1)[0]
        extra = widen.get(name)
        if extra:
            directive += " " + " ".join(dict.fromkeys(extra))
        parts.append(directive)
    return "; ".join(parts)
_DOCS_PATHS = ("/docs", "/redoc", "/openapi.json")  # Swagger UI loads from a CDN; development only
STATIC_IMMUTABLE = "public, max-age=31536000, immutable"  # URLs carry ?v=<hash of all static files>
STATIC_SHORT = "public, max-age=3600"


def is_production() -> bool:
    return os.getenv("APP_ENV", "development").strip().lower() == "production"


def _is_https() -> bool:
    return os.getenv("BASE_URL", "").strip().lower().startswith("https://")


def security_headers(path: str, has_version: bool) -> dict[str, str]:
    headers = {
        "X-Content-Type-Options": "nosniff",
        "Referrer-Policy": "strict-origin-when-cross-origin",
        "X-Frame-Options": "DENY",
        "Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=(self \"https://api.razorpay.com\" \"https://checkout.razorpay.com\")",
        "Cross-Origin-Opener-Policy": "same-origin-allow-popups",  # Razorpay may open a bank / UPI window
    }
    mode = os.getenv("CSP_MODE", "enforce").strip().lower()
    if mode != "off" and not path.startswith(_DOCS_PATHS):
        headers["Content-Security-Policy-Report-Only" if mode == "report-only" else "Content-Security-Policy"] = _csp()
    if _is_https():
        headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    if path.startswith("/static/"):
        headers["Cache-Control"] = STATIC_IMMUTABLE if has_version else STATIC_SHORT
    return headers


# ---- configuration check ---------------------------------------------------------------------------


def config_problems() -> tuple[list[str], list[str]]:
    """(fatal, warnings) for running as a public site. Pure: reads the environment and the filesystem only."""
    from app.web import site

    fatal, warnings = [], []
    base = os.getenv("BASE_URL", "").strip()
    host = (urlparse(base).hostname or "").lower()
    if not os.getenv("SESSION_SECRET", "").strip():
        fatal.append("SESSION_SECRET is not set (it signs the uid cookie that carries paid balances and purchases)")
    elif len(os.getenv("SESSION_SECRET", "").strip()) < 32:
        warnings.append("SESSION_SECRET is shorter than 32 characters")
    if not base.lower().startswith("https://") or host in ("localhost", "127.0.0.1", ""):
        fatal.append(f"BASE_URL must be the public https:// origin (it is {base or 'not set'!r}): canonicals, sitemap and Secure cookies depend on it")
    if os.getenv("REPORTS_UNLOCKED", "0").strip() == "1":
        fatal.append("REPORTS_UNLOCKED=1 gives every paid report away and lets any visitor spend AI credits")
    # A WARNING, not fatal, and the distinction is the point: with no password /admin answers 401 to
    # everyone, so the failure is CLOSED and nothing is exposed. What it costs is a deploy where the owner
    # cannot open his own dashboard and has no idea why, which is exactly what a startup warning is for.
    # GST_INCLUSIVE, if set at all, must agree with what app/payments/catalogue.py's prices MEAN. They are
    # tax-inclusive totals, so a "no" here charges 18% on top of a price that already contains it and ₹59
    # becomes ₹69.62. FATAL rather than a warning, and the reason is that nothing looks broken while it
    # happens: the panel, the Pay button and Razorpay all agree with each other on the wrong number, so the
    # payments browser check passes in that mode - internal agreement is the only thing it can see. The two
    # likelier mistakes are already covered in app/payments/gst.py (an omitted variable takes the inclusive
    # default; an unrecognised one is refused by name); this covers the remaining case, a production .env
    # that says 0 outright - from a copy of an older example, or a rollback of the commit that set it.
    try:
        from app.payments import gst as _gst
        if os.getenv("GST_INCLUSIVE", "").strip() and not _gst.get_settings().inclusive:
            fatal.append("GST_INCLUSIVE is set to a no, but the catalogue's prices are tax-inclusive totals: "
                         "every product would be charged 18% above its listed price")
    except ValueError as exc:
        # `get_settings()` raises on a value that is neither a yes nor a no. Without this the typo would
        # surface as an exception on a customer's first buy click instead of as a refusal to start.
        fatal.append(str(exc))

    if not os.getenv("ADMIN_PASSWORD", "").strip():
        warnings.append("ADMIN_PASSWORD is not set: /admin answers 401 to everyone, including you")
    elif len(os.getenv("ADMIN_PASSWORD", "").strip()) < 20:
        warnings.append("ADMIN_PASSWORD is shorter than 20 characters; /admin is reachable from the internet")
    var = ROOT / "var"
    try:
        var.mkdir(exist_ok=True)
        probe = var / f".write-test-{os.getpid()}"
        probe.write_text("ok")
        probe.unlink()
    except OSError as exc:
        fatal.append(f"{var} is not writable ({exc}): orders, reports and PDFs live there")

    key = os.getenv("RAZORPAY_KEY_ID", "").strip()
    if not key or not os.getenv("RAZORPAY_KEY_SECRET", "").strip():
        warnings.append("Razorpay keys are not set: buy buttons show 'launching soon'")
    else:
        if key.startswith("rzp_test_"):
            warnings.append("RAZORPAY_KEY_ID is a TEST key: real customers cannot pay")
        if not os.getenv("RAZORPAY_WEBHOOK_SECRET", "").strip():
            warnings.append("RAZORPAY_WEBHOOK_SECRET is not set: a customer who closes the tab after paying is only fulfilled by reconcile")
    if not (os.getenv("ANTHROPIC_API_KEY", "").strip() or os.getenv("ANTHROPIC_AUTH_TOKEN", "").strip()):
        warnings.append("ANTHROPIC_API_KEY is not set: paid reports, the consultation and rashifal refresh cannot run")
    # The order-link e-mail is the customer's only route back to a purchase they closed the tab on, so a
    # production box that cannot send is worth saying out loud rather than discovering from a support mail.
    from app import mailer

    warnings.extend(mailer.problems())
    if os.getenv("TRUST_PROXY", "0").strip() != "1":
        warnings.append("TRUST_PROXY is not 1: behind nginx every visitor shares one rate-limit bucket (127.0.0.1)")
    if os.getenv("CSP_MODE", "enforce").strip().lower() != "enforce":
        warnings.append(f"CSP_MODE={os.getenv('CSP_MODE')}: the Content-Security-Policy is not enforced")
    fatal_ram, warn_ram = _pdf_memory_problem()
    fatal.extend(fatal_ram)
    warnings.extend(warn_ram)
    # AGPL section 13: while the site links pyswisseph under the AGPL it must offer its source to the people
    # using it. A source offer pointing at "[PUBLIC SOURCE REPOSITORY URL]" is not an offer, so this is the one
    # placeholder that stops production rather than warning about it (LICENSE explains the position).
    if "[" in site.SOURCE_URL:
        fatal.append("SOURCE_URL is still a placeholder: while this ships under the AGPL, /about must offer the "
                     "real public repository (see LICENSE). Set SOURCE_URL to that URL")
    elif not site.SOURCE_URL.lower().startswith(("https://", "http://")):
        warnings.append(f"SOURCE_URL is not a URL ({site.SOURCE_URL!r}): /about offers the source at that address")
    remaining = [name for name in site.placeholders_left() if name != "SOURCE_URL"]
    if remaining:
        warnings.append("business details still hold placeholders on the policy pages: " + ", ".join(remaining))
    pending = catalogue_pending()
    if pending:
        warnings.append("priced but not generatable yet, so not for sale: " + ", ".join(pending)
                        + " (app/payments/catalogue.py has a price; app/ai/products.py has no product)")
    return fatal, warnings


def catalogue_pending() -> list[str]:
    """Products the price list names but `app/ai` cannot generate yet (a new report lands price-first)."""
    try:
        from app.payments.catalogue import pending_products

        return pending_products()
    except Exception:  # noqa: BLE001 - a config check must never be the thing that breaks
        return []


PDF_RENDER_MB = 450   # measured peak of one 30-60 page book: ~400 MB, rounded up
APP_BASELINE_MB = 600  # the app itself, SQLite, nginx and room for the OS


def total_ram_mb() -> int | None:
    """Physical RAM of this box, or None where we cannot tell (non-Linux)."""
    try:
        for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
            if line.startswith("MemTotal:"):
                return int(line.split()[1]) // 1024
    except (OSError, ValueError, IndexError):
        return None
    return None


def _pdf_memory_problem() -> tuple[list[str], list[str]]:
    """Printing the Kundali book is the most memory-hungry thing the server does. The concurrency limit is
    machine-wide (app/pdf/browser.py takes a file lock, so uvicorn workers share it), which is what makes
    this arithmetic true rather than per-process wishful thinking."""
    from app.pdf.browser import max_concurrent

    ram, slots = total_ram_mb(), max_concurrent()
    need = APP_BASELINE_MB + PDF_RENDER_MB * slots
    if ram is None or ram >= need:
        return [], []
    message = (f"this box has {ram} MB RAM; printing {slots} Kundali book(s) at once needs about {need} MB "
               f"(~{PDF_RENDER_MB} MB per render plus the app). Lower PDF_MAX_CONCURRENT, or give it more RAM "
               f"or swap - see deploy/README-DEPLOY.md")
    return ([message], []) if slots > 1 else ([], [message])


def check_config() -> None:
    """Development: log what would be wrong in production, quietly. Production: warnings are logged, anything fatal
    is logged CRITICAL and the process refuses to start (systemd then shows the unit as failed with the reason)."""
    fatal, warnings = config_problems()
    if not is_production():
        if fatal or warnings:
            log.info("APP_ENV is not 'production'; %d setting(s) would need attention before going live "
                     "(python -m app.hardening lists them)", len(fatal) + len(warnings))
        return
    for message in warnings:
        log.warning("config: %s", message)
    for message in fatal:
        log.critical("config: %s", message)
    if fatal:
        raise RuntimeError("refusing to start with APP_ENV=production: " + "; ".join(fatal))


# ---- readiness -------------------------------------------------------------------------------------

_chromium_cache: dict = {"at": 0.0, "result": None}
CHROMIUM_CACHE_SECONDS = 600


def readiness(check_chromium: bool = False) -> dict:
    """Deep health: database, Swiss Ephemeris data files (and a real calculation), bundled fonts, writable var/.
    `check_chromium` also launches headless Chromium (about 1.5 s; the result is cached for 10 minutes)."""
    import datetime as dt

    checks: dict[str, dict] = {}

    def run(name, function):
        try:
            checks[name] = {"ok": True, "detail": function()}
        except Exception as exc:  # noqa: BLE001 - a health check reports, it never raises
            checks[name] = {"ok": False, "detail": f"{type(exc).__name__}: {exc}"[:200]}

    def database():
        from app import db

        with db.transaction(write=False) as conn:
            conn.execute("SELECT 1").fetchone()
        return "sqlite ok"

    def ephemeris():
        from app import engine

        files = sorted(path.name for path in (ROOT / "app" / "engine" / "ephe").glob("*.se1"))
        if not files:
            raise RuntimeError("no .se1 files in app/engine/ephe")
        # app/engine/reference.py owns the expectation: a published chart, checked on the Sun's sign, the
        # Moon's sign and the nakshatra. Deliberately NOT the lagna - that chart's ascendant is disputed
        # between sources by a few minutes of birth time, and a probe must not be hostage to that.
        ok, detail = engine.self_check()
        if not ok:
            raise RuntimeError(detail)
        return f"{len(files)} data files, {detail}"

    def fonts():
        from app.pdf.render import FONTS_DIR

        names = sorted(path.name for path in FONTS_DIR.glob("*.ttf"))
        if len(names) < 4:
            raise RuntimeError(f"expected 4 bundled fonts, found {names}")
        return f"{len(names)} bundled fonts"

    def storage():
        probe = ROOT / "var" / f".ready-{os.getpid()}"
        probe.parent.mkdir(exist_ok=True)
        probe.write_text("ok")
        probe.unlink()
        return "var/ writable"

    def chromium():
        from app.pdf.browser import chromium_available

        now = time.time()
        if _chromium_cache["result"] is None or now - _chromium_cache["at"] > CHROMIUM_CACHE_SECONDS:
            _chromium_cache.update(at=now, result=chromium_available())
        ok, reason = _chromium_cache["result"]
        if not ok:
            raise RuntimeError(reason)
        return "headless Chromium renders a PDF"

    for name, function in (("database", database), ("ephemeris", ephemeris), ("fonts", fonts), ("storage", storage)):
        run(name, function)
    if check_chromium:
        run("chromium", chromium)
    return {"status": "ok" if all(item["ok"] for item in checks.values()) else "fail", "checks": checks}


# ---- error pages -----------------------------------------------------------------------------------

_ERROR_TEXT = {
    404: ("Page not found", "The page you are looking for does not exist or has moved. The free tools are all still here."),
    500: ("Something went wrong", "An unexpected error happened on our side. Please try again in a minute."),
}


def _wants_html(request: Request) -> bool:
    path = request.url.path
    return request.method in ("GET", "HEAD") and not path.startswith(("/api/", "/static/", "/health"))


def _error_page(request: Request, status: int):
    from app.web.routes import _context, templates

    heading, text = _ERROR_TEXT[status]
    context = _context(request.url.path)
    context.update(heading=heading, text=text)
    # The error page follows the site's design like every other page. It does NOT go through
    # routes.respond(), so the choice is made here - and it is made from the same setting, so a rollback
    # takes the 404 page back with everything else rather than leaving one page in the new design.
    from app.web import site as site_settings

    template = "error_v2.html" if site_settings.DESIGN_V2 else "error.html"
    response = templates.TemplateResponse(request, template, context, status_code=status)
    response.headers["X-Robots-Tag"] = "noindex"
    response.headers["Cache-Control"] = "no-store"
    return response


def _language_of(path: str) -> str:
    """Which tree a path is in, from the path itself - the page has already been rendered by now."""
    head = (path or "/").strip("/").split("/")[0]
    return head if head in ("hi", "mr") else "en"


def install(app: FastAPI) -> None:
    check_config()
    app.add_middleware(GZipMiddleware, minimum_size=1024)

    @app.middleware("http")
    async def _count_the_page_view(request: Request, call_next):
        """A page view, counted here so that EVERY router is included rather than the two that remember.

        Only successful HTML page loads, never assets or API calls - see `analytics.is_page`. Nothing
        about the reader is kept: the IP and user agent are hashed together with a salt derived from the
        day and then discarded, which is what makes a daily unique-visitor count possible without an
        identifier. Counting never fails a request; `record_visit` swallows its own errors.
        """
        response = await call_next(request)
        try:
            from app import analytics
            from app.web import accounts

            if response.status_code == 200 and analytics.is_page(request.url.path) \
                    and "text/html" in (response.headers.get("content-type") or ""):
                email = accounts.session_email(request)
                analytics.record_visit(
                    ip=(request.client.host if request.client else ""),
                    user_agent=request.headers.get("user-agent", ""),
                    path=request.url.path,
                    lang=_language_of(request.url.path),
                    is_admin=accounts.is_admin(email),
                    # The referrer and the query are read to work out WHERE this arrival came from and
                    # then thrown away: what is stored is one word from a fixed list and, if the link
                    # carried one, a campaign tag. Neither the URL nor the query is kept.
                    referer=request.headers.get("referer", ""),
                    query=str(request.url.query or ""),
                    host_header=request.headers.get("host", ""))
                # WHERE THIS VISIT STARTED, remembered so the steps BELOW the top of the funnel can be
                # attributed to it. Without this, "8,626 visitors and 4 orders" can never be split: the
                # events table carries a hashed account id and the orders table carries nothing about
                # arrival, so every lower step is one undifferentiated number.
                #
                # It stores ONE WORD from a fixed list of six - rashifal, kundli, matching, panchang,
                # chat, other - and nothing else. Not the path, not a referrer, not an id: a word that
                # says which kind of page somebody came in on. Set once per browser and never rewritten,
                # because the question is where the journey STARTED.
                if not request.cookies.get(analytics.ENTRY_COOKIE):
                    response.set_cookie(analytics.ENTRY_COOKIE,
                                        analytics.entry_kind(request.url.path),
                                        max_age=90 * 24 * 3600, httponly=True, samesite="lax")
        except Exception:  # noqa: BLE001 - never let counting break a page
            log.exception("page view not counted")
        return response

    @app.middleware("http")
    async def _headers(request: Request, call_next):
        response = await call_next(request)
        for name, value in security_headers(request.url.path, "v" in request.query_params).items():
            if name == "Cache-Control" and response.status_code != 200:
                continue
            if name == "Referrer-Policy" and "referrer-policy" in response.headers:
                continue  # /order/{token} sets the stricter no-referrer itself
            # A ROUTE MAY RELAX FRAMING FOR ITSELF, AND ONLY UNDER /admin/. The admin blog preview
            # embeds the real public page in an iframe so that what an editor approves is the page
            # rather than an impression of it, and DENY made it render blank.
            #
            # Bounded to /admin/ deliberately: unlike the Referrer-Policy exception above, this one is
            # a LOOSENING, so "the route asked for it" is not a good enough reason on its own. Admin
            # routes are behind authentication and are never public, so the worst case is a page that
            # can be framed by this same site - which is what the preview is doing on purpose. No
            # public URL can opt out of DENY by any path through this function.
            if (name == "X-Frame-Options" and request.url.path.startswith("/admin/")
                    and "x-frame-options" in response.headers):
                continue
            # THE CSP IS STILL BUILT HERE, with one word swapped. A route that opted into same-origin
            # framing needs frame-ancestors to agree, and letting it send its own whole policy would
            # mean two copies of a long header that must otherwise stay identical - the second one
            # being the one that goes stale. So the route states its intent through X-Frame-Options
            # and this rewrites exactly the directive that has to follow.
            if name == "Content-Security-Policy" and request.url.path.startswith("/admin/"):
                # The page being framed says so with X-Frame-Options; frame-ancestors has to agree.
                if response.headers.get("x-frame-options") == "SAMEORIGIN":
                    value = value.replace("frame-ancestors 'none'", "frame-ancestors 'self'")
                # AND THE PAGE DOING THE FRAMING NEEDS frame-src. The admin blog preview embeds the
                # real public page so that what an editor approves is the page itself. Only 'self' is
                # added, and only under /admin/ - no public page gains the ability to frame anything.
                value = value.replace("frame-src ", "frame-src 'self' ")
            response.headers[name] = value
        return response

    @app.exception_handler(StarletteHTTPException)
    async def _http_error(request: Request, exc: StarletteHTTPException):
        if exc.status_code == 404 and _wants_html(request):
            return _error_page(request, 404)
        return await http_exception_handler(request, exc)

    @app.exception_handler(Exception)
    async def _server_error(request: Request, exc: Exception):
        log.exception("unhandled error on %s %s", request.method, request.url.path)
        if _wants_html(request):
            try:
                return _error_page(request, 500)
            except Exception:  # noqa: BLE001 - the error page itself must never be the problem
                pass
        return JSONResponse(status_code=500, content={"detail": {"error": "server_error", "message": _ERROR_TEXT[500][1]}})

    @app.get("/health/ready", include_in_schema=False)
    def ready(chromium: bool = False):
        """Deep health check for deploys and monitoring (`?chromium=1` also launches the PDF browser)."""
        result = readiness(check_chromium=chromium)
        return JSONResponse(result, status_code=200 if result["status"] == "ok" else 503, headers={"Cache-Control": "no-store"})


if __name__ == "__main__":  # .venv/bin/python -m app.hardening  -> what would block / worry a production start
    from app.ai import config as _config  # noqa: F401  (loads .env)

    fatal_problems, warning_list = config_problems()
    for line in fatal_problems:
        print("FATAL  ", line)
    for line in warning_list:
        print("warning", line)
    print("ok" if not (fatal_problems or warning_list) else f"{len(fatal_problems)} fatal, {len(warning_list)} warning(s)")
    raise SystemExit(1 if fatal_problems else 0)
