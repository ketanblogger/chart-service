"""English copy (the `/` tree). Keywords for this tree: birth chart, horoscope matching (for marriage / by
name), ai astrology / free astrologer chat, horoscope today / weekly horoscope. Placeholders: see app/web/pages.py.
"""

from markupsafe import Markup

from app.web.content.rashi_en import RASHI_BODIES  # the twelve per-rashi hub bodies (pages.RashiBody)
from app.web.pages import PageCopy, Product, Section

__all__ = ["PAGES", "LOCAL_PAGES", "UI", "RASHI_BODIES"]

UI = {
    # site chrome
    "skip": "Skip to content", "nav_aria": "Main", "footer_aria": "Footer", "lang_aria": "Language",
    "home": "Home", "nav_numerology_blurb": "Your mulank, bhagyank, name number and Lo Shu grid from your date of birth.", "nav_numerology": "Numerology", "nav_rashifal": "Horoscope", "breadcrumb_aria": "Breadcrumb",
    # The sign symbol beside the heading. ALT TEXT THAT SAYS WHAT IT IS, not "image" and not the
    # heading repeated - a screen reader already read the heading.
    "rashi_symbol_alt": "The symbol of {rashi}",
    # The labelled example chart on the two tools whose output IS a chart.
    # Share-card copy (the picture WhatsApp shows). Short: a card is read at a glance.
    "card_rashi_title": "{rashi} horoscope",
    "card_today_title": "{rashi} horoscope today",
    "card_free_tool": "FREE TOOL",
    "koot_col_name": "Koota", "koot_col_points": "Points", "koot_col_measures": "What it measures",
    "koot_col_total": "Total",
    "date_day": "Day", "date_month": "Month", "date_year": "Year",
    "month_names": ("January", "February", "March", "April", "May", "June",
                    "July", "August", "September", "October", "November", "December"),
    "card_site_title": "Free kundli, matching and daily rashifal",
    "card_rashi_action": "Read today's full horoscope →",
    "card_alt": "RashiKundli - Vedic astrology calculated with the Swiss Ephemeris",
    "example_chart_heading": "How to read the chart you will get",
    "example_chart_aria": "An example North Indian kundli chart, with the houses numbered",
    "example_chart_notes": (
        "The top-centre box is House 1 - the sign that was rising at the moment of birth.",
        "The small number in each box is the sign: 1 Aries, 2 Taurus, and on to 12 Pisces.",
        "Houses run anticlockwise from House 1.",
        "Lg marks the lagna; the other abbreviations are the nine grahas.",
    ),
    "example_chart_note": "An example, calculated for an invented birth - not a real person's chart.",
    "menu": "Menu",
    "tagline": "Vedic astrology, calculated with Swiss Ephemeris",
    # The brand line, which is identity rather than a claim. It belongs to the HOME HERO alone - one flourish
    # per visit. It used to sit under the wordmark on every page as well, stacked above the trust line, which
    # read as two competing subtitles in the chrome. `tagline` above is the engine trust line and must stay
    # where it is: the trust sweep asserts the engine is named in the header of all 246 pages.
    "brand_tagline": "Stars guide, karma decides your destiny",
    "disclaimer_label": "Disclaimer:",
    "disclaimer": "Astrology is a traditional faith-based practice. Everything on this site is offered for guidance and "
                  "reflection only and is not a substitute for professional advice - please consult qualified "
                  "professionals for health, legal or financial decisions.",
    "footer_meta": "Calculations: Swiss Ephemeris, sidereal zodiac, Lahiri ayanamsa.",
    "footer_trust": "Swiss Ephemeris does the calculation; AI only explains what it found, in your language.",
    "source_link": "Source code (AGPL)",
    # birth form (tool pages + consultation)
    "legend": "Birth details", "boy_legend": "Boy's details", "girl_legend": "Girl's details",
    "name": "Name", "optional": "(optional)", "date": "Date of birth", "time": "Time of birth",
    "city": "Place of birth (city)", "city_placeholder": "Start typing, e.g. Pune", "cities": "Cities",
    "echo_prefix": "You entered:",
    # VILLAGES ARE NOT IN THE LIST and the form says so plainly, with the reason. A place thirty
    # kilometres away moves the lagna by about a minute of arc, which is below anything a reading
    # reports - so "pick the nearest town" is not a compromise being hidden, it is a true statement
    # about what the chart depends on. Saying the number is what makes it believable.
    "city_hint": "Born in a village? Pick the nearest town - anywhere within about 30 km gives the same chart, to within a minute or two.",
    "form_note": "Free · no sign-up · your details are used only to calculate this result.",
    "trust_form": "Every figure below is computed with the Swiss Ephemeris (sidereal zodiac, Lahiri ayanamsa) - the precision standard professional astrologers work to. Nothing on this page is estimated.",
    "noscript": "Please enable JavaScript to calculate your result.",
    # Said beside the buy buttons, not on a policy page. The listed prices are GST-exclusive (the owner's
    # decision, 2026-09-28), so a reader who only ever sees the list price meets the real total in Razorpay's
    # window, which is the worst place to learn it. The rate is {gst_rate} and never a typed number: it is a
    # setting. The exact rupee total for the option chosen is on the pay panel, one click later.
    # TWO sentences, one per GST mode, and pages.ui() picks the one the setting actually means. The single
    # sentence this replaced said "Prices are exclusive of GST" and would have become a false statement about
    # price, printed beside the price, in three languages, the moment GST_INCLUSIVE was set - which the flag
    # exists to allow. Copy that describes a setting has to have a branch for every value of it.
    "gst_note_exclusive": "Prices are exclusive of GST. {gst_rate}% GST is added, and the exact total is shown before you pay.",
    "gst_note_inclusive": "All prices include {gst_rate}% GST - the price you see is the total you pay.",
    # THE OFFER LINE, AND WHY IT HAS A DATE IN IT. The offer's own name and its last day both come
    # from the database, so the proprietor can run one festival offer after another without a
    # deploy; the words around them are copy. A page that said "limited time" or ran a countdown
    # would be the thing this wording exists to avoid - the end date is what makes a struck-through
    # price a fact a reader can check rather than pressure.
    # THE AMOUNT, WORDED PER LANGUAGE. "Rs 299" is right in English and wrong on a Devanagari
    # page, where this site's own copy has always written "299 रुपये" - the buy box printed the
    # Latin form on all three until this existed, which is the kind of detail that makes a page
    # read as translated rather than written.
    # THE OFFERS BAND on the home page. The audit found a first screen that never mentioned that
    # anything was for sale; these are the words on each card. One line per product, saying what is
    # inside it - not what it promises about the reader's life.
    "nav_reports": "Reports",
    "band_heading": "Our reports",
    "band_cta": "See what is inside",
    "band_cover_alt": "{name} - cover of the report",
    "band_kundali-report": "The whole chart read in {chapters} chapters: dashas with real dates, the doshas you actually have, and remedies.",
    "band_kundali-report-simple": "A short reading of your own chart: lagna, Moon, the current dasha and what it is doing.",
    "price_amount": "Rs {amount}",
    "offer_badge": "{offer_name} - till {offer_ends}",
    "offer_was": "Regular price Rs {list_price_inr}",
    # Only printed where we actually have a figure, and it is a RANGE WE HAVE SEEN, not a number
    # chosen to flatter ours. app/payments/catalogue.py carries where it came from and when.
    "offer_compare": "Similar reports elsewhere: Rs {compare_inr}",
    "faq_heading": "Frequently asked questions", "more_heading": "More free tools",
    # The reverse of the blog's term links: a tool page pointing INTO the blog. Only shown
    # when there are posts in this tree - a heading with nothing under it reads as a section
    # that failed to load.
    "guides_heading": "Related guides",
    "more_from_us": "More from RashiKundli",
    "marriage_timing_link": "When will I get married? What the chart supports",
    # staged form: three steps on a single-person form, two (one per person) on the matching page
    "step_date": "Date of birth", "step_time": "Time of birth", "step_place": "Place of birth",
    "step_date_hint": "The calendar date you were born on. Use the date on the birth record if you have it.",
    "step_time_hint": "As close to the minute as you can manage. The rising sign turns over about every two "
                      "hours, so this is the field that decides the most.",
    "step_place_hint": "The town or city, not the hospital. Pick the nearest listed city if yours is not there.",
    "step_next": "Next", "step_back": "Back", "step_count": "Step",
    # the time presets, and the honest note that goes with them
    "time_unsure": "Not sure of the exact time?",
    "time_presets_lead": "Pick the closest part of the day. It gets you a result now, with one caveat.",
    # THE WINDOW, inside the same disclosure as the presets. A preset is a three-hour bucket; a window
    # somebody actually remembers is often forty minutes, and that usually settles the lagna outright.
    "time_window_lead": "Or, if you know roughly: born between",
    "time_window_from": "From", "time_window_to": "To",
    "time_window_note": ("If the rising sign does not change across that window, you get it - and the "
                         "houses with it - rather than a caveat. If it does, you get each possibility "
                         "with the minutes it covers. The dasha still needs the time to about ten "
                         "minutes, and the result says so."),
    "time_approx_note": "A preset puts you at most ninety minutes from the real time, and that still costs more "
                        "than it looks. Sade sati barely moves and your Moon sign usually holds, though neither "
                        "is fixed. The lagna, everything counted from it, the mangal dosha verdict and the dasha "
                        "dates are not reliable at this granularity: over ninety minutes the ascendant changes "
                        "on about three charts in four, and a little under half move their dasha dates by over a "
                        "year. The result spells this out.",
    "preset_midnight": "12 AM", "preset_small_hours": "3 AM", "preset_early": "6 AM",
    "preset_morning": "9 AM", "preset_noon": "12 PM",
    "preset_afternoon": "3 PM", "preset_evening": "6 PM", "preset_night": "9 PM",
    # "use my location": the coordinates stay in the browser (see static/js/app.js)
    "location_button": "Use my location",
    "location_hint": "Only helps if you still live where you were born. Your coordinates stay in this browser: "
                     "the nearest city is picked here and only its name is sent.",
    "location_searching": "Finding the nearest city…",
    "location_denied": "No location permission, which is fine - type the city instead.",
    "location_unavailable": "Could not get a location just now. Typing the city works the same.",
    "location_found": "Nearest listed city:",
    # error pages
    "error_home": "Go to the home page",
}

_ACCURACY_POINTS = [
    "Sidereal zodiac with Lahiri (Chitrapaksha) ayanamsa, the standard used for Indian panchangs.",
    "Whole-sign houses: the lagna sign is the first house, the next sign the second, and so on.",
    "Mean Rahu and Ketu, which are always retrograde.",
    "Your local birth time is converted to UTC using the historical timezone of the birth place.",
    "Vimshottari dasha of 120 years, started from the Moon's exact position in its nakshatra.",
]

HOME = PageCopy(
    nav_label="Home",
    title="Free Birth Chart, Horoscope Matching & Daily Horoscope - Vedic Astrology",
    meta_description=(
        "Free Vedic astrology: birth chart, horoscope matching, mangal dosha and sade sati calculators, "
        "daily horoscope and an AI astrologer. Swiss Ephemeris."
    ),
    h1="Free Vedic Astrology You Can Trust",
    intro=(
        "Create your birth chart, match horoscopes for marriage, check mangal dosha or sade sati and read today's "
        "horoscope - free, instant and without sign-up. Every number is calculated with the Swiss Ephemeris."
    ),
    sections=(
        Section("Accurate by design", (
            "Every chart, date and degree on this site is calculated with the Swiss Ephemeris - the astronomical "
            "library used by professional astrology software - using the sidereal zodiac and the Lahiri ayanamsa "
            "followed by Indian panchangs. Nothing in the free tools is estimated or generated by AI.",
            ["Planet positions accurate to a fraction of an arc-second for modern dates.",
             "Historical timezones handled for each birth place.",
             "Sade sati dates from Saturn's real transits, including retrograde re-entries.",
             "Available in English, हिन्दी and मराठी - each written for its own readers, not machine-translated."],
        )),
        Section("Calculation first, interpretation second", (
            "The site keeps two layers strictly apart. The calculation layer is the Swiss Ephemeris doing "
            "astronomy: lagna, planets, nakshatras, dasha dates, doshas and transits. The interpretation layer - the paid reports, the AI "
            "astrologer and the horoscope columns - only ever explains those calculated facts; it is never allowed to "
            "work out a position or a date by itself.",
        )),
        Section("Which tool do you actually need?", (
            "Most people arrive wanting one of four things, and it is worth naming them plainly rather than "
            "sending you through a menu.",
            ["You want to see your own chart: start with the free birth chart. It gives you your lagna, Moon sign, "
             "nakshatra, all nine planet positions and your full Vimshottari dasha timeline with dates.",
             "You are matching two horoscopes for a marriage: horoscope matching scores all eight kootas out of 36 "
             "and compares mangal dosha for both people. It also works from two names when birth details are not "
             "available, which is what most families actually have to hand at first.",
             "Somebody told you that you are manglik, or that sade sati has started: the mangal dosha and sade sati "
             "checkers answer those two questions directly, with the classical cancellation rules listed rather "
             "than hidden.",
             "You just want today's reading: the horoscope pages cover all twelve signs for today, this week, this "
             "month, six months and the year."],
            "None of the four needs an account, an email address or a payment. The paid reports exist for people "
            "who want the interpretation written out at length, and every calculation behind them is on the free "
            "pages already.",
        )),
        Section("Moon sign, sun sign, ascendant: the question everybody asks first", (
            "Here's the thing that trips up almost everyone. Your rashi in Indian astrology is your Moon sign, not "
            "your Sun sign, and Indian horoscope columns are written for it. The sign you have been calling yours "
            "from a Western magazine is usually the Sun sign, and in the sidereal zodiac it is often one sign "
            "earlier anyway.",
            "The ascendant, or lagna, is a third thing again: the sign that was rising on the eastern horizon at "
            "the moment you were born. It changes roughly every two hours, which is why two people born on the same "
            "day in the same city can have completely different charts. Your lagna decides the house layout of your "
            "whole chart, so it matters more than either of the other two for anything personal.",
            "If you have never checked which is which, the free birth chart shows all three side by side in a few "
            "seconds, and it takes your date, time and city rather than an email address.",
        )),
        Section("Why birth time matters more than people expect", (
            "A four minute difference in recorded birth time can move the Moon across a nakshatra pada boundary, "
            "and the pada is what sets the starting point of your entire dasha sequence. Half an hour can move the "
            "lagna into the next sign.",
            "This is the single place where manual calculation goes wrong most often: a birth time rounded to the "
            "nearest half hour, an ayanamsa applied from the wrong year, a digit copied across a page. The Swiss "
            "Ephemeris removes that whole class of error, because the positions come from the same astronomical "
            "model observatories use rather than from a printed table and arithmetic by hand.",
            "If your birth time is genuinely uncertain, the chart still tells you a great deal. Your Moon sign, "
            "nakshatra and dasha dates are usually safe; the lagna and the house placements are the parts to hold "
            "loosely, and the free chart flags it when a birth falls close to a boundary.",
        )),
    ),
    faqs=(
        ("Is all of this really free?",
         "The birth chart, horoscope matching, mangal dosha, sade sati and every horoscope page are free with no "
         "sign-up and no email address. The only paid things are the written PDF reports and the consultation "
         "question packs, and the calculations inside them are the same ones the free pages already show you."),
        ("Do I need to know my exact birth time?",
         "For the Moon sign, an approximate time is usually enough: if you are within ninety minutes, which is "
         "the most a preset can be out, it moves for about one chart in forty. The nakshatra is usually right "
         "too, though about one in eighteen lands elsewhere. The ascendant, the house positions, the mangal "
         "dosha verdict and the dasha dates all need the real time - the lagna changes on about three charts "
         "in four over that window, and a little under half shift their dasha dates by more than a year. The "
         "chart tells you when your birth falls close to a boundary rather than quietly picking one side."),
        ("Is my rashi the same as my star sign?",
         "Usually not. Indian astrology reads the Moon sign in the sidereal zodiac; a Western star sign is the Sun "
         "sign in the tropical zodiac. The two zodiacs are about 24 degrees apart today, so your Vedic Moon sign is "
         "frequently a different sign entirely."),
        ("Are the readings written by AI?",
         "The interpretation is, and the calculation is not. Every position, date and dosha status comes from the "
         "Swiss Ephemeris with the Lahiri ayanamsa; AI reads that finished chart and explains it in plain language. "
         "It is not permitted to work out a placement or a date itself, and each report is checked against the "
         "chart data before it is delivered."),
        ("Which languages can I use?",
         "English, Hindi and Marathi, and each one is written for its own readers rather than translated from the "
         "others. You can switch language on any page from the header and land on the same page in the new "
         "language."),
        ("How often are the horoscope pages updated?",
         "Daily readings refresh shortly after midnight Indian time, weekly ones on Monday, and the monthly, six "
         "month and yearly pages at the start of their period. Every page prints the date it was last updated, and "
         "the planetary transit tables on it are calculated live rather than stored."),
        ("What happens to the birth details I enter?",
         "For the free tools they are used to calculate the result and are not stored against your identity. If you "
         "buy a report they are kept with that order so the report can be generated and downloaded again. There is "
         "no account and no advertising profile."),
    ),
    extra={
        "hero_trust": "Swiss Ephemeris precision, AI explanation - accurate by design.",
        "card_open": "Open tool", "card_open_aria": "Open {name}", "card_chat_button": "Start chat",
        "card_rashifal_title": "Horoscope for All 12 Signs",
        "card_rashifal_text": "Today, this week, this month, 6 months and the year ahead for your Moon sign - always "
                              "free, refreshed from exact planetary transits.",
        "card_rashifal_button": "Read today's horoscope",
        "strip_heading": "Today's horoscope by sign", "strip_weekly": "Weekly horoscope for all signs",
    },
)

KUNDALI = PageCopy(
    og_title="Your free birth chart, in 2 minutes",
    nav_label="Birth Chart",
    # "janam kundali by name and date of birth" is 4,400 searches a month and "janam kundali from
    # date of birth" 2,900 - so the phrase belongs here. WHAT MUST NOT HAPPEN is implying that a name
    # and a date are enough for a full chart: the ascendant, the houses and every dasha date need the
    # clock time. The intro says that in its second sentence and points at the tool that works
    # without a time, rather than selling houses we would have to invent.
    title="Janam Kundali by Date of Birth - Free Vedic Birth Chart",
    meta_description=(
        "Free janam kundali from your date of birth: ascendant, Moon sign, nakshatra, planet "
        "positions and Vimshottari dasha, from Swiss Ephemeris with Lahiri ayanamsa."
    ),
    h1="Janam Kundali by Date of Birth (Free Vedic Birth Chart)",
    intro=(
        "Enter your date, time and place of birth to get an accurate Vedic astrology chart - ascendant, Moon sign, "
        "nakshatra, all nine planets and your Vimshottari dasha timeline. Free, instant, no sign-up. "
        "A name and a date alone cannot give you a full janam kundali - the ascendant and every dasha date "
        "depend on the hour you were born - so if you do not know your birth time, use the chart without a "
        "birth time instead of a guessed one. Once the chart is drawn from the Swiss Ephemeris, a free "
        "AI kundli reading can answer questions about that chart in English, Hindi or Marathi."
    ),
    form_heading="Enter birth details",
    submit_label="Create birth chart",
    result_heading="Your birth chart",
    card_blurb="North Indian style Vedic birth chart with lagna, rashi, nakshatra, planet positions and dasha timeline.",
    product=Product(
        heading="Have this chart read for you (PDF)",
        text="A personalised, easy-to-read interpretation of this exact chart, written for your own placements and "
             "delivered as a PDF you can keep, print and share. Choose how deep you want to go.",
        points=(
            "Personality, strengths and career direction from your lagna and planets",
            "What your current mahadasha and antardasha are asking of you",
            "Simple, practical remedies suited to your chart",
        ),
    ),
    # the two tiers this page sells (pages.PURCHASE_OPTIONS): what each one buys, in one line each
    extra={
        "cta_disclaimer":
            "The chart above is calculated; the reading is written. Swiss Ephemeris works out every position and date, "
                           "and AI writes the interpretation from that finished chart. Astrology is a traditional, faith-based "
                           "practice, offered here for reflection rather than instruction - take health, legal or money decisions to "
                           "a qualified professional.",

        # The free Basic Chart PDF (POST /api/chart/pdf - no gate, no AI on that path). Prices are the
        # catalogue's, like every other number in this file.
        "download_button": "Download chart PDF - free",
        "download_text": "About five A5 pages, ready to print: your birth details and the lagna, rashi and "
                         "nakshatra summary, both charts (lagna and navamsa), the full planet table, mangal "
                         "dosha, sade sati and your current dasha period. No sign-up, and no AI - every value "
                         "in it is calculated by the Swiss Ephemeris, not interpreted. Want to know what it all "
                         "means? The Simple report (₹{price_kundali_simple}) adds a written reading; the "
                         "Detailed book (₹{price_kundali}) adds the dated timeline, remedies and gemstone "
                         "guidance.",
        "download_working": "Preparing your PDF…",
        "download_busy": "The PDF could not be prepared just now - the server is printing something else. Try "
                         "again in a minute; the chart on this page is always free to read.",
        "download_limit": "Several chart PDFs have already been prepared from this connection in the last hour. "
                          "Please try again a little later - the chart on this page is always free to read.",
        "download_failed": "The download could not be started. Please check your connection and try again - the "
                           "chart on this page is always free to read.",
        "buy_simple": "Get the ₹{price_kundali_simple} report",
        "gets_simple": "A concise PDF: your chart, your dasha periods and your remedies.",
        "buy_detailed": "Get the ₹{price_kundali} book",
        "gets_detailed": "35-45 pages, print-and-bind ready. Every year of the next twenty dated for you, and career, "
                         "marriage, money and health each read in depth.",
    },
    sections=(
        Section("What is a Vedic birth chart?", (
            "A birth chart - called a natal chart in Western astrology and a janam kundali or janam patrika in India - "
            "is a map of the sky at the exact moment and place you were born. Vedic astrology, or Jyotish, divides the "
            "sky into twelve signs (rashis) and twelve houses (bhavas), and records where the Sun, Moon, Mars, Mercury, "
            "Jupiter, Venus, Saturn, Rahu and Ketu were placed at that moment.",
            "Three points of the astrology chart are used most often. The ascendant (lagna) is the sign that was rising "
            "on the eastern horizon when you were born; it becomes your first house and sets the layout of the whole "
            "chart. The rashi is the sign occupied by the Moon - the sign Indian horoscope columns are written for. The "
            "janma nakshatra is the lunar mansion the Moon was in, and it decides the starting point of your "
            "Vimshottari dasha.",
        )),
        Section("Vedic chart or Western natal chart?", (
            Markup('A free natal chart from a Western site uses the tropical zodiac, which is tied to the seasons. '
                   'A Vedic astrology birth chart uses the sidereal zodiac, which is tied to the fixed stars; the two '
                   'differ today by about 24 degrees (the ayanamsa). That is why your Vedic Sun or Moon sign is often '
                   'one sign earlier than the Western one. Neither is a mistake - they are different conventions - but '
                   'dashas, nakshatras, doshas and horoscope matching all require the sidereal chart shown here. If it '
                   'is that difference you came to understand rather than the chart itself, the '
                   '<a href="{url_sidereal}">sidereal birth chart calculator</a> takes the same figures and starts '
                   'from the ayanamsa instead.'),
        )),
        Section("How this birth chart is calculated", (
            "Accuracy is the whole point of a birth chart, so every number on this page comes from the Swiss "
            "Ephemeris - the same high-precision astronomical library used by professional astrology software. No "
            "value is estimated or generated by AI.",
            _ACCURACY_POINTS,
        )),
        Section("How to read the North Indian chart", (
            "The diamond-style chart used across North and West India keeps the houses fixed. The top-centre diamond "
            "is always the first house (lagna), and the houses run anticlockwise from there. The number written inside "
            "each house is the sign number - 1 for Aries (Mesha), 2 for Taurus (Vrishabha) up to 12 for Pisces "
            "(Meena). So if the top diamond shows 5, your ascendant is Leo (Simha).",
            "Planets are shown by short codes: Su (Sun), Mo (Moon), Ma (Mars), Me (Mercury), Ju (Jupiter), Ve (Venus), "
            "Sa (Saturn), Ra (Rahu) and Ke (Ketu). A small R next to a planet means it was retrograde at birth. The "
            "table under the chart lists the exact degree, nakshatra and pada of each planet, so you can cross-check "
            "the chart against any kundali you already have.",
        )),
        Section("Why birth time and place matter", (
            "The ascendant changes sign roughly every two hours and moves about one degree every four minutes, so a "
            "small error in birth time can shift the houses of the whole chart. Use the time written on your birth "
            "certificate or hospital record wherever possible. The Moon moves more slowly - about 13 degrees a day - "
            "so your Moon sign and nakshatra are usually reliable even when the time is approximate.",
            "Place of birth matters because sunrise and the rising sign differ with latitude and longitude. Pick your "
            "birth city from the list; if your town is not listed, choose the nearest city - a distance of 50-100 km "
            "changes the ascendant by well under one degree.",
        )),
        Section("Understanding your dasha timeline", (
            "The Vimshottari dasha system divides life into nine mahadashas (major periods), each ruled by a planet and "
            "lasting between 6 and 20 years, and each mahadasha into nine antardashas (sub-periods). The period you are "
            "born into depends on your janma nakshatra, and the balance left at birth depends on how far the Moon had "
            "travelled through it. The timeline on this page shows every mahadasha with its start and end date, with "
            "your current period highlighted.",
            Markup('Every date in that timeline comes from the Swiss Ephemeris, not from a written interpretation. '
                   'Once you have your chart, you can <a href="{url_matching}">match it with a partner\'s horoscope</a>, '
                   'check <a href="{url_mangal_dosha}">mangal dosha</a> or <a href="{url_sade_sati}">sade sati</a>, or '
                   '<a href="{url_consultation}">ask the AI astrologer</a> a question about it. If you want the whole '
                   'timeline written out year by year, the '
                   '<a href="{url_kundli_report}">detailed kundli report</a> lists what is in it.'),
        )),
    ),
    faqs=(
        ("Is this birth chart really free?",
         "Yes. The chart, planet positions, ascendant, Moon sign, nakshatra and the complete mahadasha timeline are "
         "free, with no sign-up. Only the written PDF reading is paid - ₹{price_kundali_simple} for the concise "
         "report, ₹{price_kundali} for the detailed book."),
        ("How accurate is this online birth chart?",
         "All positions are calculated with the Swiss Ephemeris using the Lahiri ayanamsa, which is accurate to a "
         "fraction of an arc-second for modern dates. The result is only as accurate as the birth time and place you "
         "enter, so use your recorded birth time."),
        ("What if I do not know my exact birth time?",
         "Enter your best estimate, and read the result knowing what an estimate costs. The Moon moves slowly, so "
         "your Moon sign usually survives and the nakshatra usually does. The ascendant does not: across a "
         "ninety-minute window it changes on about three charts in four, taking the house positions and the mangal "
         "dosha verdict with it, and the dasha dates shift by more than a year on a little under half. If you only know "
         "the day, 12:00 noon is a common placeholder - but treat everything except the Moon sign as provisional "
         "until the recorded time turns up."),
        ("Which ayanamsa and house system do you use?",
         "Lahiri (Chitrapaksha) ayanamsa with the sidereal zodiac and whole-sign houses, which is the most widely "
         "followed convention in Indian Vedic astrology. Rahu and Ketu are mean nodes."),
        ("What is the difference between ascendant (lagna) and Moon sign (rashi)?",
         "The ascendant is the zodiac sign rising on the eastern horizon at your birth and forms the first house of "
         "your chart. The rashi is the sign in which the Moon was placed. Both matter: the ascendant describes your "
         "outer life and body, and the Moon sign describes the mind and emotions."),
        ("My town is not in the city list. What should I do?",
         "Choose the nearest listed city. A difference of 50-100 km changes the ascendant by less than one degree, "
         "which does not affect the chart unless the ascendant falls at the very edge of a sign."),
        # Covers the transliterated way this is searched in English - "janam kundali online free", "kundli in
        # English", "janam kundli" - without a second page competing with this one for the same intent.
        ("Is a janam kundali the same thing, and can I read my kundli in English?",
         "Yes to both. Janam kundali, janam kundli, kundli, janma patrika and birth chart are all names for the same "
         "document, and this is the free online version of it in English: the same Lahiri sidereal calculation an "
         "Indian astrologer works from, with the grahas, houses, nakshatra and dasha periods written out in English "
         "beside their Sanskrit names. Nothing on the page has to be read in Hindi or Marathi. If you would rather "
         "read it in one of those, the same calculator is one tap away in the language switcher at the top."),
    ),
)

# The two matching doors point at each other: the same question asked by people who have
# different things to hand.
BY_NAME_LINK = "No birth details? Match by name instead"
BY_DETAILS_LINK = "Have both birth details? Get the full 36-guna match"

MATCHING = PageCopy(
    og_title="Check your match free, all 36 gunas",
    nav_label="Horoscope Matching",
    title="Kundli Matching - Free Kundali Matching for Marriage",
    meta_description=(
        "Free kundali matching: the Ashtakoota guna milan score out of 36, koota by koota, with nadi, "
        "bhakoot and mangal dosha checks. By birth details, or by name."
    ),
    h1="Kundli Matching for Marriage (Kundali Matching)",
    intro=(
        "Match two horoscopes by birth details for the full Ashtakoota guna milan score out of 36, a koota-by-koota "
        "breakdown and a mangal dosha comparison - or, if you do not have birth details, try marriage matching by "
        "name. Free and instant."
    ),
    form_heading="Enter the details of both partners",
    submit_label="Match horoscopes",
    result_heading="Horoscope matching result",
    card_blurb="Ashtakoota guna milan out of 36 with all eight kootas and a mangal dosha comparison - by birth details or by name.",
    product=Product(
        heading="Get the full compatibility report",
        text="Go beyond the score - a detailed, balanced reading of this match based on both charts, as a PDF.",
        button="Get matching report - ₹{price}",
        points=(
            "What each koota result means for this couple in day-to-day life",
            "Strengths of the match and the areas that need understanding",
            "Dosha analysis with traditional remedies where they apply",
        ),
    ),
    sections=(
        Section("What is horoscope matching?", (
            "Horoscope matching - known as kundali matching or guna milan in the north, jataka matching (jathaka "
            "porutham) in the south and patrika matching in Maharashtra - is the traditional Vedic way of checking the "
            "compatibility of two people before marriage. The most widely used method is the Ashtakoota system, which "
            "compares the Moon sign and janma nakshatra of the boy and the girl across eight factors (kootas) and "
            "gives a score out of 36 gunas.",
        )),
        Section("Marriage matching by name", (
            "No birth details to hand? Traditional astrology has a by-name method for exactly this case. Every "
            "nakshatra pada is linked to a starting syllable - the same table families use to choose a baby's name - "
            "so the first sound of a name points to a nakshatra and a Moon sign. Switch the form to \"By name\", type "
            "the two names, and the tool derives the rashi and nakshatra for each name and runs the same 36-point "
            "Ashtakoota comparison.",
            "Name matching is a good first check, and it is the right method when a person was named by their "
            "nakshatra. But many people are not, and a name cannot show the ascendant, Mars or the other planets - "
            "so matching by birth details is always more accurate, and the mangal dosha comparison is only available "
            "there. If a name's first sound fits more than one syllable, the tool asks you to pick the right one.",
        ), anchor="by-name"),
        Section("The eight kootas and their points", (
            "Each koota looks at a different side of married life. Points increase from Varna to Nadi, which reflects "
            "the weight tradition gives to each factor.",
            (("Koota", "Points", "What it weighs"),
         ("Varna", "1", "Outlook and spiritual compatibility"),
         ("Vashya", "2", "Mutual attraction and influence"),
         ("Tara", "3", "Health, fortune and well-being"),
         ("Yoni", "4", "Physical and temperamental compatibility"),
         ("Graha Maitri", "5", "Friendship of the two Moon-sign lords"),
         ("Gana", "6", "Temperament: Deva, Manushya or Rakshasa"),
         ("Bhakoot", "7", "The distance between the two Moon signs"),
         ("Nadi", "8", "Constitution, and the most weighted koota"),
         ("Total", "36", "The full Ashtakoota score")),
        )),
        Section("How to read the guna milan score", (
            "A score of 18 or more out of 36 is traditionally considered acceptable for marriage. This tool groups the "
            "total as follows:",
            ["Below 18 - below average. The match needs a careful, detailed look at both charts.",
             "18 to 24.5 - average. Acceptable, with some areas that need understanding.",
             "25 to 32.5 - good. A well-suited match by traditional standards.",
             "33 and above - excellent."],
            "The total is a starting point, not a verdict. Two results deserve separate attention even when the total "
            "is high: Nadi dosha (0 out of 8 in Nadi) and Bhakoot dosha (0 out of 7 in Bhakoot). Classical texts list "
            "conditions under which these doshas are cancelled - for example when both Moon signs share the same lord - "
            "and the result shows whether such a cancellation applies.",
        )),
        Section("Mangal dosha in horoscope matching", (
            Markup("Alongside guna milan, families usually compare mangal dosha (manglik status) in the two charts. The "
                   "traditional view is that the match is balanced when either both partners have mangal dosha or "
                   "neither has it. The birth-details result shows the status of each partner, the intensity, and "
                   'whether the two charts are considered compatible on this point. For one chart on its own, use the '
                   '<a href="{url_mangal_dosha}">mangal dosha calculator</a>.'),
        )),
        Section("Beyond the score", (
            "Guna milan uses only the Moon's position in both charts. It does not look at the ascendant, the seventh "
            "house, Venus and Jupiter, or the dashas running at the time of marriage, all of which an experienced "
            "astrologer would weigh. Many happy marriages have modest scores, and mutual respect, shared values and "
            "communication matter more than any number. Use the score as one helpful input alongside your own "
            "judgement and your family's.",
            Markup('Guna milan scores the two Moon charts against each other, which means it says nothing '
                   'about either chart on its own. If you have not looked at yours yet, the '
                   '<a href="{url_kundali}">free birth chart</a> gives the lagna, nakshatra and dasha '
                   'timeline that this score is calculated from.'),
        )),
    ),
    faqs=(
        ("How many gunas should match for marriage?",
         "Traditionally at least 18 out of 36 gunas should match. 18 to 24 is considered average, 25 to 32 good and 33 "
         "or more excellent. A score below 18 is a reason to study both charts in more detail, not an automatic "
         "rejection."),
        ("Can I do marriage matching by name only?",
         "Yes. Choose \"By name\" above the form and enter both names. The first syllable of each name is mapped to its "
         "nakshatra and Moon sign using the traditional naming-syllable table, and the same Ashtakoota score out of 36 "
         "is calculated. It is free and needs no birth details."),
        ("Is matching by name as accurate as matching by date of birth?",
         "No. A name gives the right nakshatra only if the person was named according to their birth star. Matching by "
         "birth details uses the Moon's actual position and also compares mangal dosha, so use it whenever the birth "
         "date, time and place are known."),
        ("Can horoscope matching be done without birth time?",
         "Guna milan depends on the Moon's sign and nakshatra, which change slowly, so an approximate time often gives "
         "the same score. However, if the Moon changed nakshatra or sign on that day the score can differ, and the "
         "mangal dosha check needs the ascendant, which requires an accurate birth time."),
        ("What is nadi dosha, and can it be cancelled?",
         "Nadi dosha occurs when both partners have the same nadi (Aadi, Madhya or Antya), giving 0 out of 8 in the "
         "Nadi koota. Classical exceptions exist - for instance when both have the same rashi but different "
         "nakshatras, or the same nakshatra but different rashis. The result indicates when an exception applies."),
        ("Is a low guna milan score a reason to reject a match?",
         "Not by itself. The Ashtakoota score looks only at the Moon. A full compatibility reading also considers the "
         "ascendant, seventh house, Venus, Jupiter and the dashas of both people. Treat the score as guidance rather "
         "than a final decision."),
    ),
    extra={
        "cta_disclaimer":
            "Guna milan is arithmetic: Swiss Ephemeris places both Moons and the eight kootas are scored from that, "
                           "and AI only explains what the score means. A number out of 36 is one input to a marriage decision and not "
                           "a verdict on it. Astrology is a traditional, faith-based practice; use it alongside your own judgement "
                           "and the people involved.",

        "mode_aria": "Matching method", "mode_birth": "By birth details", "mode_name": "By name",
        "name_heading": "Enter both names", "name_boy": "Boy's name", "name_girl": "Girl's name",
        "name_placeholder": "First name, e.g. Rahul", "name_placeholder_girl": "First name, e.g. Priya", "name_submit": "Match by name",
        "name_hint": "Use the first name as it is spoken. English or Devanagari letters both work.",
        "name_note": "Matching by name uses the first syllable of each name to find its nakshatra and rashi. It is a "
                     "quick traditional check - matching by birth details is more accurate and also compares mangal dosha.",
    },
)

MANGAL_DOSHA = PageCopy(
    og_title="Do you have mangal dosha? Check free",
    nav_label="Mangal Dosha",
    title="Mangal Dosha Calculator - Free Manglik Check Online",
    meta_description=(
        "Check mangal dosha free by date of birth: Mars' house from lagna, Moon and Venus, how "
        "strong the dosha is, and which classical cancellations apply."
    ),
    h1="Mangal Dosha Calculator (Manglik Check)",
    intro=(
        "Find out whether your kundali has mangal dosha. We check the position of Mars from your lagna, Moon and "
        "Venus, grade the intensity, and show which traditional cancellation rules apply."
    ),
    form_heading="Enter birth details",
    submit_label="Check Mangal Dosha",
    result_heading="Your Mangal Dosha Result",
    card_blurb="Manglik check from lagna, Moon and Venus with intensity and cancellation rules.",
    extra={
        "buy_detailed": "Get the ₹{price_kundali} full reading",
        "gets_detailed": "35-45 pages on the whole chart rather than Mars alone: the next twenty "
                         "years dated, with career, marriage, money and health taken separately. It "
                         "puts the dosha among everything else in the chart, which is what decides "
                         "how much it actually matters.",
        "cta_disclaimer":
            "Whether Mars sits in one of those houses is calculated by Swiss Ephemeris, and the cancellation rules are "
                           "classical; AI only puts the result into words. About half of all charts show this dosha, so it is not a "
                           "verdict on a marriage. Astrology is a traditional, faith-based practice - for anything medical, legal or "
                           "financial, ask a qualified professional.",
    },
    product=Product(
        heading="Get your Mangal dosha remedy guide",
        text="A calm, practical guide written for your chart - what the dosha means for you and what tradition recommends.",
        button="Get remedy guide - ₹{price}",
        points=(
            "What Mars' placement means in your chart, in plain language",
            "Traditional remedies: mantra, vrat, daan and temple worship",
            "Guidance for horoscope matching when one or both partners are manglik",
        ),
    ),
    sections=(
        Section("What is mangal dosha?", (
            "Mangal dosha - also called manglik dosha, kuja dosha or bhauma dosha - is a condition in a kundali where "
            "Mars (Mangal) occupies the 1st, 2nd, 4th, 7th, 8th or 12th house. Mars is a graha of energy, drive and "
            "assertiveness. In these houses, which relate to self, family, home, spouse and married life, tradition "
            "holds that this fiery energy needs to be understood and balanced within a marriage. A person with this "
            "placement is called manglik.",
            "Mangal dosha is very common - by simple arithmetic Mars sits in one of these six houses in about half of "
            "all charts - and it is not a bad omen. Mars in these houses also gives courage, initiative and "
            "determination.",
        )),
        Section("How this calculator checks for mangal dosha", (
            "Different traditions count the houses from different reference points, so this tool checks all three "
            "commonly used ones, using whole-sign houses:",
            ["From the lagna (ascendant) - considered the strongest.",
             "From the Moon (Chandra lagna).",
             "From Venus (Shukra), the karaka of marriage."],
            "The intensity shown is based on how many of the three references trigger the dosha: low for one, medium "
            "for two and high for all three. Planet positions are calculated with the Swiss Ephemeris and Lahiri "
            "ayanamsa, so the houses shown will match a professionally cast kundali.",
        )),
        Section("When mangal dosha is cancelled or reduced", (
            "Classical texts list several conditions under which mangal dosha is considered cancelled (dosha bhanga) "
            "or much weaker. This tool checks the following and tells you which apply:",
            ["Mars in its own sign (Mesha, Vrishchika) or its exaltation sign (Makara).",
             "Jupiter placed with Mars or aspecting it.",
             "Specific house and sign combinations, such as Mars in the 2nd house in Mithuna or Kanya, or in the 12th "
             "house in Vrishabha or Tula.",
             "Karka (Cancer) or Simha (Leo) lagna, for which Mars is a yogakaraka."],
            "Two further points are widely accepted: when both partners are manglik the doshas are considered to "
            "balance each other, and the effect of Mars is said to soften after the age of 28, when Mars matures. When "
            "a cancellation applies, the result reads as 'dosha present, with mitigating factors' - the placement is "
            "still there, but tradition treats it as far less of a concern.",
        )),
        Section("Mangal dosha and marriage", (
            Markup('In <a href="{url_matching}">horoscope matching</a>, families usually prefer that both partners are '
                   "manglik or that neither is. If only one partner has the dosha, astrologers look at the cancellation "
                   "rules above, the overall strength of both charts and the guna milan score before advising. "
                   "Traditional remedies - such as Mangal mantra japa, Hanuman worship on Tuesdays or a Kumbh vivah "
                   "ceremony - are commonly suggested. A mangal dosha on its own is never a reason to fear marriage."),
            Markup('This check reads one placement out of a whole chart. The '
                   '<a href="{url_kundali}">free birth chart</a> shows where Mars actually sits along with '
                   'everything else, and if the worry behind the question is timing rather than marriage, '
                   '<a href="{url_sade_sati}">sade sati</a> is the period people usually mean.'),
        )),
    ),
    faqs=(
        ("How do I know if I am manglik?",
         "You are considered manglik if Mars is in the 1st, 2nd, 4th, 7th, 8th or 12th house of your kundali. Enter "
         "your birth details above and the calculator checks this from your lagna, Moon and Venus."),
        ("Which houses cause mangal dosha?",
         "The 1st, 2nd, 4th, 7th, 8th and 12th houses. Some traditions leave out the 2nd house; this calculator follows "
         "the widely used six-house rule and shows Mars' exact house so you can apply your own tradition."),
        ("Does mangal dosha end after the age of 28?",
         "Tradition holds that Mars matures at 28 and that the effect of mangal dosha weakens after that age. The "
         "placement in the chart does not change, but many astrologers treat it as much less significant for marriages "
         "after 28."),
        ("Can a manglik marry a non-manglik?",
         "Yes. Astrologers first check whether the dosha is cancelled in the manglik partner's chart and look at the "
         "overall compatibility. Where needed, traditional remedies are suggested before marriage. Many happily "
         "married couples have this combination."),
        ("What does low, medium or high intensity mean here?",
         "It is the number of reference points from which Mars triggers the dosha: one of lagna, Moon and Venus is low, "
         "two is medium and all three is high. Dosha from the lagna is given the most weight."),
        ("If both partners are manglik, is the dosha cancelled?",
         "This is the most common thing people are told, and it is a simplification. The classical "
         "position is that a comparable mangal dosha on both sides cancels much of the concern - "
         "but comparable is the word doing the work. Mars in the seventh from lagna for one person "
         "and in the fourth from the Moon for the other are not the same affliction, and the "
         "matching report compares the two placements rather than ticking a box."),
        ("What are the remedies for mangal dosha?",
         "The traditional ones are the Mangal or Hanuman worship on a Tuesday, the Mangal stotra, "
         "coral worn only if the rest of the chart supports it, and in some traditions a kumbh "
         "vivah before the marriage. None of them is a guarantee and this site will not tell you "
         "one is. What the dosha mostly asks for is the unglamorous thing: not marrying in a hurry "
         "against advice, and settling money and living arrangements before the wedding rather "
         "than after it."),
    ),
)

SADE_SATI = PageCopy(
    og_title="Is Shani's sade sati running for you?",
    nav_label="Sade Sati",
    title="Sade Sati Calculator - Check Shani Sade Sati Dates",
    meta_description=(
        "Free Shani sade sati calculator: whether sade sati is running for your Moon sign, which "
        "phase it is in, and the exact start and end dates."
    ),
    h1="Sade Sati Calculator",
    intro=(
        "Check whether Shani's sade sati is active for you today, which of the three phases you are in, and the exact "
        "dates of your current or next sade sati - calculated from Saturn's real transits."
    ),
    form_heading="Enter birth details",
    submit_label="Check Sade Sati",
    result_heading="Your Sade Sati Result",
    card_blurb="Is Shani's sade sati running for you? Phase, start and end dates from real Saturn transits.",
    extra={
        "buy_detailed": "Get the ₹{price_kundali} full reading",
        "gets_detailed": "35-45 pages on the whole chart rather than Shani alone: every year of the "
                         "next twenty dated for you, with career, marriage, money and health taken "
                         "separately. Your sade sati dates are in it, and so is what the rest of the "
                         "chart does about them.",
        "cta_disclaimer":
            "Saturn's dates come from its real transit, computed by Swiss Ephemeris, and AI writes the explanation "
                           "around them. Sade sati is a period classical texts describe as demanding, not as misfortune, and nothing "
                           "here predicts illness or loss. Astrology is a traditional, faith-based practice; keep professional advice "
                           "for professional questions.",
    },
    product=Product(
        heading="Get your personal Sade Sati guide",
        text="A reassuring, practical guide to your sade sati - what each phase asks of you and how to make the most of it.",
        button="Get Sade Sati guide - ₹{price}",
        points=(
            "What each phase means for your Moon sign",
            "Phase-by-phase dates with practical do's and don'ts",
            "Traditional Shani remedies: mantra, daan and Saturday observances",
        ),
    ),
    sections=(
        Section("What is sade sati?", (
            "Sade sati (literally 'seven and a half') is the period of roughly seven and a half years during which "
            "Saturn (Shani) transits the sign before your Moon sign, your Moon sign itself, and the sign after it. "
            "Saturn takes about two and a half years to cross one sign, and about 29.5 years to go around the zodiac, "
            "so most people experience sade sati two or three times in life.",
            "Because the Moon represents the mind, Saturn's slow passage over it is felt as a serious, reflective "
            "time. Shani is the graha of discipline, responsibility and karma: sade sati is traditionally a period of "
            "hard work, maturity and lasting achievement rather than something to be afraid of. Many people build "
            "careers, homes and families during their sade sati.",
        )),
        Section("The three phases of sade sati", (
            ["Rising phase - Saturn in the 12th sign from your Moon. A time of changes in routine, expenses and "
             "travel; a good period for planning and letting go of what no longer serves you.",
             "Peak phase - Saturn over your Moon sign. The most inward-looking phase, asking for patience, steady "
             "effort and care for your well-being and relationships.",
             "Setting phase - Saturn in the 2nd sign from your Moon. Focus shifts to finances, family and speech; the "
             "lessons of the earlier phases begin to pay off."],
        )),
        Section("How the dates are calculated", (
            "This calculator first finds your Moon sign from your birth details using the Swiss Ephemeris and Lahiri "
            "ayanamsa. It then tracks Saturn's actual sidereal transits and records the date of every sign change. "
            "Saturn turns retrograde for a few months each year, so it often steps back into the previous sign before "
            "moving forward again. That is why a phase may appear as two or more date ranges in the result, and why "
            "there can be a short gap inside a sade sati when Saturn briefly leaves the three-sign zone. Tools that "
            "simply add two and a half years per sign will not show these details.",
            "If sade sati is not running for you today, the result shows the dates of your next one instead.",
        )),
        Section("Making the most of sade sati", (
            "Traditional advice for Shani periods is simple and practical: keep your commitments, work steadily, avoid "
            "shortcuts, respect elders and those who work for you, and live within your means. Common remedies include "
            "reciting the Hanuman Chalisa or Shani mantra, lighting a sesame oil lamp on Saturdays, and giving to "
            "people in need. The effects of sade sati also depend on Saturn's role in your own kundali and the dasha "
            "you are running, so the same transit is experienced very differently by different people.",
            Markup('To see Saturn\'s place in your own chart, create your <a href="{url_kundali}">free birth chart</a>; '
                   'the <a href="{url_rashifal_hub}">daily horoscope</a> for your Moon sign also notes its current sade '
                   "sati status."),
            Markup('Saturn is one graha. If somebody has also told you that Mars is a problem in your chart, '
                   'the <a href="{url_mangal_dosha}">mangal dosha checker</a> settles that separately, with the '
                   'cancellation rules listed. To ask what a particular phase means for your own placements, the '
                   '<a href="{url_consultation}">AI astrologer</a> reads the Swiss Ephemeris chart these dates '
                   'came from.'),
        )),
    ),
    faqs=(
        ("How long does sade sati last?",
         "About seven and a half years - roughly two and a half years for each of the three signs Saturn crosses. The "
         "exact length varies a little because of Saturn's retrograde motion, which is why this calculator shows real "
         "dates rather than round numbers."),
        ("Is sade sati always bad?",
         "No. Sade sati is a period of responsibility, effort and maturity. Many people achieve major, lasting "
         "milestones during it. How it feels depends on Saturn's position in your own kundali and on your running "
         "dasha."),
        ("Is sade sati counted from the Moon sign or the lagna?",
         "From the Moon sign (janma rashi). This calculator works out your Moon sign from your birth details, so you "
         "do not need to know it in advance."),
        ("Why are there several date ranges for the same phase?",
         "Saturn turns retrograde every year and sometimes moves back into the previous sign for a few months before "
         "going forward again. Each entry into a sign is listed separately so the dates are exact."),
        ("How many times does sade sati come in a lifetime?",
         "Saturn takes about 29.5 years to circle the zodiac, so sade sati returns roughly every 30 years. Most people "
         "experience it two or three times."),
        ("What is the difference between sade sati and dhaiya?",
         "Sade sati is Saturn's transit through the 12th, 1st and 2nd signs from the Moon. Dhaiya (small panoti) is the "
         "two-and-a-half-year transit of Saturn through the 4th or 8th sign from the Moon. This page covers sade sati."),
    ),
)

CONSULTATION = PageCopy(
    og_title="Free AI astrologer that reads your own kundli",
    nav_label="AI Astrologer",
    # KEYWORD FIRST, AND THE RIGHT KEYWORD. This said "Free AI Astrology Chat" and never contained the
    # words "AI astrologer" - 135,000 searches a month in India at low competition, with the page
    # already sitting at /ai-astrologer. "astrology ai" is another 74,000 and was absent too. The page
    # was good and aimed at nobody's words.
    title="AI Astrologer Free - AI Astrology On Your Own Kundli",
    meta_description=(
        "AI astrologer, free: ask an astrology AI about your own Swiss Ephemeris kundli - career, "
        "marriage, dasha - in English, Hindi or Marathi. First {free_messages} answers free."
    ),
    h1="Free AI Astrologer - AI Astrology From Your Own Kundli",
    intro=(
        "Enter your birth details and ask the AI astrologer anything about your kundli - career, marriage, your "
        "current dasha, the months ahead. This is an astrology AI that reads your exact Swiss Ephemeris chart "
        "rather than a sun sign, in English, हिंदी or मराठी. Your first {free_messages} questions are free."
    ),
    form_heading="Enter birth details to begin",
    submit_label="Start free chat",
    result_heading="Your consultation",
    card_blurb="Chat with an AI astrologer that reads your own Swiss Ephemeris chart - career, marriage, dasha, "
               "this year. First {free_messages} answers free.",
    sections=(
        Section("How AI astrology works here", (
            "First we calculate your birth chart with the Swiss Ephemeris and the Lahiri ayanamsa - ascendant, all "
            "nine planets, nakshatras, your Vimshottari dasha dates, mangal dosha, sade sati and the current planetary "
            "transits. That calculation is pure astronomy; no AI is involved in it.",
            "The AI astrologer then reads that chart and answers your questions from it. It is instructed to use only "
            "your calculated chart - it never works out positions or dates itself - so every answer points to a real "
            "placement or dasha period in your kundali rather than a general sun-sign forecast.",
        )),
        Section("What you can ask the free AI astrologer", (
            "Everything below is answered from your own Swiss Ephemeris chart, never from your sun "
            "sign alone:",
            ["Career and work: which fields suit your chart, and what the current dasha favours.",
             "Marriage and relationships: what your 7th house, Venus and Moon say about partnership.",
             "Timing: what your current mahadasha and antardasha ask of you, and when they change.",
             "The months ahead: how Jupiter's and Saturn's transits fall from your Moon sign.",
             "Simple remedies: mantras, charity and habits that cost little or nothing."],
            "There is no waiting for an astrologer to come online and no per-minute meter: the chat is available at "
            "any hour. You can write in English, Hindi or Marathi - in Devanagari or in English letters - and the "
            "astrologer replies in the same language.",
        )),
        Section("What it will not do", (
            "The consultation never predicts death, serious illness, accidents or similar events, and it does not "
            "recommend gemstones or paid rituals. For health, legal or financial decisions it will point you to a "
            "qualified professional. Astrology is a traditional faith-based practice; use it for reflection and "
            "guidance alongside your own judgement.",
        )),
        Section("Example questions to ask the AI astrologer", (
            "A chat is only as good as its question. These are questions the astrologer can answer from the "
            "chart the Swiss Ephemeris calculates from your birth details - take one and change it to fit "
            "you. A question that names a part of life and a stretch of "
            "time gets a far better answer than \u201cwhat does my future hold\u201d.",
            ["Which career suits my chart, and is this a good year to change jobs?",
             "When is a good time for marriage according to my kundali?",
             "Which mahadasha am I in now, and what does it ask of me?",
             "Is there mangal dosha in my chart, and does it matter for marriage?",
             "What do Shani's transits over the next two years look like for me?",
             "Is my Moon sign the same as the rashi I have always been told?",
             "Which remedies actually fit my chart, rather than a general list?",
             "Should I buy property this year, or wait for the dasha to change?",
             "What does my 7th house say about the kind of partner who suits me?",
             "Why do predictions from different astrologers disagree so much?"],
            "Ask in English, Hindi or Marathi, in Devanagari or in English letters; the answer comes back in "
            "the language you wrote in.",
        )),
        # QUESTIONS ONLY, since the two packs were withdrawn. Every sentence here used to be about
        # them, and a comparison table of two things nobody can buy is the worst copy on the page -
        # the suite caught the prices still being advertised after the sale stopped.
        #
        # The products are not NAMED here, deliberately: no content file in any language names one.
        # They are described - "the concise Kundali PDF", "the detailed book" - and priced from the
        # catalogue, so a rename or a price change does not need three copy files edited.
        Section("Pricing: your first {free_messages} questions are free, then \u20b9{price_question} each", (
            "Your first {free_messages} questions cost nothing. After that each question is "
            "\u20b9{price_question}, taken from your wallet - you add money once and spend it one question "
            "at a time. There is no subscription, and a balance does not expire.",
            "The reports are sold separately, and neither of them needs a consultation: the concise "
            "Kundali PDF is \u20b9{price_kundali_simple}, and the detailed book - every year of the next "
            "twenty dated for you, with career, marriage, money and health in depth - is "
            "\u20b9{price_kundali}. You can buy a report without asking a question, and ask questions "
            "without buying a report.",
        )),
    ),
    faqs=(
        ("Is the AI astrologer accurate?",
         "Your chart is calculated with the Swiss Ephemeris and Lahiri ayanamsa, the same standard used by "
         "professional astrology software, so positions and dasha dates are exact. The AI only interprets that chart; "
         "it is not allowed to calculate or guess positions or dates."),
        ("Is the astrologer chat really free?",
         "The first {free_messages} questions are free. After that each question costs "
         "\u20b9{price_question} from your wallet, and nothing is taken until you ask one."),
        # REPLACES "what is the difference between the two options?", which was a question about two
        # packs that are no longer for sale. The last sentence is the one that matters to the people
        # who did buy one: what they paid for is still theirs.
        ("Do I get a report with the questions?",
         "No - the questions and the reports are separate now, and you can buy either without the "
         "other. A question is \u20b9{price_question}; the concise Kundali PDF is "
         "\u20b9{price_kundali_simple}, and the detailed book is \u20b9{price_kundali}. If you bought a "
         "question pack before this changed, the report it included is still yours and is waiting on "
         "your account."),
        ("Can I ask in Marathi or Hindi?",
         "Yes. Ask in English, Hindi or Marathi, in Devanagari or in English letters, and the reply comes in the same "
         "language."),
        ("Does it remember my earlier questions?",
         "Yes. Within a consultation the astrologer sees the whole conversation and your chart with every question, so "
         "you can ask follow-up questions naturally."),
        ("Is this a vedic astrologer online, or just a horoscope app?",
         "Neither, quite. A horoscope app gives you the same paragraph as everyone else born in your month. This "
         "reads your own chart: the Swiss Ephemeris computes your exact placements and dasha dates from your "
         "birth details, and the AI answers your questions from that chart rather than from your Sun sign."),
        ("Is this an Indian astrologer or a psychic reader?",
         "It is not a psychic reading and there is no claim of intuition anywhere on this site. Searches for an "
         "indian astrologer and psychic reader usually land somewhere that offers both, so it is worth being "
         "plain: what happens here is arithmetic and explanation. The Swiss Ephemeris calculates the chart, the "
         "AI explains what the placements traditionally mean, and nobody is sensing anything about you."),
        ("What happens to my birth details?",
         "They are used to calculate your chart with the Swiss Ephemeris and to answer your questions. Your name is "
         "never sent to the AI. There is "
         "no account; a cookie keeps track of your free and paid questions."),
    ),
    extra={
        "form_note": "First {free_messages} questions free · no sign-up · your name is never sent to the AI.",
        "noscript": "Please enable JavaScript to use the consultation.",
        "chat_trust": "This chat reads your own chart, computed by the Swiss Ephemeris - not a generic sun-sign "
                      "horoscope. The AI explains that chart; it never works out a position or a date itself.",
        # Gita 2.47, quoted as inspiration and translated honestly. The gloss is marked as ours, because the
        # verse is about action and its fruits and says nothing about astrology - the policy pages hold the
        # same line for the Bhrigu Samhita, and a gloss printed as a translation would be a checkable falsehood.
        "philosophy_verse": "कर्मण्येवाधिकारस्ते - \"yours is the right to action alone.\"",
        "philosophy_gloss": "We read it this way: astrology can show you the path; the decision and the effort "
                            "stay yours.",
        "log_aria": "Conversation", "typing": "The astrologer is reading your chart…",
        "input_label": "Your question", "input_placeholder": "Ask about career, marriage, your dasha, this year…",
        "send": "Send",
        "paywall_heading": "Carry on from your wallet",
        "paywall_text": "Your free questions are used. This conversation stays exactly where it is.",
        "buy_mini": "₹{price_mini}: {mini_messages} more questions",
        "gets_mini": "Just the questions - no report. The quickest way to carry on.",
        "buy_basic": "₹{price_pack}: {pack_messages} questions + report",
        "gets_basic": "The concise Kundali PDF comes with it - your chart, your dashas, your remedies.",
        # THE NUMEROLOGY TIERS: questions only, never a report. A numerology consultation is
        # started from a name and a date, so it cannot cast the chart the Kundali tiers read from.
        "buy_numerology_mini": "₹{price_numerology_mini}: {numerology_mini_messages} more questions",
        "gets_numerology_mini": "Questions only - no report. The quickest way to carry on.",
        "buy_numerology_pack": "₹{price_numerology_pack}: {numerology_pack_messages} more questions",
        "gets_numerology_pack": ("Questions only - no report. The full numerology report is a "
                                 "separate purchase."),
        "buy_premium": "₹{price_premium}: {pack_messages} questions + book",
        "gets_premium": "The full 35-45 page book instead: the next twenty years dated for you, and career, marriage, "
                        "money and health each read in depth.",
        "paywall_notice": "Online payment is launching soon. Your conversation above stays saved in this browser.",
        "chat_disclaimer": "Astrology is a traditional faith-based practice, offered for guidance and reflection. The "
                           "AI does not predict death, illness or accidents. For health, legal or financial decisions "
                           "please consult a qualified professional.",
        "reset": "Start over with different birth details",
        "more_heading": "Free tools",
    },
)

# ---- horoscope (rashifal) pages. {rashi} = "Libra", {latin} = "Tula", {deva} = "तुला", {lord} = "Venus (Shukra)" --------

_RASHIFAL_LABELS = {
        "festivals_heading": "Festival muhurat",
        "more_about_heading": "More about {rashi}",
        "in_english_link": "{rashi} rashi in English - the name, and why it is a Moon sign",
        "sade_sati_link": "{rashi} Sade Sati dates - current, next and last cycle",
      "dhaiya_link": "{rashi} dhaiya - kantak and ashtama shani dates",
        "love_link": "{rashi} love horoscope today - relationships",
        "year_link": "{year} horoscope",
    "period_today": "Today", "period_weekly": "This Week", "period_monthly": "This Month",
    "period_6-months": "Next 6 Months", "period_yearly": "Yearly",
    "rashi_label": "{rashi}", "rashi_sub": "{latin}",  # how a rashi is named in lists: "Libra" + muted "Tula"
    "read_more": "Read the full reading", "updated": "Last updated", "date_label": "Date", "week_label": "Week",
    "hub_link": "Daily horoscope - all signs", "weekly_link": "Weekly horoscope - all signs",
    "rashi_any": "your",   # what {rashi} becomes on a hub about all twelve - see the Hindi table
    "pending_summary": "The written reading is being prepared; the page already shows today's exact planetary facts for {rashi}.",
    "cta_kundali_title": "Not sure which sign is yours?",
    "cta_kundali_text": "A Vedic horoscope is read from your Moon sign, not your Sun sign. Your free birth chart shows "
                        "your Moon sign, nakshatra and ascendant in seconds.",
    "cta_kundali_button": "Create free birth chart",
    "cta_chat_title": "Ask about your own {rashi} chart",
    "cta_chat_text": "Career, marriage, this year - ask our AI astrologer, who reads the exact birth chart the "
                     "Swiss Ephemeris calculates from your details. First {free_messages} answers free.",
    "cta_chat_button": "Chat with the AI astrologer",
    "saturn_heading": "Sade sati and dhaiya status for {rashi}",
    "saturn_link": "Check sade sati from your exact birth details",
    "others_heading": "Other signs", "periods_heading": "All {rashi} horoscopes",
    "others_period_heading": "{period} horoscope for other signs",
    "about_heading": "How this horoscope is made",
    "about_text": "Planet positions, sign changes, retrograde dates, tithi and nakshatra on this page are calculated with "
                  "the Swiss Ephemeris (sidereal zodiac, Lahiri ayanamsa). The written horoscope interprets those "
                  "transits for {rashi} ({latin} rashi) as the Moon sign; it is a general reading, not a personal "
                  "birth-chart reading.",
    "reading_disclaimer": "Astrology is a traditional faith-based practice. This horoscope is a general reading for a "
                          "Moon sign, offered for reflection and guidance only - not a prediction of certain events and "
                          "not a substitute for professional advice. For health, legal or financial matters, please "
                          "consult a qualified professional.",
}

RASHIFAL_HUB = PageCopy(
    og_title="Today's horoscope, all 12 signs",
    nav_label="Horoscope",
    title="Horoscope Today - Free Daily Horoscope for All 12 Zodiac Signs",
    meta_description=(
        "Today's horoscope for all 12 signs on one page, by Vedic Moon sign - written every day from exact "
        "planetary transits. Free daily, weekly and yearly."
    ),
    h1="Horoscope Today - All 12 Signs",
    intro=(
        "Today's horoscope for every zodiac sign, refreshed each morning from the real positions of the planets "
        "counted from your Moon sign. Pick your sign for the full daily reading - always free."
    ),
    card_blurb="Today's horoscope for all 12 signs, plus weekly, monthly and yearly readings - always free.",
    sections=(
        Section("Which sign should I read?", (
            Markup("Vedic horoscopes are written for your Moon sign (rashi) - the sign the Moon occupied when you were "
                   "born - not the Sun sign used in Western horoscope columns. If you do not know it, create your "
                   '<a href="{url_kundali}">free birth chart</a>: it shows your Moon sign, nakshatra and ascendant in '
                   "seconds. If you only know your Western Sun sign, read that too - but the Moon sign is the one "
                   "these readings are calculated for."),
        )),
        Section("How these daily horoscopes are made", (
            Markup("For each sign and period the Swiss Ephemeris gives us the positions of all nine planets, every "
                   "sign change and "
                   "retrograde station inside the period, the Moon's nakshatra and tithi, and Saturn's sade sati and "
                   "dhaiya status - all counted as houses from that sign. The written horoscope interprets exactly "
                   "those facts. It is a general reading for a Moon sign; for guidance from your own chart, try the "
                   '<a href="{url_consultation}">AI astrologer</a>.'),
        )),
    ),
    faqs=(
        ("When is today's horoscope updated?",
         "Every day shortly after midnight Indian time. The date of the reading is printed on every page, along with "
         "the time it was last updated."),
        ("Is this horoscope by Moon sign or Sun sign?",
         "By Moon sign (janma rashi), as is traditional in Indian astrology. Your free birth chart on this site shows "
         "your Moon sign."),
        ("Are the horoscopes free?",
         "Yes - daily, weekly, monthly, six-monthly and yearly horoscopes for all 12 signs are free and always will be."),
        ("How is this different from other horoscope sites?",
         "Every reading starts from calculated planetary positions (Swiss Ephemeris, Lahiri ayanamsa) that are printed "
         "on the page, so you can see what the horoscope is based on."),
    ),
    extra=_RASHIFAL_LABELS,
)

RASHIFAL_WEEKLY = PageCopy(
    nav_label="Weekly Horoscope",
    title="Weekly Horoscope - This Week's Horoscope for All 12 Zodiac Signs",
    meta_description=(
        "Free weekly horoscope for all 12 signs, Monday to Sunday: career, money, love and wellbeing by "
        "Vedic Moon sign, with the week's key dates."
    ),
    h1="Weekly Horoscope - All 12 Signs",
    intro=(
        "This week's horoscope for every sign, Monday to Sunday, written from the week's real planetary movements "
        "counted from your Moon sign. Pick your sign for the full weekly reading."
    ),
    sections=(
        Section("What the weekly horoscope covers", (
            "Each weekly reading looks at the Moon's journey through the week, any planet changing sign or direction "
            "between Monday and Sunday, and where the slow planets - Jupiter, Saturn, Rahu and Ketu - sit from your "
            "sign. It then turns those facts into practical notes on work and money, love and family, and wellbeing, "
            "with the dates that matter.",
            Markup('For a closer view, read <a href="{url_rashifal_hub}">today\'s horoscope</a>; for the bigger '
                   "picture, every sign also has a monthly, six-monthly and yearly horoscope."),
        )),
    ),
    faqs=(
        ("When does the weekly horoscope change?",
         "Every Monday, shortly after midnight Indian time. The week it covers is printed on each page."),
        ("Which days does a week cover?", "Monday to Sunday."),
        ("Is the weekly horoscope by Moon sign?",
         "Yes. Read the sign your Moon was in at birth (your rashi). Your free birth chart shows it."),
    ),
    extra=_RASHIFAL_LABELS,
)

RASHIFAL_RASHI = PageCopy(
    nav_label="{rashi}",
    title="{rashi} Horoscope - Today, Weekly, Monthly and Yearly ({latin} Rashi)",
    meta_description=(
        "{rashi} horoscope today, this week, this month and the year ahead, written from exact planetary "
        "transits for {latin} rashi ({deva}). Free."
    ),
    h1="{rashi} Horoscope",
    intro="Horoscopes for {rashi} ({latin} rashi, {deva}) as the Moon sign. Sign lord: {lord}.",
    faqs=(),
    extra=_RASHIFAL_LABELS,
)

RASHIFAL_READING = PageCopy(
    nav_label="{rashi}",
    title="", meta_description="", h1="", intro="",  # per period, below
    extra={
        **_RASHIFAL_LABELS,
        "title_today": "{rashi} Horoscope Today - {latin} Rashi Daily Horoscope",
        "h1_today": "{rashi} Horoscope Today",
        "meta_today": "Free {rashi} horoscope today: career, money, love, family and wellbeing for {rashi} Moon sign "
                      "({latin} rashi), written from today's exact planetary transits (Swiss Ephemeris, Lahiri). "
                      "Updated every day.",
        "title_weekly": "{rashi} Weekly Horoscope - {latin} Rashi This Week",
        "h1_weekly": "{rashi} Weekly Horoscope",
        "meta_weekly": "Free {rashi} weekly horoscope, Monday to Sunday: career, money, love and wellbeing for {rashi} "
                       "Moon sign ({latin} rashi), with the week's key dates from exact planetary transits. Updated "
                       "every Monday.",
        "title_monthly": "{rashi} Monthly Horoscope - {latin} Rashi This Month",
        "h1_monthly": "{rashi} Monthly Horoscope",
        "meta_monthly": "Free {rashi} monthly horoscope: what this month's planetary transits bring to {rashi} Moon "
                        "sign ({latin} rashi) - career, money, love and wellbeing, with dated sign changes and "
                        "retrogrades. Refreshed every month.",
        "title_6-months": "{rashi} Horoscope for the Next 6 Months - {latin} Rashi Half-Yearly",
        "h1_6-months": "{rashi} Horoscope: Next 6 Months",
        "meta_6-months": "{rashi} horoscope for the next 6 months: career, money, family and wellbeing trends for "
                         "{rashi} Moon sign ({latin} rashi) with every major transit date. Free, refreshed every month.",
        "title_yearly": "{rashi} Yearly Horoscope - {latin} Rashi for the Next 12 Months",
        "h1_yearly": "{rashi} Yearly Horoscope",
        "meta_yearly": "{rashi} yearly horoscope: the next 12 months for {rashi} Moon sign ({latin} rashi) - career, "
                       "money, love, wellbeing, sade sati status and all major transit dates. Free, refreshed every "
                       "month.",
    },
)

KUNDLI = PageCopy(
    nav_label="Free Kundli",
    # THE MEASURED PHRASES, December 2026: "kundli by date of birth free" 8,100 a month and "make
    # free kundali online" 5,400. The old title led with "Free Kundli (Kundali) Online", which is
    # close to the second and misses the first entirely - and the first is the bigger one.
    title="Free Kundli by Date of Birth - Make Kundali Online",
    meta_description=(
        "Make your free kundli online by date of birth: lagna, Moon sign, nakshatra, all nine grahas "
        "and your Vimshottari dasha dates. Swiss Ephemeris, Lahiri, no sign-up."
    ),
    h1="Free Kundli by Date of Birth (Kundali / Janam Patrika)",
    intro=(
        "Put your birth date, time and city in below and your kundli is drawn in a second - the lagna, "
        "the Moon sign and its nakshatra, where all nine grahas sit, and the dasha you are running now. "
        "It is the same calculation a careful astrologer does by hand, from the Swiss Ephemeris and the "
        "Lahiri ayanamsa. Underneath the chart, this page explains how to read what you are looking at - "
        "and if you would rather have it explained to you, the free AI kundli reading answers questions "
        "about this exact chart."
    ),
    sections=(
        Section("What a kundli actually is", (
            "A kundli is a map of the sky at the moment and place you were born - not a prediction, and "
            "not a personality test. Twelve houses, twelve rashis, nine grahas, and the question of which "
            "graha was standing in which house from where you were.",
            "The word is the same thing as kundali, janam kundali, janam patrika and horoscope chart; "
            "different regions and different languages simply spell it differently. A Marathi speaker "
            "says patrika, a Hindi speaker says kundli, and the diagram is identical.",
            "Everything in it comes from three facts: the date, the clock time, and the place. The date "
            "fixes where the slow grahas were. The place and the time together fix the lagna - which "
            "sign was climbing over the eastern horizon - and the lagna is what turns a sky map into "
            "YOUR chart. Two people born the same day in the same city a few hours apart share almost "
            "every graha position and have different charts, because the houses have rotated underneath.",
        )),
        Section("How to make your kundli here (kundli kaise banaye)", (
            "Type the birth date. Type the time as exactly as you know it - from a birth certificate, a "
            "hospital record, or a family member who remembers. Pick the city. That is all of it; there "
            "is nothing to sign up for and nothing to pay.",
            "If the time you have is written on a certificate, use that even if the family remembers "
            "something different: a certificate is written down within hours, and memory drifts by "
            "decades. If you have a range - 'some time in the morning' - read the section below on what "
            "a kundli can still tell you without the hour, because the honest answer is a lot, but not "
            "everything.",
        )),
        Section("How to read a kundli (kundli kaise dekhe)", (
            "Start at the lagna, marked as the first house. In the North Indian diagram the first house "
            "is the diamond at the top centre and the houses run anticlockwise; in the South Indian "
            "diagram the twelve rashis are in fixed boxes and the lagna is marked where it falls. Both "
            "show the same chart - only the drawing convention differs, which is why a chart from one "
            "astrologer can look nothing like a chart from another and be identical.",
            "Then find the Moon. In Vedic astrology the Moon's rashi is the one people mean when they "
            "say 'my rashi', and it is the Moon's nakshatra that sets your whole dasha sequence. If you "
            "only ever learn two things from your kundli, learn your Moon sign and your nakshatra.",
            "Then read house by house: the first house is you and your body, the second money and "
            "speech and family, the third effort and siblings, the fourth home and mother, the fifth "
            "children and learning, the sixth work and illness and debt, the seventh marriage and "
            "partnership, the eighth change and inheritance, the ninth fortune and father and belief, "
            "the tenth career, the eleventh gains and friends, the twelfth expense and sleep and "
            "release. A graha in a house colours the matters of that house.",
            "Finally look at the dasha. The Vimshottari dasha divides a life into periods ruled by each "
            "graha in turn, starting from where the Moon was in its nakshatra at your birth. It is the "
            "reason two people with similar charts can be living very different years.",
        )),
        Section("Reading your kundli without a birth time", (
            "A great many people know the date and the city and not the hour, and the two usual answers "
            "are both bad: refuse them a chart, or quietly assume noon and hand them a lagna, houses "
            "and dasha dates that are fiction.",
            "What survives a missing time is more than people expect. The Sun's rashi is safe unless "
            "you were born on the day it changed sign. Jupiter and Saturn move far too slowly for a day "
            "to matter. The Moon's rashi is safe on about three days in five - the Moon covers thirteen "
            "degrees a day, so on the other two it crosses a boundary and the answer genuinely depends "
            "on the hour.",
            "What does not survive is the lagna, every house, everything counted from a house, and the "
            "dasha dates. The lagna changes every two hours. The dasha balance is read from the Moon's "
            "exact degree, and a day of doubt moves the dates by years. We do not approximate those "
            "here: a dasha that is 'probably about right' is exactly the kind of thing somebody plans "
            "around.",
        )),
        Section("Kundli, kundali, patrika: one chart, many names", (
            "Searching for 'kundli' and 'kundali' and 'janam patrika' gets you the same thing. The "
            "North says kundli, Maharashtra says patrika, formal Sanskrit-leaning writing says kundali, "
            "and an English-medium school taught you to call it a birth chart.",
            "There is one real distinction worth knowing, and it is not about the spelling: the Vedic "
            "chart is SIDEREAL and the Western horoscope is tropical. They disagree by about 24 degrees "
            "today, which is most of a sign - and that is why your Indian rashi is usually the sign "
            "before your Western sun sign. Neither is a mistake; they measure from different starting "
            "points.",
        )),
        Section("The twelve houses, in the order you will actually use them", (
            "First house (lagna): the body, the temperament, how you come across before you speak. The "
            "sign here and its lord matter more than any single graha anywhere else in the chart.",
            "Second: money already earned, speech, food, and the family you were born into. Third: "
            "effort, courage, younger siblings, short journeys, and the hands. Fourth: mother, home, "
            "land, vehicles, and the state of mind you return to when nothing is happening.",
            "Fifth: children, learning, intelligence, and whatever you do purely because you want to. "
            "Sixth: illness, debt, enemies, daily work, and competition - a difficult house to have "
            "crowded and a very good one to have a strong graha fighting in. Seventh: marriage, the "
            "business partner, and open dealings with other people.",
            "Eighth: inheritance, insurance, the hidden, surgery, and change you did not choose. "
            "Ninth: fortune, the father, the teacher, long journeys and what you actually believe. "
            "Tenth: career, standing, and what people say you do.",
            "Eleventh: gains, income from work, elder siblings, and the networks that bring both. "
            "Twelfth: expense, sleep, foreign places, hospitals and whatever you let go of.",
        )),
        Section("The nine grahas and what each one governs", (
            "Surya (Sun): the father, authority, the spine, confidence, government. Chandra (Moon): the "
            "mother, the mind, the way you take things, and the rashi Indian astrology calls yours.",
            "Mangal (Mars): energy, property, courage, brothers, surgery, accidents. Budha (Mercury): "
            "speech, trade, calculation, nerves, and the ability to put a thing in words. Guru "
            "(Jupiter): wisdom, teachers, children, wealth that lasts, and the single most protective "
            "graha in the chart.",
            "Shukra (Venus): marriage, comfort, art, vehicles, and what you find beautiful. Shani "
            "(Saturn): discipline, delay, labour, old age, and the lessons that arrive slowly and do "
            "not leave. Rahu and Ketu, the two nodes: Rahu for hunger, foreign things and sudden rise; "
            "Ketu for detachment, research and the thing you are strangely good at without trying.",
            "Retrograde matters and is marked in your chart. A retrograde graha is not 'bad' - it is "
            "turned inward, and classical texts treat it as strong in its own peculiar way.",
        )),
        Section("Dasha: why your chart and your year are different questions", (
            "A kundli is fixed at birth and never changes. What changes is which graha is currently "
            "running the show, and that is the Vimshottari dasha - 120 years divided between the nine "
            "grahas in a fixed order, starting from the nakshatra the Moon occupied when you were born.",
            "Each mahadasha runs for a set number of years - Venus 20, Saturn 19, Jupiter 16, Rahu 18, "
            "Mercury 17, Moon 10, Ketu 7, Mars 7, Sun 6 - and divides into antardashas in the same "
            "proportion. The combination of the two is why a strong chart can have a flat decade and a "
            "difficult chart a very good one.",
            "This is also why a birth time matters so much. The dasha balance at birth comes from how "
            "far the Moon had travelled through its nakshatra, and an hour's error can move every date "
            "in the sequence by months.",
        )),
        Section("What this free kundli includes", (
            "The lagna and its degree. The Moon's rashi and nakshatra with its pada. All nine grahas "
            "with their rashi, degree, nakshatra and whether they are retrograde. The house each graha "
            "falls in. Your Vimshottari dasha, with the mahadasha and antardasha you are running now "
            "and the dates they change. Mangal dosha and sade sati, checked rather than asserted.",
            "It is calculated, not generated. The positions come from the Swiss Ephemeris, the same "
            "astronomical library professional astrology software uses, with the Lahiri ayanamsa Indian "
            "panchangs follow. No AI is involved in any number on this page.",
        )),
    ),
    faqs=(
        ("Is this kundli really free?",
         "Yes, and there is nothing to sign up for. The chart, the dasha dates, the mangal dosha and "
         "sade sati checks are all free and always will be. The paid report is a separate, longer "
         "written document; you never need it to see your chart."),
        ("What if I do not know my birth time?",
         "You will still get your Sun sign, the slow grahas, and your Moon sign on about three days in "
         "five. You will not get a lagna, houses or dasha dates, because without the hour those are "
         "guesses - and we would rather tell you that than print something that looks certain."),
        ("Which kundli style do you draw, North or South Indian?",
         "The chart is the same either way; only the diagram differs. What matters is the positions, "
         "and those are listed in a table as well, so nothing depends on reading a diagram."),
        ("Why is my rashi different from my Western sun sign?",
         "Because this is the sidereal zodiac and the Western horoscope is tropical. They differ by "
         "about 24 degrees, which is most of a sign, so Indian astrology usually puts you in the sign "
         "before the Western one."),
        ("Can I use this kundli for marriage matching?",
         "Yes. The matching tool takes both charts and gives the Ashtakoota score out of 36, koota by "
         "koota, with the nadi, bhakoot and mangal dosha checks shown rather than folded into a total."),
    ),
    form_heading="Your birth details",
    submit_label="Make my kundli",
    result_heading="Your kundli",
    card_blurb="Your full Vedic birth chart from date, time and place - free.",
    product=Product(
        heading="Have this kundli read for you (PDF)",
        text="A written reading of this exact kundli, built from your own placements rather than your "
             "rashi, and delivered as a PDF you can keep. Two depths, depending on how much you want.",
        points=(
            "What your lagna, Moon sign and graha placements say about temperament and work",
            "The mahadasha and antardasha you are running now, with the dates they change",
            "Remedies that follow from this chart rather than a list everybody gets",
        ),
    ),
    # THE SAME TOOL, so the same buy labels, field placeholders and download strings. Copied by
    # reference rather than retyped: two sets of words for one upsell is two places to keep right, and
    # the one that gets forgotten is whichever page somebody is not looking at.
    extra=KUNDALI.extra,
)


SIDEREAL = PageCopy(
    nav_label="Sidereal Chart",
    title="Free Sidereal Birth Chart Calculator (Lahiri Ayanamsa)",
    meta_description=(
        "Calculate your free sidereal birth chart in seconds. Lahiri ayanamsa, Swiss Ephemeris precision: "
        "rising sign, Moon sign, nakshatra, grahas and dasha dates."
    ),
    h1="Free Sidereal Birth Chart Calculator",
    intro=(
        "Most people arrive here after noticing something that doesn't add up: a Western horoscope says one Sun "
        "sign, an Indian astrologer says the one before it. A sidereal birth chart is what explains that gap. "
        "Put your birth date, time and city in below and you'll get the sidereal positions of all nine grahas, "
        "your rising sign, your Moon sign with its nakshatra, and your Vimshottari dasha dates. Free, no sign-up, "
        "and not one figure on the page is estimated."
    ),
    form_heading="Enter birth details",
    submit_label="Calculate sidereal chart",
    result_heading="Your sidereal birth chart",
    card_blurb="Sidereal chart on the Lahiri ayanamsa: rising sign, Moon sign, nakshatra, all nine grahas and your dasha dates.",
    product=Product(
        heading="Have this sidereal chart read for you (PDF)",
        text="A written reading of this exact chart, built from your own placements rather than your Sun sign, and "
             "delivered as a PDF you can keep. Two depths, depending on how much you want.",
        points=(
            "What your rising sign and graha placements say about temperament and work",
            "Which mahadasha and antardasha you're in now, with the dates",
            "Remedies that fit this chart rather than a generic list",
        ),
    ),
    extra={
        "cta_disclaimer":
            "The chart is calculated, the reading is written. Swiss Ephemeris works out every degree and every "
            "dasha date, and AI turns that finished chart into plain language. Astrology is a traditional "
            "faith-based practice, offered here for reflection, so take health, legal or money decisions to a "
            "qualified professional.",
        "download_button": "Download chart PDF - free",
        "download_text": "About five A5 pages you can print: your birth details, the rising sign and nakshatra "
                         "summary, both charts (lagna and navamsa), the full graha table with degrees, plus "
                         "mangal dosha, sade sati and your current dasha. No sign-up. There's no AI anywhere in "
                         "it either, because every value is computed by the Swiss Ephemeris rather than "
                         "interpreted. If you want to know what it means, the Simple report "
                         "(₹{price_kundali_simple}) adds a written reading and the Detailed book "
                         "(₹{price_kundali}) adds dated timelines and remedies.",
        "download_working": "Preparing your PDF…",
        "download_busy": "The PDF couldn't be prepared just now, because the server is printing something else. "
                         "Try again in a minute. The chart on this page stays free to read.",
        "download_limit": "Several chart PDFs have already been prepared from this connection in the last hour. "
                          "Please try a little later. The chart on this page stays free to read.",
        "download_failed": "The download couldn't be started. Check your connection and try again. The chart on "
                           "this page stays free to read.",
        "buy_simple": "Get the ₹{price_kundali_simple} report",
        "gets_simple": "A short PDF: this chart, your dasha periods, your remedies.",
        "buy_detailed": "Get the ₹{price_kundali} book",
        "gets_detailed": "35-45 pages, ready to print and bind. Every year of the next twenty dated for you, with "
                         "career, marriage, money and health each read properly.",
    },
    sections=(
        Section("What a sidereal birth chart is", (
            "A sidereal birth chart maps the sky against the fixed stars, which is where the word comes from: "
            "sidus, Latin for star. Your grahas are placed by where they actually sat among the constellations "
            "at the moment you were born, not by where the seasons were.",
            "That's the zodiac Indian astrology has used for a couple of thousand years, so a sidereal chart and "
            "a Vedic kundali are the same object under two names. Jyotish, Vedic astrology, sidereal astrology: "
            "the labels differ by tradition and by continent, and the underlying chart doesn't.",
        )),
        Section("Why your sidereal sign is usually one sign back", (
            "Because the two zodiacs have drifted apart. Tropical astrology fixes 0 degrees Aries to the spring "
            "equinox, and the equinox itself creeps backwards through the constellations at roughly one degree "
            "every 72 years. Sidereal astrology keeps 0 degrees Aries pinned to the stars instead.",
            "In 2026 the gap is about 24 degrees and 13 minutes. That's most of a sign, which is why a Sun at 12 "
            "degrees tropical Leo lands at 17 degrees sidereal Cancer. Most people move back one sign. Anyone "
            "born in roughly the last six days of a tropical sign usually doesn't move at all.",
            "Here's the thing: nothing about the sky changed. Only the ruler being held up against it did.",
        )),
        Section("Sidereal or tropical: is one of them wrong?", (
            "Neither is wrong, and treating this as a contest is the fastest way to misunderstand both. They're "
            "two conventions for measuring the same positions, and each has a body of practice built on top of "
            "it that assumes its own measurement.",
            "What matters is that you can't mix them. Nakshatras, Vimshottari dasha, mangal dosha and guna milan "
            "were all worked out on sidereal positions, so feeding them a tropical chart produces answers that "
            "look plausible and are quietly wrong by nearly a sign. If you're reading Indian astrology, you want "
            "the sidereal chart. If you're reading a Western transit report, you want the tropical one.",
        )),
        Section("Which ayanamsa this calculator uses, and why it matters", (
            "This page uses Lahiri, which is the ayanamsa the Indian government's calendar reform committee "
            "settled on and the one almost all Indian astrologers work with. The ayanamsa is just the size of "
            "that gap between the two zodiacs, and different schools measure it slightly differently.",
            "The disagreements are small but they aren't nothing. Raman and Krishnamurti sit within about a "
            "degree of Lahiri, and a degree is enough to move a planet sitting near a boundary into the next "
            "nakshatra, which changes the pada and can shift a dasha start date by months. So when a chart you "
            "got elsewhere disagrees with this one by a fraction of a degree, the ayanamsa is usually the reason "
            "rather than a mistake by either side.",
        )),
        Section("How this sidereal chart is calculated", (
            "Every position on this page comes from the Swiss Ephemeris, the same high-precision astronomical "
            "library professional astrology software is built on. Positions are computed for your exact "
            "timestamp and coordinates, then the Lahiri ayanamsa is subtracted to give sidereal longitudes. "
            "Nothing is rounded to a sign and nothing is looked up in a table.",
            "No part of that calculation is done by AI, and it's worth being precise about why that distinction "
            "matters: astronomy is deterministic, so a calculation either is right or isn't, and the Swiss "
            "Ephemeris is how you make sure it is. AI is used on this site only to write interpretations of a "
            "chart that has already been computed.",
            _ACCURACY_POINTS,
        )),
        Section("Reading the chart you get back", (
            "Start with three values, because they carry most of the weight. The rising sign (lagna) is the sign "
            "that was climbing over the eastern horizon at your birth, and it sets the whole house layout. The "
            "Moon sign (rashi) is what Indian horoscope columns are actually written for, which surprises people "
            "who expect their Sun sign. The nakshatra is the lunar mansion the Moon occupied, and it decides "
            "where your dasha sequence starts.",
            "Most people don't realise the rashi and the lagna are different things, and that's usually the "
            "first question after a chart appears. Under the chart you'll find a table with each graha's exact "
            "degree, its nakshatra and its pada, so you can check this against any kundali you already have "
            "rather than take it on trust.",
        )),
        Section("Why the birth time matters more than people expect", (
            "The rising sign moves about one degree every four minutes, so it changes sign roughly every two "
            "hours. A birth time that's out by fifteen minutes can leave every house in the chart correct or "
            "shift the lot, depending on how close you were born to a boundary.",
            "Use the time on a birth certificate or hospital record if you can get it. The Moon is far more "
            "forgiving, at about 13 degrees a day, so your Moon sign and usually your nakshatra survive an "
            "approximate time even when the houses don't. Place matters too, though less than people fear: "
            "picking a city 50 to 100 km from your actual town moves the rising sign by well under a degree.",
        )),
        Section("What a sidereal chart won't tell you", (
            "It won't tell you what will happen. A sidereal birth chart is a record of positions and the "
            "periods that follow from them, and the reading built on top of it is interpretation within a "
            "tradition, which is a different kind of claim from the astronomy underneath.",
            "Traditions also disagree with each other on real points, including which ayanamsa is correct and "
            "how much weight a divisional chart deserves, and anyone telling you those questions are settled is "
            "overselling. What you can rely on here is the arithmetic. Calculate your free Vedic astrology chart above, "
            "download the PDF if you want it on paper, or have the reading written if you'd rather someone "
            "walked you through what the placements mean.",
        )),
    ),
    faqs=(
        ("Is a sidereal birth chart the same as a Vedic birth chart?",
         "Yes. Vedic astrology has always used the sidereal zodiac, so a Vedic kundali and a sidereal chart are "
         "the same chart described in different vocabularies. You'll see the same thing called a Jyotish chart, "
         "a janam kundali or a janam patrika."),
        ("Is this the same thing as a free Vedic birth chart?",
         "Yes, and the different names cause more confusion than the astrology does. A free Vedic astrology "
         "chart, a janam kundali and a sidereal birth chart are one calculation described three ways. This page "
         "gives you all of it at no cost: rising sign, Moon sign with its nakshatra, every graha at its exact "
         "degree, and your dasha dates. What costs money is somebody writing about what it means, never the "
         "chart itself."),
        ("Why is my sidereal Sun sign different from my Western one?",
         "Because the tropical zodiac is anchored to the spring equinox and the sidereal one to the stars, and "
         "the two have drifted about 24 degrees apart by 2026. That's most of a sign, so most people's Sun moves "
         "back one. If you were born in the last few days of a tropical sign, it often doesn't move."),
        ("Which ayanamsa should I use?",
         "Lahiri, unless you have a specific reason not to. It's the Indian standard and what this page uses. "
         "Raman and Krishnamurti differ from it by under a degree, which rarely changes a sign but can move a "
         "graha sitting near a nakshatra boundary and shift dasha dates."),
        ("Do I need my exact birth time for a sidereal chart?",
         "For the houses, yes, as close as you can get: the rising sign moves a degree every four minutes. For "
         "your Moon sign and nakshatra an approximate time is usually fine, because the Moon only covers about "
         "13 degrees a day."),
        ("Is this sidereal birth chart calculator free?",
         "The chart is free and so is the printable PDF, with no account and no email needed. The written "
         "interpretations are the paid part, and the calculation behind them is the same Swiss Ephemeris "
         "computation you get for nothing here."),
        ("Does sidereal astrology use the same houses as Western astrology?",
         "Usually not. This chart uses whole-sign houses, where the rising sign is the first house and each "
         "following sign is the next, which is the standard Indian approach. Western charts more often split the "
         "houses unevenly using Placidus, so a planet can sit in different house numbers in the two systems "
         "even when its degree is identical."),
    ),
)

RASHI_IN_ENGLISH = PageCopy(
    nav_label="{latin} in English",
    title="{latin} Rashi in English is {sign} - Moon Sign, Not Sun Sign",
    meta_description=(
        "{latin} rashi ({deva}) is {sign} in English. But a rashi is your MOON sign, and a western {sign} "
        "horoscope is written for the Sun. Check free."
    ),
    h1="{latin} Rashi in English is {sign}",
    intro="{latin} rashi ({deva}) is called {sign} in English. That is the short answer - but it is worth "
          "knowing what the two words actually refer to, because they are usually not the same thing.",
    faqs=(
        ("Is {latin} rashi the same as {sign}?",
         "The name is the same; what it describes usually is not. {latin} rashi is where the MOON was when "
         "you were born, which is what Vedic astrology reads. A western {sign} horoscope is written for the "
         "SUN. Both are real, and they agree for roughly one person in twelve."),
        ("Why does my {sign} horoscope not match my {latin} rashifal?",
         "Because they are about different planets, and often about different signs. If your Moon is in "
         "{latin} your rashifal is yours; your Sun may well be in another sign entirely."),
        ("How do I know my rashi for certain?",
         "From your birth date, exact time and place - the Moon moves about one sign every two and a half "
         "days, so the time matters. The free birth chart works it out in seconds."),
    ),
    extra={
        "answer_heading": "The short answer",
        "difference_heading": "Moon sign, not sun sign",
        "difference_text": "A rashi is the sign the MOON was in at your birth. The {sign} you read about in "
                           "a newspaper column is a SUN sign. They carry the same twelve names, which is why "
                           "they are so easily confused, and they point at the same sign for about one "
                           "person in twelve. If you have been reading {sign} horoscopes because somebody "
                           "told you {latin} is {sign}, you may have been reading somebody else's.",
        "today_heading": "Today for {rashi}",
        "today_missing": "Today's reading is being prepared.",
        "more_link": "All {rashi} horoscopes",
        "chart_heading": "Not sure which rashi is yours?",
        "chart_text": "Your birth date, exact time and place settle it - free, in seconds.",
        "chart_button": "Create free birth chart",
        "chat_heading": "Ask about your own {rashi} chart",
        "chat_text": "Our AI astrologer reads the chart the Swiss Ephemeris calculates from your details.",
        "chat_button": "Chat with the AI astrologer",
    },
)

SADE_SATI_RASHI = PageCopy(
    nav_label="Sade Sati",
    title="{sign} Sade Sati Dates - Current, Next and Last Cycle",
    meta_description=(
        "Sade Sati for {sign} ({latin} rashi): exact start and end dates for the current, next and previous "
        "cycle, and the three phases, from Shani's transits."
    ),
    h1="Sade Sati for {sign} ({latin} Rashi)",
    intro="Sade Sati is the roughly seven and a half years Shani spends in three signs around your Moon "
          "sign: the twelfth from it, the sign itself, and the second from it. The dates below are for "
          "{latin} rashi as the MOON sign - if your Moon is elsewhere, this is not your cycle.",
    faqs=(
        ("Is Sade Sati always bad for {sign}?",
         "No. Shani is slow and asks for work, patience and honesty, and the years are usually demanding "
         "rather than ruinous. What it touches depends on your whole chart - which houses Shani rules for "
         "you, where it sits at birth, and which dasha is running - not on your rashi alone."),
        ("Why do two websites give different Sade Sati dates for {sign}?",
         "Because Shani retrogrades. It crosses into a sign, turns back for a few months, and crosses "
         "again, so a phase has a first entry and a final exit with gaps between them. Some tables print "
         "the first crossing and some the last. The dates here come from the real transits, and where "
         "Shani returned to a sign the page says so."),
        ("What are the three phases?",
         "Rising, while Shani is in the twelfth sign from your Moon; peak, while it passes over your Moon "
         "sign; and setting, while it is in the second. Each runs about two and a half years, longer when "
         "Shani retrogrades back into that sign."),
        ("How do I know my Moon sign is {latin}?",
         "From your birth date, exact time and place. The Moon changes sign about every two and a half "
         "days, so the time matters. The free birth chart works it out."),
    ),
    extra={
        # THE DHAIYA SECTION, with an anchor the year hub links to. This page explained sade sati
        # and never mentioned a dhaiya, so four of the eight signs with a Shani affliction in 2027
        # were being sent to a page about a condition they do not have.
        "dhaiya_heading": "Dhaiya: kantak shani and ashtama shani",
        "dhaiya_intro": (
            "A dhaiya is the shorter Shani transit, about two and a half years, and it is not sade "
            "sati. Where sade sati is Shani crossing the twelfth, first and second houses from your "
            "Moon sign over roughly seven and a half years, a dhaiya is Shani in one house alone: "
            "the fourth, called kantak shani, or the eighth, called ashtama shani. Many people "
            "arrive looking for sade sati and in fact have one of these.",
            "The fourth house is home, land and a parent, so kantak shani is felt there - expense "
            "and obstruction around property, or a parent needing care at an inconvenient moment. "
            "The eighth is long-standing complaints, loans and other people's money, so ashtama "
            "shani tends to raise the thing you have been meaning to deal with. Neither is a "
            "punishment and neither is a prediction of disaster.",
            "What they ask for is the same as sade sati asks for, and it is unglamorous: work "
            "finished on the day it was promised, debts paid on the agreed date, health attended to "
            "early rather than when it becomes convenient, and no borrowing against an outcome you "
            "have been promised but not given.",
        ),
        "dhaiya_kantak": "kantak shani, Shani in your fourth house",
        "dhaiya_ashtama": "ashtama shani, Shani in your eighth house",
        "dhaiya_this_year": "In {year}, {rashi} has {kind}:",
        "dhaiya_none": "No dhaiya applies to {rashi} in {year}.",
        "dhaiya_span": "{start} to {end}",
        "status_running": "Sade Sati IS running for {rashi} right now - the {phase}.",
        "status_clear": "Sade Sati is NOT running for {rashi} at the moment. The next one is below.",
        "phase_between": "cycle is running, with Shani briefly retrograded out of the three signs",
        "phase_rising": "Rising phase (Shani in the 12th from the Moon)",
        "phase_peak": "Peak phase (Shani over the Moon sign)",
        "phase_setting": "Setting phase (Shani in the 2nd from the Moon)",
        "heading_current": "The cycle running now",
        "heading_next": "The next cycle",
        "heading_previous": "The last cycle",
        "th_phase": "Phase", "th_from": "From", "th_to": "To",
        "returns_note_one": "Shani left this sign and came back once, which is why this phase runs longer "
                            "than two and a half years.",
        "returns_note": "Shani left this sign and came back {n} times, which is why this phase runs longer "
                        "than two and a half years.",
        "what_heading": "What Sade Sati actually is",
        "what_text": "Shani takes about twenty-nine and a half years to go round the zodiac and about two "
                     "and a half to cross one sign. Sade Sati is the stretch when it is in the three signs "
                     "around your Moon - roughly seven and a half years, once every twenty-nine or so. It "
                     "is a transit, not a verdict: it marks years that ask for patience and plain dealing.",
        "source_note": "Dates computed from Shani's sidereal longitude with the Swiss Ephemeris, Lahiri "
                       "ayanamsa, in IST. Boundary days can differ by a day between panchangs.",
        "calc_heading": "Check it against your own chart",
        "calc_text": "The calculator uses your Moon sign from your birth details, not a sign you were told.",
        "calc_button": "Free Sade Sati calculator",
        "chat_heading": "Ask what it means for your {rashi} chart",
        "chat_text": "Our AI astrologer reads the chart the Swiss Ephemeris calculates from your details - "
                     "where Shani sits for you, not a general rule.",
        "chat_button": "Chat with the AI astrologer",
        "rashifal_link": "All {rashi} horoscopes",
    },
)

RASHIFAL_YEAR_HUB = PageCopy(
    og_title="Rashifal {year}: all 12 rashis",
    nav_label="Rashifal {year}",
    # "rashifal 2027" and "horoscope 2027" are the terms; the Hinglish rashi names lead on the CARDS
    # below rather than in the title, because this page answers "2027" and the cards answer "my sign".
    title="Rashifal {year}: Yearly Horoscope {year} for All 12 Rashis",
    meta_description=(
        "Rashifal {year} for all 12 rashis: Shani, Guru and Rahu-Ketu with exact dates, the year's "
        "eclipses, and what each transit means from your Moon sign."
    ),
    h1="Rashifal {year}: Horoscope {year} for Every Rashi",
    intro=(
        "The year ahead for all twelve rashis, starting with the part that is true before anybody "
        "writes a word: where the slow grahas stand in {year} and when they move. Pick your rashi "
        "for the full reading."
    ),
    faqs=(
        ("Is this horoscope {year} based on my Moon sign?",
         "Yes. Everything here is counted from the rashi as the Moon sign, which is what Vedic "
         "astrology reads - not the Sun sign a newspaper column uses."),
        ("Which transits matter most in {year}?",
         "Shani and Guru, because they are slow enough for a year to be about them. Rahu and Ketu "
         "move slowly too. The fast grahas change sign too often to say anything about a year."),
        ("Are the eclipse dates here the ones visible from India?",
         "The list gives every eclipse of the year and says which are visible from India, because "
         "most are not. A penumbral lunar eclipse is listed and labelled: the Moon dims very "
         "slightly and sutak is not observed for one."),
        # SIX MORE, TAKING THE HUB TO NINE. Written for what people actually search in the weeks
        # before a year starts: who has sade sati, when Shani and Guru change sign, which months
        # suit a wedding. The sign names in the sade sati and dhaiya answers are checked against
        # the engine by a test, so this copy cannot quietly outlive the transit it describes.
        ("Which signs have sade sati in {year}?",
         "Mesh, Vrishabh, Kumbh and Meen. Meen and Mesh are in the peak phase, Vrishabh "
         "begins the rising phase on 3 June, and Kumbh is in the setting phase, which is the one "
         "that ends. The table above gives each sign's dates, and four other signs have a dhaiya "
         "rather than sade sati."),
        ("Which signs have a dhaiya in {year}, and how is it different?",
         "Singh and Kanya have ashtama shani, Shani in the eighth house, and Dhanu and Makar have "
         "kantak shani, Shani in the fourth. A dhaiya is about two and a half years in one house; "
         "sade sati is Shani crossing three houses over roughly seven and a half. A dhaiya is not a "
         "milder sade sati - it is a different transit."),
        ("When does Shani change sign in {year}?",
         "Shani leaves Meena for Mesha on 3 June, then turns retrograde and moves back into Meena "
         "on 20 October, where it stays for the rest of the year. That is why several signs have a "
         "condition that pauses in the middle of the year instead of ending: it resumes on 20 "
         "October."),
        ("When does Guru change sign in {year}?",
         "Guru enters Karka on 25 January, Simha on 26 June and Kanya on 26 November. Karka and "
         "Simha are both strong placements for it, which is why the year's clear windows mostly "
         "fall between late January and late November - and why they close on 26 November."),
        ("Which months are best for marriage, career and property in {year}?",
         "Broadly, late January to late June and late June to late November, because Guru holds a "
         "strong sign in both stretches; the eclipse weeks in February and August are the ones to "
         "avoid for anything you want to announce. But a wedding date is not chosen from a year's "
         "transits - it needs a muhurat worked out against both charts, and a match checked before "
         "that. The sign pages and the matching tool are the right place to start."),
        ("Which rashi has the best {year}?",
         "There is no single best, and a page that names one is guessing. Tula has the strongest "
         "career placement, Kark and Singh each get five months of Guru in their own sign, and "
         "Meen carries the heaviest Shani. What matters more is the dates: every sign has a window "
         "in the year, and the sign pages say when it is."),
    ),
    extra={
        "saturn_more": "What this means for you",
        "saturn_more_dhaiya": "What a dhaiya means for you",
        # A REAL PARAGRAPH PER SIGN, not a label on a link. Each one is written from that sign's own
        # engine facts - the house Shani and Guru occupy and the dates they move - so a card cannot
        # contradict the page it links to. That is the same reason the by-sign table above is
        # generated: twelve hand-written summaries are twelve chances to repeat the Taurus error.
        "card_summaries": {
            "mesha":
                "Sade sati is at its peak. Shani enters Mesha itself on 3 June and stays to 20 "
                "October - the first house is the body and your own standing, so the weight is felt "
                "personally rather than in events. Against it, Guru holds your fourth house from 25 "
                "January to 26 June, which is the year's window for property and household money, "
                "and the fifth from 26 June for study and children. Rahu sits in the tenth all "
                "year: work is visible but not lighter.",
            "vrishabha":
                "Sade sati BEGINS on 3 June, when Shani enters your twelfth house - the first of "
                "the three houses it covers - and runs to 20 October. It is the rising phase, the "
                "lightest of the three, and the peak is not until 2029. Before that Shani sits in "
                "your eleventh house of gains, which is quietly favourable. Guru runs the third "
                "house to 26 June and the fourth to 26 November, so the property window is the "
                "second half of the year.",
            "mithuna":
                "The year has one hinge: Shani crosses from your tenth house to your eleventh on 3 "
                "June and back on 20 October. The tenth is where you are made responsible and the "
                "eleventh is where you are paid for it, so those four months are when accumulated "
                "duty converts into income - aim a negotiation or a job change at them. Guru helps "
                "the money side first, in the second house to 26 June, then the third. Rahu in the "
                "eighth all year: read the default clause.",
            "karka":
                "Guru enters Karka itself on 25 January and stays to 26 June - the most supportive "
                "placement in the year, and one that does nothing unprompted. Make the year's one "
                "large request inside those five months. Shani then moves to your tenth house on 3 "
                "June, which brings responsibility before recognition. Rahu in the seventh and Ketu "
                "in the first all year is the classic self-versus-other imbalance: partnerships look "
                "better than their terms, and your own health gets less attention than it needs.",
            "simha":
                "Ashtama shani - Shani in your eighth house - runs to 3 June, and returns from 20 "
                "October when Shani retrogrades back into Meena. So the dhaiya does not finish this "
                "year; it pauses. The four months between are the good ones: Shani reaches your "
                "ninth house of fortune on 3 June and Guru comes home to Simha on 26 June for five "
                "months. Late June to late October is the strongest stretch Simha gets, and it "
                "rewards asking rather than waiting.",
            "kanya":
                "Ashtama shani falls between 3 June and 20 October, when Shani crosses your eighth "
                "house - avoid new borrowing, do not resign, and deal with health in the first half "
                "of the year. Either side of it Shani sits in your seventh house, which makes the "
                "year's difficulties relational: a client or a partner who will not decide. Guru "
                "holds your eleventh house of gains only to 26 June, so the money window is early "
                "and closes before the harder middle.",
            "tula":
                "The strongest career placement Tula has had in a while: Guru in your tenth house "
                "from 25 January to 26 June, which is the configuration for promotion and for being "
                "handed something larger. Then Guru moves to the eleventh house of gains to 26 "
                "November, where standing turns into money. Act while they last - the window closes "
                "on 26 November. Shani enters your seventh house from 3 June to 20 October, and "
                "there everything undecided between two people gets decided.",
            "vrishchika":
                "The year is ordered rather than strong. Guru holds your ninth house to 26 June - "
                "fortune in the old sense, the senior person who vouches for you - and then your "
                "tenth to 26 November, which is the position that follows. Use the spring to arrange "
                "the summer. Shani sits in your fifth house for most of the year, which slows study "
                "and children and makes speculation genuinely expensive: do not borrow to invest at "
                "any point in 2027.",
            "dhanu":
                "Kantak shani - Shani in your fourth house - runs to 3 June and comes back from 20 "
                "October, so the dhaiya pauses rather than ends. Home, land and a parent are where "
                "it is felt. The relief is the middle of the year: Shani reaches your fifth house on "
                "3 June. Guru holds the ninth house to 26 June and the tenth from 26 November, so "
                "applications and long journeys belong early and position comes at the very end.",
            "makara":
                "Guru sits in your seventh house from 25 January to 26 June - the year's one clear "
                "window, and it is for anything needing another person's yes: a partnership, a "
                "client, a contract, a marriage. Then kantak shani arrives, Shani crossing your "
                "fourth house from 3 June to 20 October, with expense and obstruction around home "
                "and a parent. Rahu sits in Makara itself all year and inflates what you believe you "
                "can carry; Ketu in the seventh undoes January's certainties.",
            "kumbha":
                "Sade sati is in its setting phase, the last of the three: it runs to 3 June, pauses "
                "while Shani crosses your third house, and resumes on 20 October. The weight of the "
                "last two years is leaving rather than arriving, and the four months in between are "
                "the lightest of the year. Guru reaches your seventh house on 26 June for five "
                "months, which is the year's clear opening - unusually, it is in the second half.",
            "meena":
                "The heaviest year of the twelve, with a clearly dated way through it. Sade sati is "
                "at its peak, Shani in Meena itself, until 3 June and again from 20 October. Between "
                "those dates it lifts to a setting phase, and those four months are where anything "
                "consequential belongs - a job change, an application, a transaction, elective "
                "medical work. Rahu in your eleventh house all year makes gains arrive through "
                "people, so staying in touch is the preparation that pays.",
        },
        # SPANS, NOT BARE DATES. The first version listed the interior boundaries, which for every
        # sign are the same two days Shani moves - so all twelve rows read "3 June, 20 October" and
        # a reader learned nothing about their own sign. The same two dates mean opposite things:
        # for Simha the dhaiya ENDS on 3 June and resumes on 20 October; for Kanya it STARTS then.
        "saturn_span_all": "all year",
        "saturn_span_to": "to {date}",
        "saturn_span_from": "from {date}",
        "saturn_span_between": "{start} to {end}",
        "saturn_span_join": " and ",
        # THE BY-SIGN SATURN TABLE. Labels only - every value in the table itself is generated
        # from app/rashifal/saturn_state.py, so the hub cannot contradict the twelve sign pages.
        "saturn_heading": "Sade sati and dhaiya in {year}, sign by sign",
        "saturn_cols": ("Rashi", "What applies in {year}", "The dates Shani moves"),
        "saturn_sade": "Sade sati",
        "saturn_sade_rising": "Sade sati - rising phase",
        "saturn_sade_peak": "Sade sati - peak phase",
        "saturn_sade_setting": "Sade sati - setting phase",
        "saturn_kantak": "Kantak shani - a dhaiya, Shani in the 4th",
        "saturn_ashtama": "Ashtama shani - a dhaiya, Shani in the 8th",
        "saturn_none": "Neither",
        "saturn_note": "A rising or setting phase is lighter than a peak, and a dhaiya is shorter "
                       "than sade sati. None of them is a punishment: the tradition describes a "
                       "period that asks more and gives less at the time.",
        "card_more": "Read the full {year} reading",
        # THE BODY OF THE HUB. The page was 710 words: a hero, twelve cards, a transit table and an
        # eclipse list. That is a directory, not a page somebody arrives at from "rashifal 2027" and
        # stays on - and the table is the part a reader cannot interpret without being told what the
        # rows mean. These sections explain the year once, so the twelve rashi pages do not each
        # have to, and they answer the question the cards cannot: what is actually happening in 2027.
        "body": (
            ("What makes {year} the year it is",
             ("Two grahas decide the character of any year, because they are the only two slow "
              "enough for a year to be about them. Shani takes about two and a half years to cross "
              "one rashi; Guru takes about one. Everything faster - the Sun, the Moon, Budha, "
              "Shukra, Mangal - changes sign too often to say anything useful about twelve months, "
              "which is why a year page built on them says nothing.",
              "In {year} Shani moves twice. It leaves Meena for Mesha on 3 June and returns to "
              "Meena on 20 October, which means every rashi gets a different four-month stretch in "
              "the middle of the year from the one it gets on either side. Guru moves four times, "
              "from Simha to Karka on 25 January, back to Simha on 26 June, and on to Kanya on 26 "
              "November. Those five dates are the skeleton of every reading on this site, and they "
              "are the same five dates for everybody - what differs is which house they fall in "
              "counted from your own rashi.",
              "Rahu and Ketu spend the whole of {year} in Makara and Karka respectively, so for "
              "every rashi there is one axis of the chart under pressure all year and it does not "
              "move. That is why the Rahu-Ketu reading on a year page is about a theme rather than "
              "a date.")),
            ("Your Moon sign, not your Sun sign",
             ("This is the single most common confusion, and it is worth two minutes. Vedic "
              "astrology reads the rashi as the sign the MOON occupied at your birth. Western "
              "astrology - the newspaper column, the dating app, the question \"what's your "
              "sign?\" - uses the Sun. The two are different about three quarters of the time, so "
              "a reader who knows only their Western sign is probably reading the wrong page here.",
              "There is a second difference underneath it. Vedic astrology uses the sidereal "
              "zodiac, measured against the fixed stars, while Western astrology uses the tropical "
              "zodiac, measured from the equinox. The gap between the two is currently about "
              "twenty-four degrees, which is most of a sign. So even somebody comparing Sun to Sun "
              "would get different answers from the two systems.",
              "If you do not know your Moon sign, it takes a date, a time and a place of birth to "
              "find - and the free kundli on this site will tell you in about thirty seconds. It is "
              "worth doing properly: the whole of a year page is counted from that one position, so "
              "reading the wrong rashi gives you twelve correct statements about somebody else.")),
            ("Sade sati, dhaiya, and what they actually mean",
             ("Sade sati is Shani transiting the twelfth, first and second houses from your Moon "
              "sign - about seven and a half years, in three phases that are usually called rising, "
              "peak and setting. A dhaiya is the shorter version: Shani in the fourth house, called "
              "kantak shani, or in the eighth, called ashtama shani, about two and a half years "
              "each. The rashi pages above say which, if any, applies to you in {year}, with dates.",
              "What they are not is a punishment or a prediction of disaster, and any page that "
              "tells you otherwise is selling something. The tradition's own description is of a "
              "period that asks for more and gives less at the time: slower returns, more "
              "responsibility, obligations that accumulate, and old health complaints becoming "
              "louder. The remedies it names are correspondingly plain - work finished when "
              "promised, debts paid on the agreed date, and service to people who work with their "
              "hands.",
              "Two rashis have sade sati running in {year}, one at its peak and one setting, and "
              "two have a dhaiya. The other eight have neither, and their pages say so in the first "
              "line - because for a reader who arrived worried, that is the most useful sentence on "
              "the page.")),
            ("The eclipses of {year}, and when sutak applies",
             ("There are five eclipses in {year}: an annular solar eclipse on 6 February, a "
              "penumbral lunar eclipse on 21 February, another penumbral lunar on 18 July, a total "
              "solar eclipse on 2 August, and a third penumbral lunar on 17 August. The list above "
              "gives each one with the house it falls in from every rashi, and says what is visible "
              "from India.",
              "Most of them are not. The 2 August eclipse is the one people have heard about - it "
              "is a total eclipse of unusual length along its own track, which crosses north Africa "
              "and the Middle East. From India it is a partial, with about a third of the Sun "
              "covered in the late afternoon. The 6 February annular and the 17 August penumbral "
              "cannot be seen from India at all, and the 18 July penumbral only in the very "
              "faintest degree.",
              "That matters for observance as well as for curiosity. Sutak is traditionally "
              "observed for an eclipse that is visible where you are, which is why this site "
              "calculates visibility for India specifically rather than copying a global list. A "
              "penumbral lunar eclipse is a separate case again: the Moon passes through the outer "
              "shadow and dims very slightly, and it is widely held that sutak is not observed for "
              "one. Three of this year's five are penumbral.")),
            ("How to read the rashi pages",
             ("Each of the twelve pages above takes the same five transit dates and counts them "
              "from that rashi, which is the only thing that makes a year page about you rather "
              "than about the sky. A house is a position counted from your Moon sign - the fourth "
              "house is home and a parent, the seventh is partnership, the tenth is work - so the "
              "same Shani transit is a career year for one rashi and a household year for another.",
              "Every date on those pages comes out of the Swiss Ephemeris, computed for the "
              "sidereal zodiac with the Lahiri ayanamsa, which is the standard the Indian ephemeris "
              "follows. None of it is copied from an almanac or from another website, and a date "
              "that the calculation did not produce cannot appear in the text - that is enforced "
              "rather than intended.",
              "The interpretation around those dates is written and reviewed by a person, which is "
              "the part worth being plain about. A year reading is a judgement, not an output: two "
              "astrologers given the same five dates will emphasise different things. What this "
              "site undertakes is that the dates are right, that the house arithmetic is right, and "
              "that nothing is published without somebody having read it first.")),
        ),
        "cards_heading": "All 12 rashis in {year}",
        "transits_heading": "The big transits of {year}",
        "transit_cols": ('Graha', 'Rashi', 'From', 'To'),
        "eclipses_heading": "Eclipses in {year}",
        "card_cta": "{rashi} Rashi {year}",
        "kundli_cta": "Not sure of your rashi? Get your free kundli",
        "eclipse_visible": "Visible from India",
        "eclipse_not_visible": "Not visible from India",
        "eclipse_not_grahan": "Not observed as a grahan",
    },
)


RASHIFAL_YEAR = PageCopy(
    nav_label="{latin} Rashi {year}",
    # THE HINGLISH NAME LEADS, because that is what India types. "kanya rashi 2026" and "vrishabh rashi
    # 2026" are 50,000 searches a month each; "virgo horoscope 2026" is 5,000 and "कन्या राशिफल 2026"
    # is 500. The Western sign still appears - it is the 5,000 - but it comes second.
    # No "| {site_name}": the rule is site-wide and this page had escaped it.
    title="{latin} Rashi {year}: {rashi} Horoscope {year}",
    meta_description=(
        # SHORTENED, and the reason is worth recording: this copy has been on the site since
        # the dated year pages shipped, and the title and meta checks never reached it -
        # they were parametrised over the ROLLING urls, which served a different page. The
        # moment /yearly started redirecting here, twelve pages per tree were found with a
        # meta over the 160-character limit, and the English title ending in our own name,
        # which the site's own rule forbids because Google appends it anyway. Pre-existing,
        # newly exposed - the coverage moved, not the defect.
        "{latin} Rashi {year}: Shani, Guru and Rahu-Ketu with exact dates, career, money, "
        "marriage, health and {year} month by month. Free."
    ),
    h1="{latin} Rashi {year} ({rashi}) Yearly Horoscope",
    intro="What {year} holds for {rashi} ({latin} rashi, {deva}) as the Moon sign, starting with the part "
          "that is true before anybody writes a word: where Guru and Shani stand, and when they move.",
    faqs=(
        ("Is this {rashi} horoscope for {year} based on my Moon sign?",
         "Yes. Everything on this page is counted from {rashi} as the Moon sign (rashi), which is what "
         "Vedic astrology reads. If your Moon is in another sign, the year's houses are different."),
        ("Why does this page give dates rather than predictions for each month?",
         "Because the dates are the part that can be known. Guru and Shani change signs on particular "
         "days, and the house each falls in from your rashi is what the tradition reads. A month-by-month "
         "forecast written a year ahead is guessing; the transits are not."),
        ("Is there a written {year} reading as well?",
         "The written {year} readings are in Hindi and Marathi. This page is the transit record: the "
         "dates are from the ephemeris and do not change, and the house each falls in from your rashi "
         "is what the tradition reads."),
    ),
    extra={
        "dhaiya_link": "{rashi} dhaiya in {year} - kantak and ashtama shani dates",
        "stays_heading": "Where Guru and Shani stand in {year}",
        "stays_note": "The house is counted from {rashi} as the Moon sign. Guru crosses two or three signs "
                      "in a year and Shani usually one, which is why the same sky is a different year for "
                      "each of the twelve rashis.",
        "th_graha": "Graha", "th_sign": "Sign", "th_house": "House from {rashi}",
        "th_from": "From", "th_to": "To",
        "turns_heading": "The dates things change",
        "turns_ingress": "{graha} enters {sign} - house {house} from {rashi}",
        "turns_retrograde": "{graha} turns retrograde in {sign}",
        "turns_direct": "{graha} turns direct in {sign}",
        "sade_heading": "Sade Sati in {year}",
        "sade_running": "Sade Sati runs for {rashi} during {year}. The whole cycle is {start} to {end}.",
        "sade_clear": "Sade Sati does not touch {rashi} in {year}.",
        "sade_link": "Full Sade Sati dates for {rashi}",
        "phase_rising": "Rising phase (Shani in the 12th from the Moon)",
        "phase_peak": "Peak phase (Shani over the Moon sign)",
        "phase_setting": "Setting phase (Shani in the 2nd from the Moon)",
        "written_pending": "The written {year} readings for {rashi} are in Hindi and Marathi. The dates "
                           "above are final - they come from the ephemeris, not from a forecast.",
        "rolling_link": "{rashi} horoscope for this year",
        "source_note": "Computed from sidereal longitudes with the Swiss Ephemeris and Lahiri ayanamsa, in "
                       "IST. A boundary day can differ by a day between panchangs.",
        "chart_heading": "Your own chart says more than {rashi} does",
        "chart_text": "The year's transits land on your houses, your dashas and your own Shani. The free "
                      "birth chart works them out from your birth details.",
        "chart_button": "Create free birth chart",
        # ONE SENTENCE, AFTER THE GENERATED READING, and in the page's OWN copy rather than inside
        # it. The per-sign year pages have no prose sections: the career and marriage text is the
        # stored reading, and editing that would mean editing generated content and re-triggering
        # the content checks. This sits in the chart block, which is already the page saying "your
        # own chart says more than your sign does" - so the report belongs in the same breath.
        "report_line": Markup('This page is for your Moon sign. A '
                              '<a href="{url_kundli_report}">detailed kundli report</a> from your '
                              'own birth chart writes your dasha periods out year by year.'),
        "chat_heading": "Ask what {year} means for your {rashi} chart",
        "chat_text": "Our AI astrologer reads the chart the Swiss Ephemeris calculates from your details.",
        "chat_button": "Chat with the AI astrologer",
    },
)

FESTIVAL = PageCopy(
    nav_label="{festival} {year}",
    title="{festival} {year}: Date and Puja Muhurat by City",
    meta_description=(
        "{festival} {year} is on {date}. Puja muhurat for Delhi, Mumbai, Bengaluru, Chennai and Kolkata, "
        "from the tithi and your city's own sunset."
    ),
    h1="{festival} {year}: {date}",
    intro="{festival} {year} falls on {date}. The puja window is not the same everywhere: it is set by "
          "sunset and by the rising sign, both of which depend on where you are. The table below is "
          "computed for each city.",
    faqs=(
        ("Why does my calendar show a different date for {festival}?",
         "Because a tithi is not a day. It begins and ends at a moment, and a festival falls on the day "
         "its tithi is present at the time the observance needs - for an evening puja, the evening. A "
         "printed calendar names each day after the tithi running at SUNRISE, and that is often the "
         "previous one. We check the tithi at the moment of the puja, which is the rule the panchangs use."),
        ("Why is the muhurat different in Mumbai and Delhi?",
         "Sunset differs by about half an hour between them, and the rising sign follows the sky above "
         "your own city. A single time printed for all of India is wrong for almost everywhere in it."),
        ("Can I use a time outside the window?",
         "The window is the traditionally preferred one, not a deadline. If your family keeps a different "
         "convention or your priest gives another time, follow that - these are computed windows, not rules."),
    ),
    extra={
        "table_heading": "{festival} {year} puja muhurat by city",
        "th_city": "City", "th_muhurta": "Puja muhurat", "th_pradosh": "Pradosh kaal",
        "th_sunset": "Sunset",
        "picker_heading": "Another city",
        "picker_label": "Choose your city",
        "picker_submit": "Show my city",
        "picked_heading": "{festival} {year} in {city}",
        "tithi_heading": "Why this date",
        "tithi_text": "The observance needs {tithi} to be running at the time of the puja. On {date} in "
                      "{city} it is - which is what puts {festival} on that day, even though the calendar "
                      "names that day after {named_tithi}, the tithi running at sunrise.",
        "no_muhurta": "This observance has no fixed-sign window; the pradosh kaal after sunset is the "
                      "traditional time.",
        "source_note": "Computed with the Swiss Ephemeris and Lahiri ayanamsa, from each city's own "
                       "sunrise and sunset. Pradosh kaal is taken as the 2 hours 24 minutes after sunset; "
                       "panchangs differ by a few minutes on sunset itself, so a boundary minute can differ.",
        "chart_heading": "A muhurta for your own work",
        "chart_text": "Griha pravesh, a vehicle, a new business - the free muhurta tool reads the day for "
                      "the purpose you name, in your city.",
        "chart_button": "Free muhurta finder",
        "chat_heading": "Ask about the puja for your own chart",
        "chat_text": "Our AI astrologer reads the chart the Swiss Ephemeris calculates from your details.",
        "chat_button": "Chat with the AI astrologer",
    },
)


#: THE BY-NAME DOOR. Same engine, same form, same product - a different first question. Eight
#: spellings of "kundli milan by name" are about 400,000 searches a month between them, and until
#: this page existed every one of them landed on a page whose title said "by birth details".
#:
#: THE HONESTY NOTE IS NOT OPTIONAL and it is in the intro rather than at the foot: name matching
#: reads a nakshatra off the first syllable, which is a traditional approximation and not the same
#: thing as reading it off a birth time. A page that sells the approximation as the real thing is a
#: page that will be right about half the time and never say so.
GUN_MILAN_NAME = PageCopy(
    og_title="Gun milan by name, free and instant",
    nav_label="Gun Milan by Name",
    title="Gun Milan by Name - Free Kundli Milan Without Birth Details",
    meta_description=(
        "Free gun milan by name: both names, the Ashtakoota score out of 36 with all eight kootas. An "
        "approximation - birth details give the precise match."
    ),
    h1="Gun Milan by Name (Kundli Matching Without Birth Details)",
    intro=(
        "Enter both names and get the Ashtakoota guna milan score out of 36, koota by koota. This is "
        "the traditional naam-akshar method: the first syllable of a name points at a nakshatra, and "
        "the match is calculated from there. It is an APPROXIMATION - the nakshatra a name suggests is "
        "not always the nakshatra somebody was born under, and a match from birth details is the "
        "precise one. Use this when you do not have the birth details to hand."
    ),
    form_heading="Enter both names",
    submit_label="Match by name",
    result_heading="Gun milan by name",
    card_blurb="Ashtakoota guna milan out of 36 from two names, using the traditional naam-akshar method.",
    product=Product(
        heading="Get the full compatibility report",
        text="Written from both birth charts - the precise match, not the name approximation - as a PDF.",
        button="Get matching report - ₹{price}",
        points=(
            "What each koota result means for this couple in day-to-day life",
            "Strengths of the match and the areas that need understanding",
            "Dosha analysis with traditional remedies where they apply",
        ),
    ),
    sections=(
        Section("How matching by name works", (
            "The traditional method reads a janma nakshatra from the first syllable of a name - the "
            "naam akshar. Each of the 27 nakshatras owns four syllables, so a name beginning with "
            "\"Chu\", \"Che\", \"Cho\" or \"La\" points at Ashwini, and so on through the list. From that "
            "nakshatra the Moon sign follows, and from both the eight kootas of the Ashtakoota system "
            "can be scored exactly as they would be from a birth chart.",
            "What the method cannot do is know which nakshatra somebody was actually born under. A "
            "name is given days after a birth and is often chosen for the sound rather than the star, "
            "so the syllable and the birth can disagree. Where they disagree, every number below "
            "changes.",
        )),
        Section("When to use birth details instead", (
            "If you have the date, time and place of birth for both people, use those. The free "
            "matching tool scores the same eight kootas from the real Moon positions, adds the mangal "
            "dosha comparison, and is the version worth acting on. The name method is for the "
            "conversation before anybody has asked for a birth certificate.",
        )),
        Section("What the eight kootas measure", (
            "The Ashtakoota system scores eight factors and adds them to 36. Varna looks at the ego "
            "balance, Vashya at who naturally gives way, Tara at the birth stars, Yoni at physical "
            "compatibility, Graha Maitri at the friendship between the two Moon lords, Gana at "
            "temperament, Bhakoot at the distance between the Moon signs, and Nadi at constitution "
            "and progeny.",
            "Nadi carries eight points and Bhakoot seven, which is why those two doshas are the ones "
            "people hear about: they are where the largest number of gunas can be lost at once. The "
            "table on this page lists all eight with their points.",
        )),
        Section("What the score does not tell you", (
            "A number out of 36 is a starting point for a conversation, not a verdict on two people. "
            "The tradition itself treats a low score as a reason to look at the charts more closely - "
            "at cancellations, at the strength of the seventh house, at the Moon - rather than as an "
            "answer. Nothing on this site will tell you to call off a marriage, and anything that "
            "does should be read with that in mind.",
        )),
    ),
    faqs=(
        ("Is gun milan by name accurate?",
         "It is a traditional approximation. The score is calculated exactly as it would be from a "
         "birth chart, but the nakshatra comes from the first syllable of a name rather than from the "
         "Moon's real position at birth. Where the two disagree, the result changes. Matching from "
         "birth details is the accurate one."),
        ("Can I match without a birth time?",
         "Yes - that is what this page is for. You need only the two names."),
        ("What score is considered good?",
         "Eighteen out of 36 is the usual threshold for a match to be considered workable, and above "
         "24 is considered good. A low score from names alone is a reason to check the birth details, "
         "not a reason to stop."),
        ("Does a nickname work?",
         "Use the name the person is actually called by, since that is what the traditional method "
         "reads. If a birth name and a used name start with different syllables they point at "
         "different nakshatras, which is one more reason the birth-details version is the precise one."),
    ),
)

#: THE 36 GUNAS, as a table. "36 gun milan table" is a search in its own right and a bulleted list
#: is not what somebody looking for it wants - they want the eight rows and the points, which is
#: also the shape a search engine lifts into a result. One row per koota: name, points, what it
#: actually measures. The points sum to 36 and a test asserts it, because a table of the 36 gunas
#: that does not add to 36 is worse than no table.
KOOT_TABLE = (
    ("Varna", 1, "Spiritual compatibility and the ego balance between the two"),
    ("Vashya", 2, "Mutual influence - who naturally gives way to whom"),
    ("Tara", 3, "Birth-star compatibility, read for health and fortune"),
    ("Yoni", 4, "Physical and instinctive compatibility"),
    ("Graha Maitri", 5, "Friendship between the two Moon-sign lords: mental affinity"),
    ("Gana", 6, "Temperament - deva, manushya or rakshasa"),
    ("Bhakoot", 7, "The distance between the Moon signs, read for prosperity and family"),
    ("Nadi", 8, "Constitution and progeny; the single heaviest koota"),
)
KOOT_HEADING = "The 36 gun milan table"
KOOT_NOTE = ("Eighteen out of 36 is the usual threshold for a match to be considered workable, and above 24 is considered good. No single koota decides a marriage, and a low score is a reason to look closer rather than a verdict.")

PAGES = {
    "home": HOME, "kundali": KUNDALI, "matching": MATCHING, "mangal-dosha": MANGAL_DOSHA, "sade-sati": SADE_SATI, "gun-milan-name": GUN_MILAN_NAME,
    "consultation": CONSULTATION, "rashifal-hub": RASHIFAL_HUB, "rashifal-weekly": RASHIFAL_WEEKLY,
    "rashifal-rashi": RASHIFAL_RASHI, "rashifal-reading": RASHIFAL_READING,
    "rashi-in-english": RASHI_IN_ENGLISH,
    "sade-sati-rashi": SADE_SATI_RASHI,
    "rashifal-year-hub": RASHIFAL_YEAR_HUB,
    "rashifal-year": RASHIFAL_YEAR,
    "festival": FESTIVAL,
}

# Pages the registry gives THIS tree and not the others, so their copy cannot live in PAGES: every content
# module's PAGES must equal pages.COPY_KEYS exactly, which is what keeps the three trees in step. A page that
# exists in one language is a different thing from a page whose translation is missing, and this is where the
# first kind goes. tests/test_pages_i18n.py pins these keys against i18n.EN_ONLY_TOOL_KEYS.
LOCAL_PAGES = {"sidereal": SIDEREAL, "kundli": KUNDLI}
