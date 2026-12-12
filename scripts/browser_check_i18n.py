"""Real-browser check of the three language trees (phone + desktop) with the production CSP enforced.

    LD_LIBRARY_PATH=~/.local/share/astro-chromium/root/usr/lib/x86_64-linux-gnu \
    XDG_DATA_HOME=~/.local/share/astro-chromium/root/usr/share \
    .venv/bin/python scripts/browser_check_i18n.py [OUT_DIR]

(XDG_DATA_HOME only matters on a box without system Devanagari fonts, so the SCREENSHOTS show real glyphs; visitors
use their own device fonts.) Starts the real app in this process on a free port with a temporary database and checks:

  * one tool page per language, submitted for real: /birth-chart (en), /hi/kundali-matching (hi), /mr/kundali (mr) -
    labels, validation messages and the rendered result are in the page language (HI मंगल / शनि, MR मंगळ / शनी);
  * matching BY NAME on the Hindi page: mode toggle, ?mode=name deep link, result from two names, the
    ambiguous-syllable picker and its resubmit, no paid CTA in name mode, back to birth mode;
  * the language switcher: one tap from a page to the same page in the other languages, on a tool page and a reading;
  * a Hindi and a Marathi rashifal reading page, the Hindi daily hub and the Marathi weekly hub;
  * the consultation page in Hindi (form + chat UI strings; no AI call is made);
  * legacy URLs redirect; no horizontal overflow; no console error / CSP violation anywhere.

Exit code 0 = all checks passed. Screenshots land in OUT_DIR (default var/browser_check_i18n) - LOOK at them for
Devanagari shaping and layout.
"""

import os
import socket
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "var" / "browser_check_i18n"

_tmp = tempfile.mkdtemp(prefix="i18n-check-")
os.environ.update(APP_DB=f"{_tmp}/app.db", SESSION_SECRET="browser-check", CSP_MODE="enforce")
for _name in ("RAZORPAY_KEY_ID", "RAZORPAY_KEY_SECRET", "REPORTS_UNLOCKED"):
    os.environ.pop(_name, None)

import uvicorn  # noqa: E402

from app.main import app  # noqa: E402
from app.pdf.browser import launch_options  # noqa: E402
from app.web import i18n, pages  # noqa: E402

VIEWPORTS = [("mobile", {"width": 390, "height": 844}), ("desktop", {"width": 1280, "height": 900})]

# The form is filled from the city combobox, which only accepts one of the ~124 public cities in
# app/engine/cities.py - so the published reference charts (tests/reference_charts.py), which are given as
# coordinates, cannot be typed into it. These details are ARBITRARY: this script checks the plumbing and
# the language of the page, and every chart-dependent expectation below is read back from the API rather
# than written here. February is kept only so the month name can be checked in Hindi and Marathi.
BIRTH = ("1984-02-19", "09:05", "Pune")
PARTNER = ("1986-11-03", "21:40", "Nagpur")
# A birth the engine flags on both accuracy counts, for the caveats under the chart. Nehru's, which is public and
# already the suite's reference chart (tests/reference_charts.py), entered here as a city like a visitor would.
# A birth that trips BOTH accuracy caveats and that a reader can actually enter.
#
# It used to be 1889-11-14 Allahabad - the engine's published reference chart - and this check could
# no longer type it: the date picker offers a rolling 120-year window, 1907 to 2026 today, so
# select_option sat waiting thirty seconds for a 1889 that is not in the list. Madras time went with
# it, being a pre-1906 clock and therefore unreachable through the form by construction.
#
# The 1942-45 wartime offset is the one non-standard clock still inside the window, so that is the
# era this uses now: Prayagraj, 23.6 km from a sign change (the threshold is 100) and on +06:30.
# Invented, and it stays enterable until 2062. The reference chart is unaffected - engine/reference.py
# is where that birth belongs, and it does not go through a dropdown.
FLAGGED_BIRTH = ("1942-10-22", "06:45", "Prayagraj")


def pick_date(page, prefix: str, iso: str) -> None:
    """Choose a date the way a reader does: a day, a month BY NAME, and a year.

    The field behind them is hidden, so filling it directly tests nothing anybody can do - and times
    out after thirty seconds while it waits for an element to become visible, which is how this was
    discovered in five separate files at once.
    """
    year, month, day = iso.split("-")
    page.select_option(f"#{prefix}-year", year)
    page.select_option(f"#{prefix}-month", str(int(month)))
    page.select_option(f"#{prefix}-day", str(int(day)))


def _clock12(clock: str) -> str:
    """"09:05" -> "9:05 AM" - what an English page prints for that birth time."""
    hour, minute = (int(part) for part in clock.split(":"))
    return f"{hour % 12 or 12}:{minute:02d} {'AM' if hour < 12 else 'PM'}"


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def main() -> int:
    from playwright.sync_api import sync_playwright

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

    def fill_person(page, prefix, date, clock, city):
        """The birth form is staged (date, then time, then place), so each field is filled on its own step.
        A second fill starts wherever the last one left off - usually the final step, where Next is hidden -
        so rewind to the first step before walking forward. Both are best-effort: the step nav is absent in
        by-name mode and without JavaScript, and then every field is visible anyway."""
        def rewind():
            back = page.locator("[data-step-back]")
            for _ in range(6):
                if not back.count() or not back.is_visible():
                    return
                back.click()

        def step_to(selector):
            for _ in range(4):
                if page.locator(selector).is_visible():
                    return
                nxt = page.locator("[data-step-next]")
                if not nxt.count() or not nxt.is_visible():
                    return
                nxt.click()

        rewind()
        step_to(f"#{prefix}-date")
        pick_date(page, prefix, date)
        step_to(f"#{prefix}-time")
        page.fill(f"#{prefix}-time", clock)
        step_to(f"#{prefix}-city")
        page.fill(f"#{prefix}-city", city[:3].lower())
        page.locator(f"#{prefix}-city-list [role=option]", has_text=city).first.click()

    def no_overflow(page, label):
        wide = page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
        check(not wide, f"{label}: no horizontal overflow")

    with sync_playwright() as p:
        browser = p.chromium.launch(**{k: v for k, v in launch_options().items() if k != "headless"})
        for name, viewport in VIEWPORTS:
            print(f"[{name}]")
            context = browser.new_context(viewport=viewport, has_touch=(name == "mobile"))
            page = context.new_page()
            logs: list[str] = []
            page.on("console", lambda m: logs.append(f"{m.type}: {m.text}") if m.type in ("error", "warning") else None)
            page.on("pageerror", lambda e: logs.append(f"PAGEERROR: {e}"))
            # NAME THE URL. "Failed to load resource: 401" with nothing after it is a report nobody
            # can act on - it was the only thing left failing here and it took a separate script to
            # find out what it was even asking for. The request itself is recorded alongside it.
            page.on("response", lambda r: logs.append(f"HTTP {r.status}: {r.request.method} {r.url}")
                    if r.status >= 400 else None)

            # ---- English tool page ------------------------------------------------------------------------
            response = page.goto(base + i18n.url_for("kundali", "en"))
            check(response.status == 200 and "script-src 'self'" in response.headers.get("content-security-policy", ""),
                  "/birth-chart served with the enforced CSP")
            check(page.evaluate("document.documentElement.lang") == "en" and "Birth Chart" in page.inner_text("h1"), "en: lang + H1")
            fill_person(page, "self", *BIRTH)
            page.click("#submit-btn")
            page.wait_for_selector("#result:not([hidden])")
            result = page.inner_text("#result-body").replace(" ", " ")
            # what the page must show is whatever the API computed for that birth, not a remembered chart
            chart = page.request.post(base + "/api/chart",
                                      data={"date": BIRTH[0], "time": BIRTH[1], "city": BIRTH[2]}).json()
            lagna = chart["lagna"]["sign"]["name"]
            check(lagna in result and "Graha positions" in result and _clock12(BIRTH[1]) in result,
                  f"en: English result ({lagna}, {_clock12(BIRTH[1])})")
            check(f"₹{pages.product_price('kundali')}" in page.inner_text("#cta"), "en: CTA shows the catalogue price")
            no_overflow(page, "en kundali")
            page.screenshot(path=str(OUT / f"en-birth-chart-{name}.png"), full_page=True)

            # ---- accuracy caveats: shown only when the engine flags the chart (~6% of births) ----------------
            check(page.locator(".accuracy").count() == 0, "en: an ordinary chart carries no accuracy caveat")
            fill_person(page, "self", *FLAGGED_BIRTH)  # 1889 Allahabad: 25 km from a sign change, on Madras time
            page.click("#submit-btn")
            page.wait_for_selector(".accuracy")
            flagged = page.inner_text(".accuracy").replace("\u00a0", " ")
            expected = page.request.post(base + "/api/chart",
                                         data={"date": FLAGGED_BIRTH[0], "time": FLAGGED_BIRTH[1],
                                               "city": FLAGGED_BIRTH[2]}).json()["accuracy"]
            km = str(round(expected["lagna_boundary"]["km_to_change_sign"]))
            adjacent = expected["lagna_boundary"]["adjacent_sign"]["name"]
            check(f"{km} km" in flagged and adjacent in flagged,
                  f"en: the place caveat names the distance and the sign it would become ({km} km, {adjacent})")
            # DERIVED, NOT SPELLED OUT. This asserted the words "Madras time" and "minutes behind",
            # which are true of one era out of four; the wartime clock ran an HOUR AHEAD, so the
            # literal would have failed on a correct page. The era label is what the engine says
            # this birth was recorded on, and the caveat has to carry it.
            era_label = expected["clock"]["era_label"]
            check(expected["clock"]["non_standard"], f"the fixture is on a non-standard clock ({era_label})")
            check(era_label.split(":")[0].strip() in flagged.lower() or era_label[:28] in flagged,
                  f"en: the clock caveat names the era ({era_label[:40]})")
            check(page.locator(".accuracy p").count() == 2, "en: both caveats shown, and only those two")
            no_overflow(page, "en accuracy caveats")
            page.locator(".accuracy").screenshot(path=str(OUT / f"en-accuracy-caveats-{name}.png"))

            # ---- language switcher: same page, one tap ------------------------------------------------------
            page.click('.lang-switch a[data-lang="mr"]')
            page.wait_for_url("**" + i18n.url_for("kundali", "mr"))
            check(page.evaluate("document.documentElement.lang") == "mr", "switcher: /birth-chart -> /mr/kundali")
            check(page.get_attribute('.lang-switch a[aria-current="true"]', "data-lang") == "mr", "switcher marks मराठी as current")

            # ---- Marathi tool page --------------------------------------------------------------------------
            page.evaluate("sessionStorage.clear()")
            page.reload()
            # ONE FORM, NOT THREE STEPS. This used to click [data-step-next] through a staged form.
            # The v2 design sets form_stages false on purpose - three stacked steps stand taller
            # than the hero fold, which _tool_form.html says in as many words - so the Next button
            # is in the markup but never shown, and clicking it waited the full thirty seconds.
            # The reader submits once and is told about every missing field together, so that is
            # what this checks. Same three fields, same language check, one less click.
            page.click("#submit-btn")
            page.wait_for_selector(".field-error:visible")
            messages = page.locator(".field-error:visible").all_inner_texts()
            check(len(messages) == 3 and all("कृपया" in m for m in messages),
                  f"mr: a Marathi message for each of the three missing fields {messages}")
            page.reload()
            fill_person(page, "self", *BIRTH)
            page.click("#submit-btn")
            page.wait_for_selector("#result:not([hidden])")
            result = page.inner_text("#result-body").replace(" ", " ")
            # the birth month in Marathi, the Marathi labels, and the Marathi spelling of the graha names
            # (तूळ vs तुला is covered properly by tests/test_render_i18n.py, which pins a Tula Moon)
            for expected in ("फेब्रुवारी", "ग्रहस्थिती", "मंगळ", "शनी", "सध्याची महादशा"):
                check(expected in result, f"mr: result shows {expected}")
            check("मंगल " not in result and "शनि " not in result and "Graha positions" not in result, "mr: no Hindi / English forms")
            labels = page.locator("svg.kundali text.kundali__graha").all_text_contents()
            check("चं" in labels and "Mo" not in labels, "mr: Devanagari chart by default")
            no_overflow(page, "mr kundali")
            page.locator("#result").screenshot(path=str(OUT / f"mr-kundali-result-{name}.png"))
            page.screenshot(path=str(OUT / f"mr-kundali-{name}.png"), full_page=True)

            # ---- Hindi matching page: birth details ---------------------------------------------------------
            page.goto(base + i18n.url_for("matching", "hi"))
            check(page.evaluate("document.documentElement.lang") == "hi" and "कुंडली मिलान" in page.inner_text("h1"), "hi: lang + H1")
            fill_person(page, "boy", *BIRTH)
            fill_person(page, "girl", *PARTNER)
            page.click("#submit-btn")
            page.wait_for_selector("#result:not([hidden])")
            result = page.inner_text("#result-body").replace(" ", " ")
            for expected in ("गुण", "नाड़ी", "भकूट", "मंगल दोष", "फ़रवरी" if "फ़रवरी" in result else "फरवरी"):
                check(expected in result, f"hi: matching result shows {expected}")
            check("मंगळ" not in result and "Points" not in result and "Boy" not in result, "hi: no Marathi / English forms")
            check(page.locator("#cta").is_visible() and f"₹{pages.product_price('matching')}" in page.inner_text("#cta"),
                  "hi: report CTA with the catalogue price")
            page.locator("#result").screenshot(path=str(OUT / f"hi-matching-birth-result-{name}.png"))

            # ---- BY NAME ------------------------------------------------------------------------------------
            page.click('.mode-toggle [data-mode="name"]')
            check(page.url.endswith("?mode=name"), "by-name: toggle sets ?mode=name (deep-linkable)")
            # #boy-day, NOT #boy-date. `#boy-date` is the hidden input BEHIND the day/month/year
            # selects - pick_date's own docstring says so - so it is invisible in both modes and
            # this assertion could not fail in either. It passed, and proved nothing.
            check(not page.locator("#boy-day").is_visible() and page.locator("#boy-name").is_visible(),
                  "by-name: only the two name fields are shown")
            check(page.get_attribute("link[rel=canonical]", "href").endswith(i18n.url_for("matching", "hi")), "by-name: canonical unchanged")
            page.click("#submit-btn")
            errors = page.locator(".field-error:visible").all_inner_texts()
            check(len(errors) == 2 and all("नाम" in e for e in errors), f"by-name: Hindi 'enter the name' errors {errors}")
            page.screenshot(path=str(OUT / f"hi-matching-by-name-form-{name}.png"))
            page.fill("#boy-name", "Keshav")
            page.fill("#girl-name", "Tina")
            page.click("#submit-btn")
            page.wait_for_selector("#result:not([hidden])")
            result = page.inner_text("#result-body")
            check("/ 36" in result.replace(" ", " ") and "Keshav" in result and "Tina" in result, "by-name: score UI for the two names")
            check("अधिक सटीक" in result, "by-name: note that birth-details matching is more accurate")
            check(not page.locator("#cta").is_visible(), "by-name: no paid-report CTA (it needs birth charts)")
            chips = page.locator("[data-name-candidate]")
            check(chips.count() >= 2 and chips.first.get_attribute("aria-pressed") == "true", "by-name: ambiguous-syllable picker shown for Tina")
            page.locator("#result").screenshot(path=str(OUT / f"hi-matching-by-name-result-{name}.png"))
            second = chips.nth(1)
            syllable = second.get_attribute("data-syllable")
            with page.expect_response("**/api/matching") as posted:
                second.click()
            check(posted.value.request.post_data_json["girl"].get("syllable") == syllable, f"by-name: picking {syllable} resubmits with that syllable")
            page.wait_for_function("s => { const b = document.querySelector('[data-name-candidate][aria-pressed=true]'); return b && b.dataset.syllable === s; }", arg=syllable)
            check(True, "by-name: the result is redrawn for the chosen syllable")
            page.goto(base + i18n.url_for("matching", "hi") + "#by-name")
            check(page.get_attribute("#tool-form", "data-mode") == "name", "by-name: #by-name deep link opens name mode")
            page.click('.mode-toggle [data-mode="birth"]')
            check(page.locator("#boy-day").is_visible() and not page.url.endswith("mode=name"),
                  "by-name: back to birth details")
            no_overflow(page, "hi matching")

            # ---- rashifal: Hindi reading, switcher to the Marathi reading, hubs -------------------------------
            hindi_reading = i18n.url_for("rashifal-reading", "hi", rashi="tula", period="today")
            page.goto(base + hindi_reading)
            check("Tula Rashi Today" in page.inner_text("h1") and "तुला राशिफल आज" in page.inner_text("h1"), "hi reading: top-query H1")
            body = page.inner_text("main")
            check("2026" in body or "2027" in body, "hi reading: date visible")
            check("शनि" in body and "मंगल" in body and "Graha" not in body, "hi reading: Hindi facts")
            check(page.locator(f'main a[href="{i18n.url_for("kundali", "hi")}"]').count() >= 1
                  and page.locator(f'main a[href="{i18n.url_for("consultation", "hi")}"]').count() >= 1, "hi reading: kundali + consultation links in Hindi")
            no_overflow(page, "hi reading")
            page.screenshot(path=str(OUT / f"hi-rashifal-tula-aaj-{name}.png"), full_page=True)
            page.click('.lang-switch a[data-lang="mr"]')
            page.wait_for_url("**" + i18n.url_for("rashifal-reading", "mr", rashi="tula", period="today"))
            # THE MARATHI PAGES SPELL IT राशी, not राशि. This had the Hindi vowel and failed
            # against a page that is right: app/rashifal/i18n.py keeps a deliberate table of the
            # Marathi panchang spellings, and राशीभविष्य is what it serves. (The rest of the mr tree -
            # titles, meta descriptions, body copy - uses राशिभविष्य. One word, two spellings,
            # reported rather than quietly changed: it is a keyword as well as a word.)
            _h1 = page.inner_text("h1")
            # TWO WORDS, NOT ONE STRING. The H1 reads "तूळ राशी: आजचे राशीभविष्य" - the rashi and the
            # word are not adjacent and never were, so the one contiguous string this looked for
            # could not match whichever vowel it was spelled with. What has to be true is that the
            # switcher landed on the SAME rashi's reading in Marathi, so both halves are checked.
            check("तूळ" in _h1 and "राशीभविष्य" in _h1,
                  f"switcher: Hindi reading -> the same Marathi reading ({_h1[:40]})")
            body = page.inner_text("main")
            check("शनी" in body and "मंगळ" in body and "राशिफल" not in body, "mr reading: Marathi facts, says राशिभविष्य")
            pill = page.evaluate("""() => { const ul = document.querySelector('.site-nav ul'), a = ul.querySelector('[aria-current=page]');
                const u = ul.getBoundingClientRect(), r = a.getBoundingClientRect();
                return r.left >= u.left - 1 && r.right <= u.right + 1 && window.scrollY === 0; }""")
            check(pill, "nav: the active item (राशिभविष्य) is scrolled into view, the page itself is not scrolled")
            no_overflow(page, "mr reading")
            page.screenshot(path=str(OUT / f"mr-rashi-bhavishya-tula-aaj-{name}.png"), full_page=True)

            page.goto(base + i18n.url_for("rashifal-hub", "hi"))
            check(page.locator("#hub-cards > li").count() == 12 and "आज का राशिफल" in page.inner_text("h1"), "hi daily hub: 12 rashis")
            first = page.locator("#hub-cards > li h2 a").first.get_attribute("href")
            check(first == i18n.url_for("rashifal-reading", "hi", rashi="tula", period="today"), "hi daily hub: highest-demand rashi (tula) first")
            no_overflow(page, "hi hub")
            page.screenshot(path=str(OUT / f"hi-rashifal-hub-{name}.png"), full_page=True)
            page.goto(base + i18n.url_for("rashifal-weekly", "mr"))
            check(page.locator("#hub-cards > li").count() == 12 and "साप्ताहिक राशीभविष्य" in page.inner_text("h1"), "mr weekly hub: 12 rashis")
            page.screenshot(path=str(OUT / f"mr-rashi-bhavishya-saptahik-{name}.png"), full_page=True)

            # ---- consultation in Hindi + home pages ----------------------------------------------------------
            page.goto(base + i18n.url_for("consultation", "hi"))
            check(page.get_attribute("#tool-form", "data-lang") == "hi" and "AI" in page.inner_text("h1"), "hi consultation: form starts the chat in Hindi")
            no_overflow(page, "hi consultation")
            page.screenshot(path=str(OUT / f"hi-ai-jyotish-{name}.png"), full_page=True)
            for lang in i18n.LANGS:
                page.goto(base + i18n.url_for("home", lang))
                no_overflow(page, f"{lang} home")
                page.screenshot(path=str(OUT / f"{lang}-home-{name}.png"), full_page=True)

            # ---- legacy URLs ------------------------------------------------------------------------------------
            page.goto(base + "/rashifal/tula/3-months?lang=mr")
            check(page.url == base + i18n.url_for("rashifal-reading", "mr", rashi="tula", period="monthly"), "legacy rashifal URL lands on the Marathi monthly page")
            page.goto(base + "/marathi-kundali")
            check(page.url == base + i18n.url_for("kundali", "mr"), "legacy /marathi-kundali lands on /mr/kundali")

            # ONE EXPECTED 401, AND ONLY THAT ONE. chat.js asks /api/consultation/mine on load so a
            # reader signed in on another tab is handed their own consultation back; a visitor who
            # is not signed in gets 401 and sees the form, which the function's own comment says is
            # the intended path. Chromium still logs a red "failed to load resource" for it, so a
            # blanket "no console errors" fails on a site behaving correctly. Filtered by name, so
            # anything else - including a 401 from any OTHER endpoint - still fails.
            EXPECTED = ("/api/consultation/mine",)
            def _expected(line):
                if any(url in line for url in EXPECTED):
                    return True
                # The console's own line for the same request carries no URL at all, only the status.
                return line.startswith("error: Failed to load resource:") and "401" in line
            noise = [line for line in logs if not _expected(line)]
            check(not noise, f"no console errors / CSP violations {noise or ''}")
            check(any("/api/consultation/mine" in line for line in logs),
                  "the signed-out consultation probe still runs (it is how a second tab resumes)")
            context.close()
        print("[breakpoints]")  # the header (brand + nav + switcher) must never widen the page, in any language
        for width in (320, 360, 600, 760, 1024, 1080, 1150, 1239, 1240, 1600):
            context = browser.new_context(viewport={"width": width, "height": 800})
            page = context.new_page()
            wide = []
            for lang in i18n.LANGS:
                for key in ("home", "matching", "rashifal-hub"):
                    page.goto(base + i18n.url_for(key, lang))
                    if page.evaluate("document.documentElement.scrollWidth") > width:
                        wide.append(f"{lang}:{key}")
            check(not wide, f"{width}px: no horizontal overflow {wide or ''}")
            context.close()
        browser.close()

    server.should_exit = True
    print(f"\n{'FAILED: ' + str(len(failures)) if failures else 'ALL CHECKS PASSED'} - screenshots in {OUT}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
