"""Real-browser look at the support pipeline decision 36 asked for, on a phone and a desktop.

    LD_LIBRARY_PATH=~/.local/share/astro-chromium/root/usr/lib/x86_64-linux-gnu \\
    XDG_DATA_HOME=~/.local/share/astro-chromium/root/usr/share \\
        .venv/bin/python scripts/browser_check_support.py [OUT_DIR]

WHY THIS EXISTS AND THE TESTS DO NOT COVER IT. Every test of this pipeline goes through TestClient,
which never lays anything out: it cannot see a thread that overflows a 390px screen, a dropdown
that renders as a wall of ids, or Devanagari that falls back to a box. Twice this morning a test
passed over markup that was never reached on a page, so the thing worth checking is the thing a
customer's browser actually paints.

NO E-MAIL LEAVES THIS SCRIPT. `mailer.send`, `mailer.send_recorded` and the admin alert delivery are
replaced before the server starts, and the ONE form this script submits for real is counted so a
silent regression to the live sender shows up as a failure rather than as a message to somebody.

Self-contained: a temporary database, the real app on a free local port inside this process, and
test addresses only - no real name, no real birth data. Exit code 0 = all checks passed.
"""

import base64
import os
import socket
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "var" / "browser_check"

os.environ["APP_DB"] = f"{tempfile.mkdtemp(prefix='support-check-')}/app.db"
os.environ.setdefault("SESSION_SECRET", "browser-check-only")
os.environ["ADMIN_USER"] = "t"
os.environ["ADMIN_PASSWORD"] = "t"

import uvicorn  # noqa: E402

from app import mailer, tickets  # noqa: E402
from app.admin import alerts  # noqa: E402
from app.main import app  # noqa: E402
from app.web import accounts, i18n  # noqa: E402

#: A test address, never a real one.
MINE = "browser-check@example.test"

SENT: list[tuple] = []


def _no_mail(to, subject, body, *a, **kw):
    SENT.append((to, subject))
    return True


def _no_recorded(to, subject, body, *a, **kw):
    SENT.append((to, subject))
    return mailer.MailResult(ok=True, message_id="browser-check", detail="")


def _no_alert(subject, body):
    SENT.append(("owner", subject))
    return True


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _seed() -> dict:
    """One delivered order, one failed one, and a conversation with a reply in it."""
    from app.payments import store

    made = {}
    for label, fulfilment in (("delivered", "ready"), ("failed", "failed")):
        order_id = store.new_order_id()
        store.insert_order(order_id=order_id, product="kundali-report", kind="report",
                           amount_paise=29900, currency="INR",
                           razorpay_order_id=f"order_{order_id}", user_id="u_check",
                           report_id="0" * 32, language="en", email=MINE)
        store.mark_paid(f"order_{order_id}", f"pay_{order_id}", "browser-check")
        from app import db

        with db.transaction() as conn:
            conn.execute("UPDATE orders SET fulfilment = ? WHERE id = ?", (fulfilment, order_id))
        made[label] = order_id

    answered = tickets.open_customer_ticket(
        MINE, "Report not received", "I paid yesterday and nothing has arrived.",
        order_id=made["failed"])
    tickets.reply(answered.id, tickets.STAFF,
                  "Sorry about this - we are re-running the delivery now.")
    tickets.reply(answered.id, tickets.CUSTOMER, "Thank you, I will keep an eye out.")

    # one that has been waiting longer than the day we promise, so the red marker has something
    # to mark on the admin queue
    late = tickets.open_customer_ticket(MINE, "Refund", "Still waiting on this one.")
    from app import db

    with db.transaction() as conn:
        conn.execute("UPDATE tickets SET created_at = ?, updated_at = ? WHERE id = ?",
                     (time.time() - 30 * 3600, time.time() - 30 * 3600, late.id))
    made["answered_ticket"] = answered
    made["late_ticket"] = late
    return made


def main() -> int:
    from playwright.sync_api import sync_playwright

    mailer.send = _no_mail
    mailer.send_recorded = _no_recorded
    alerts.email_delivery = _no_alert

    seeded = _seed()
    port = _free_port()
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    threading.Thread(target=server.run, daemon=True).start()
    while not server.started:
        time.sleep(0.05)
    base = f"http://127.0.0.1:{port}"
    OUT.mkdir(parents=True, exist_ok=True)
    failures: list[str] = []

    def check(condition, label):
        print(("  ok   " if condition else "  FAIL ") + label)
        if not condition:
            failures.append(label)

    # Devanagari that must render rather than fall back to boxes - the Marathi and Hindi forms this
    # pipeline actually prints, not a sample of the script in general.
    WORDS = {"hi": "मदद", "mr": "मदत"}

    with sync_playwright() as p:
        browser = p.chromium.launch()
        for vp_name, vp in (("mobile", {"width": 390, "height": 844}),
                            ("desktop", {"width": 1280, "height": 900})):
            # SIGNED OUT FIRST, because that is most of the traffic and the half most likely to
            # break unnoticed: everything new here renders only for a signed-in reader.
            out = browser.new_context(viewport=vp)
            page = out.new_page()
            logs = []
            page.on("console", lambda m: logs.append(f"{m.type}: {m.text}")
                    if m.type in ("error", "warning") else None)
            page.on("pageerror", lambda e: logs.append(f"PAGEERROR: {e}"))
            print(f"[{vp_name}] /support signed out")
            r = page.goto(base + "/support")
            check(r.status == 200, "signed out: HTTP 200")
            check(page.locator("textarea[name=body]").count() == 1, "signed out: the form is there")
            check(page.locator("select#support-order").count() == 0,
                  "signed out: no order picker (there is no list to show)")
            check(page.locator("#support-order").count() == 1,
                  "signed out: the plain order field remains")
            check(page.locator("#support-threads").count() == 0,
                  "signed out: no thread section")
            check(page.locator(".site-account__menu").count() == 0,
                  "signed out: no account menu")
            ov = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            check(ov <= 0, f"signed out: no horizontal overflow ({ov}px)")
            check(not logs, f"signed out: no console errors {logs}")
            page.screenshot(path=str(OUT / f"support-signedout-{vp_name}.png"), full_page=True)
            page.close()
            out.close()

            # SIGNED IN: the thread, the picker, the account menu, in all three languages.
            ctx = browser.new_context(viewport=vp)
            ctx.add_cookies([{"name": accounts.COOKIE_NAME, "value": accounts.sign(MINE),
                              "domain": "127.0.0.1", "path": "/"}])
            for lang, path in i18n.PAGES["support"].items():
                print(f"[{vp_name}] {path} signed in")
                page = ctx.new_page()
                logs = []
                page.on("console", lambda m: logs.append(f"{m.type}: {m.text}")
                        if m.type in ("error", "warning") else None)
                page.on("pageerror", lambda e: logs.append(f"PAGEERROR: {e}"))
                r = page.goto(base + path)
                check(r.status == 200, f"{lang}: HTTP 200")
                check(page.get_attribute("html", "lang") == lang, f"{lang}: html lang")
                check(page.locator("select#support-order").count() == 1,
                      f"{lang}: the order picker is a dropdown")
                opts = page.locator("select#support-order option").count()
                check(opts == 3, f"{lang}: both their orders plus 'not about one' ({opts})")
                check(page.locator("select#support-category option").count() >= 6,
                      f"{lang}: the six categories")
                threads = page.locator("article.card.ticket")
                # AT LEAST the two seeded ones. Not exactly two: this script submits a real form
                # on the mobile pass, so by the desktop pass there is a third - the kind of
                # self-inflicted state that makes an exact count fail for no reason the site owns.
                check(threads.count() >= 2, f"{lang}: their tickets are listed ({threads.count()})")
                msgs = page.locator(".ticket__thread li").count()
                check(msgs >= 4, f"{lang}: the whole conversation is on the page ({msgs} messages)")
                check(page.locator("textarea[name=body]").count() >= 2,
                      f"{lang}: a reply box on each open thread")
                check("RK-T-0000" in page.inner_text("main"),
                      f"{lang}: the reference they can quote is visible")
                check(page.locator(".site-account__menu").count() == 1,
                      f"{lang}: the account menu is drawn")
                if lang in WORDS:
                    check(WORDS[lang] in page.inner_text("body"),
                          f"{lang}: its own Devanagari word for help renders")
                ov = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
                check(ov <= 0, f"{lang}: no horizontal overflow ({ov}px)")
                check(not logs, f"{lang}: no console errors {logs}")
                page.screenshot(path=str(OUT / f"support-{lang}-{vp_name}.png"), full_page=True)
                page.close()

            # the link off an order page, which must land with that order already chosen
            print(f"[{vp_name}] /support?order=<their failed order>")
            page = ctx.new_page()
            page.goto(base + f"/support?order={seeded['failed']}")
            chosen = page.input_value("select#support-order")
            check(chosen == seeded["failed"],
                  f"the linked order is preselected ({chosen!r})")
            page.close()

            # AND ONE REAL SUBMIT, in a real browser, counting the e-mails so a regression to the
            # live sender fails here rather than reaching somebody.
            if vp_name == "mobile":
                print(f"[{vp_name}] filling and submitting the form for real")
                before = len(SENT)
                page = ctx.new_page()
                page.goto(base + "/support")
                page.select_option("select#support-category", "wrong_birth_details")
                page.select_option("select#support-order", seeded["delivered"])
                page.fill("textarea[name=body]",
                          "[TEST CONTENT] The browser check filled this in; nothing here is real.")
                page.click("button[type=submit]")
                page.wait_for_load_state()
                body = page.inner_text("main")
                check("24" in body, "the thanks page promises the day")
                check("RK-T-0000" in body, "the thanks page shows the reference")
                check(len(SENT) - before == 2,
                      f"exactly two e-mails were handed to the stub, customer and owner "
                      f"({len(SENT) - before})")
                check(all("@example.test" in str(to) or to == "owner" for to, _ in SENT),
                      f"nothing was addressed outside example.test {[t for t, _ in SENT]}")
                ov = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
                check(ov <= 0, f"thanks page: no horizontal overflow ({ov}px)")
                page.screenshot(path=str(OUT / f"support-thanks-{vp_name}.png"), full_page=True)
                page.close()
            ctx.close()

            # THE ADMIN QUEUE, which is where the whole thing is worked from.
            admin = browser.new_context(
                viewport=vp,
                extra_http_headers={"Authorization": "Basic " + base64.b64encode(b"t:t").decode()})
            page = admin.new_page()
            logs = []
            page.on("console", lambda m: logs.append(f"{m.type}: {m.text}")
                    if m.type in ("error", "warning") else None)
            page.on("pageerror", lambda e: logs.append(f"PAGEERROR: {e}"))
            print(f"[{vp_name}] /admin/tickets")
            r = page.goto(base + "/admin/tickets")
            check(r.status == 200, f"admin: HTTP 200 ({r.status})")
            text = page.inner_text("body")
            check("waiting for customer" in text, "admin: the decision's own status wording")
            check(page.locator(".tag--late").count() >= 1,
                  "admin: the ticket past the promised day is marked late")
            check(page.locator(".ticket__thread li").count() >= 4,
                  "admin: the whole conversation is readable here")
            check("I will keep an eye out" in text,
                  "admin: the customer's LAST message is visible, not just the first")
            check("paid, FAILED" in text, "admin: the linked order's state")
            for action in ("/reply", "/credit", "/refulfil", "/status"):
                check(page.locator(f"form[action$='{action}']").count() >= 1,
                      f"admin: a {action} form is on the page")
            for leak in ("latitude", "longitude", '"births"'):
                check(leak not in text, f"admin: no {leak} out of the order")
            ov = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            check(ov <= 0, f"admin: no horizontal overflow ({ov}px)")
            check(not logs, f"admin: no console errors {logs}")
            page.screenshot(path=str(OUT / f"support-admin-{vp_name}.png"), full_page=True)
            page.close()
            admin.close()
        browser.close()

    server.should_exit = True
    print(f"\nscreenshots in {OUT}/support-*.png")
    print(f"e-mails handed to the stub: {len(SENT)} (none sent)")
    print("FAILED: " + "; ".join(failures) if failures else "all support browser checks passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
