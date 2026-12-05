"""Everything the rashifal pages print that is NOT written by the AI: titles, labels, names, dates and the
sentences that describe engine facts (events, sade-sati, panchang) - in English, Marathi and Hindi.

Facts are rendered by this code from the engine brief, never from AI prose, so a date or a house on the
page is always the engine's.
"""

import datetime as dt

from app.engine.constants import sign_info

from .periods import base_period, dated_month, dated_year, RASHI_SLUGS, URL_RASHI_SLUGS

LANGUAGES = {"en": "English", "mr": "मराठी", "hi": "हिन्दी"}
HTML_LANG = {"en": "en", "mr": "mr", "hi": "hi"}
OG_LOCALE = {"en": "en_IN", "mr": "mr_IN", "hi": "hi_IN"}

_MONTHS = {
    "en": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
           "November", "December"],
    "mr": ["जानेवारी", "फेब्रुवारी", "मार्च", "एप्रिल", "मे", "जून", "जुलै", "ऑगस्ट", "सप्टेंबर", "ऑक्टोबर",
           "नोव्हेंबर", "डिसेंबर"],
    "hi": ["जनवरी", "फरवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर"],
}
_WEEKDAYS = {  # Monday first (date.weekday())
    "en": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
    "mr": ["सोमवार", "मंगळवार", "बुधवार", "गुरुवार", "शुक्रवार", "शनिवार", "रविवार"],
    "hi": ["सोमवार", "मंगलवार", "बुधवार", "गुरुवार", "शुक्रवार", "शनिवार", "रविवार"],
}

# Marathi spellings where they differ from the engine's (Sanskrit / Hindi) Devanagari.
_MR_GRAHA = {"Mars": "मंगळ", "Saturn": "शनी", "Jupiter": "गुरू", "Rahu": "राहू", "Ketu": "केतू"}
_MR_SIGN = {7: "तूळ", 9: "धनू"}  # धनू joined on 2026-09-29 (B4); the URL slug stays "dhanu", which is what people type
# The engine's 27 nakshatra spellings are Hindi's, and Marathi differs on three. A TABLE here rather than a
# change to app/engine/constants.py, on the advisor's instruction (2026-09-30): that table is Hindi's as
# well, so correcting it in place would silently respell the Hindi product to fix the Marathi one. Same
# arrangement as _MR_SIGN and _MR_GRAHA, reached through `nakshatra_name` and carried into both briefs as
# `devanagari_mr`, so the model is handed Marathi rather than corrected afterwards for using what we gave it.
# These are the standard Marathi panchang spellings (Kalnirnay usage).
_MR_NAKSHATRA = {"Punarvasu": "पुनर्वसू", "Mula": "मूळ", "Shatabhisha": "शततारका"}
_HI_TITHI = {"Purnima": "पूर्णिमा"}
#: Place names in Devanagari for hi / mr. Only the ones a page actually prints by itself: the
#: panchang's default city per language, which is what the home-page strip shows. The panchang's own
#: city PICKER is 137 English names and stays that way - hand-transliterating 137 names into two
#: languages is how a wrong name ships looking perfectly well formed, and a reader choosing from a
#: list can read the English. Hindi and Marathi agree on all three of these.
_PLACES = {"Mumbai": "मुंबई", "Delhi": "दिल्ली", "Pune": "पुणे"}
_EN_GRAHA = {"Sun": "Sun", "Moon": "Moon", "Mars": "Mars", "Mercury": "Mercury", "Jupiter": "Jupiter",
             "Venus": "Venus", "Saturn": "Saturn", "Rahu": "Rahu", "Ketu": "Ketu"}

_ORDINALS = {
    "mr": ["पहिले", "दुसरे", "तिसरे", "चौथे", "पाचवे", "सहावे", "सातवे", "आठवे", "नववे", "दहावे", "अकरावे", "बारावे"],
    "hi": ["पहला", "दूसरा", "तीसरा", "चौथा", "पाँचवाँ", "छठा", "सातवाँ", "आठवाँ", "नौवाँ", "दसवाँ", "ग्यारहवाँ", "बारहवाँ"],
}

#: The OBLIQUE ordinals - the form an ordinal takes before an inflected noun. _ORDINALS above is
#: nominative ("आठवाँ स्थान है"), and that is the right form when the noun stands bare; it is the
#: wrong one inside a phrase ("आठवें भाव में", "आठव्या स्थानात"). app/ai/language.py has a rule that
#: fires on exactly this mistake, so getting it wrong here would have been caught - but printing it
#: is not the place to find out.
_ORDINALS_OBLIQUE = {
    "mr": ["पहिल्या", "दुसऱ्या", "तिसऱ्या", "चौथ्या", "पाचव्या", "सहाव्या", "सातव्या", "आठव्या",
           "नवव्या", "दहाव्या", "अकराव्या", "बाराव्या"],
    "hi": ["पहले", "दूसरे", "तीसरे", "चौथे", "पाँचवें", "छठे", "सातवें", "आठवें",
           "नवें", "दसवें", "ग्यारहवें", "बारहवें"],
}

PERIOD_LABELS = {
    "en": {"today": "Today", "weekly": "This Week", "monthly": "This Month", "6-months": "Next 6 Months",
           "yearly": "Yearly"},
    "mr": {"today": "आज", "weekly": "साप्ताहिक", "monthly": "मासिक", "6-months": "पुढील 6 महिने",
           "yearly": "वार्षिक"},
    "hi": {"today": "आज", "weekly": "साप्ताहिक", "monthly": "मासिक", "6-months": "अगले 6 महीने",
           "yearly": "वार्षिक"},
}

# Query vocabulary - the words each language actually searches with: Hindi = rashifal / राशिफल,
# Marathi = rashi bhavishya / राशिभविष्य,
# English = horoscope. Titles and H1s are made HERE, by code, from the exact query patterns - never by the AI.
# People type Latin transliteration, so Hindi / Marathi titles carry both scripts ("Tula Rashi Today – तुला राशिफल आज").
# {n} = rashi name in the page language's script, {l} = typed transliteration (Tula, Kumbh, Singh),
# {e} = English sign (Libra), {s} = Sanskrit name in Latin (Tula, Kumbha, Simha). Permanent: never date-stamped.
# THE WORD EVERY TITLE IN A TREE MUST CARRY. Marathi's is राशीभविष्य, the long ī the proprietor
# settled on; it is written both as one word and as "राशी भविष्य", and the check that uses this
# folds the space so the two are the same word rather than two near-misses.
KEYWORD = {"en": "horoscope", "hi": "राशिफल", "mr": "राशीभविष्य"}
_TITLES = {  # (title, h1)
    "en": {
        # "Scorpio Horoscope Today – Vrishchika Rashi Daily Horoscope" is 58 characters that say the same
        # thing twice. The second half should be what is in the page, as the dated titles below already do.
        "today": ("{e} Horoscope Today: Career, Money, Love", "{e} Horoscope Today ({s} Rashi)"),
        "weekly": ("{e} Weekly Horoscope: Career, Money, Love", "{e} Weekly Horoscope ({s} Rashi)"),
        # The same fault the Hindi titles had, in English: 67 characters, of which the last 30 repeat the
        # first 30 in other words. "Scorpio Horoscope October 2026" is the match; the rest should be a
        # reason to click, which is what the 6-month and yearly titles below already do.
        "monthly": ("{e} Horoscope {month} {year}: Career, Money, Love",
                    "{e} Horoscope {month} {year} ({s} Rashi)"),
        # DATED, because "Next 6 Months" told a searcher nothing about WHICH six months. Measured on GSC over
        # the seven days to 29 Sep 2026: these pages ranked 5-8 and were barely clicked, which is what a title
        # that could belong to any month of any year earns next to eleven competitors. The range and the hook
        # do the work; "6 months" is left out because "Sep 2026-Feb 2027" already says it, and the characters
        # buy a concrete promise instead. Longest sign (Sagittarius) lands at 60, inside what Google shows.
        "6-months": ("{e} Horoscope {covers}: Career, Money, Love",
                     "{e} Horoscope: {covers} ({s} Rashi)"),
        "yearly": ("{e} Horoscope {year}: Career, Money, Love & Health",
                   "{e} Horoscope {year} ({s} Rashi)"),
    },
    # HINDI AND MARATHI, REWRITTEN. Measured on Search Console over 28 days: these pages rank on page one
    # and take 0.4-0.8% of the clicks - /hi/rashifal/vrishchik/masik had 522 impressions and 4 clicks. The
    # old title was "Vrishchik Rashifal October 2026 – वृश्चिक राशिफल अक्टूबर 2026 | Vrishchik Masik
    # Rashifal | RashiKundli": a hundred characters that open in the wrong script, say the same thing three
    # times, and spend the end of the line on our own name. Google shows about sixty.
    #
    # So: the sign in Devanagari first, because that is what the reader scanning a results page is looking
    # for; the period with its live date, because "this month" is the question; then a concrete promise of
    # what is inside. No brand suffix - somebody searching for वृश्चिक राशिफल is not searching for us, and
    # the characters buy a reason to click instead.
    #
    # The Latin spelling has not been thrown away: it stays in the h1 and the meta description, where it
    # still matches "vrishchik rashifal" without costing the title its first and best thirty characters.
    # THE LATIN SPELLING STAYS, at the END. The SEO map's rule is that these titles carry the
    # transliterated query as well as Devanagari, because people type "vrishchik rashifal" - and that
    # rule is right. What was wrong was the ORDER: the Latin came first and took the thirty characters a
    # reader scanning a results page actually reads. Devanagari first, the dated period, what is inside,
    # and the transliteration last where it still matches without costing anything.
    # THE TOP QUERY STAYS, AT THE END. The SEO map's rule is that these titles carry the transliterated
    # phrase people actually type - "tula rashi today", "tula rashi bhavishya" - and that rule is
    # measured and right. What was wrong was the ORDER: the Latin came FIRST and spent the thirty
    # characters a reader scanning a results page actually reads, and then the line was truncated before
    # saying anything about the page. These pages ranked on page one and took 0.4-0.8% of the clicks.
    #
    # So: the sign in Devanagari first, the dated period where there is one, a hook where it fits, and
    # the Latin phrase last - still matched, no longer in the way. Where the Latin phrase is long
    # ("Rashi Bhavishya" is fifteen characters) the hook gives way to it, because the phrase is the match
    # and a dated period is itself a promise.
    "hi": {
        "today": ("{n} राशिफल आज: करियर, पैसा - {l} Rashi Today",
                  "{n} राशिफल आज ({l} Rashi Today)"),
        "weekly": ("{n} साप्ताहिक राशिफल: इस हफ़्ते - {l}",
                   "{n} साप्ताहिक राशिफल ({l} Saptahik Rashifal)"),
        "monthly": ("{n} राशिफल {month} {year} - {l} Masik Rashifal",
                    "{n} राशिफल {month} {year} ({l} Masik Rashifal)"),
        "6-months": ("{n} राशिफल {covers} - {l} Rashifal",
                     "{n} राशिफल {covers} ({l} Rashifal)"),
        "yearly": ("{n} राशिफल {year} - {l} Varshik Rashifal",
                   "{n} वार्षिक राशिफल {year} ({l} Varshik Rashifal)"),
    },
    "mr": {
        # BOTH SCRIPTS, BECAUSE MARATHI READERS MOSTLY TYPE ROMAN. "aajche rashi bhavishya" and
        # "marathi rashi bhavishya today" are 50,000 searches a month each; the Devanagari phrases are
        # a tenth of that. So the Devanagari leads - it is what the page is written in - and the Roman
        # phrase follows it in the same title rather than being left to the description.
        #
        # THE SPELLING IS राशीभविष्य, long ī, which is the proprietor's. Both spellings are written in
        # Marathi and both are searched; the other one appears in the body copy so a reader who types
        # it still finds the page.
        #
        # 60 CHARACTERS IS WHERE A RESULT IS CUT and वृश्चिक is the longest sign, so each of these was
        # measured against it. The weekly lost one "Rashi" to fit: "Saptahik Bhavishya" carries the
        # term that is actually searched.
        # THE HOOK IS BACK. tests/test_rashifal_titles.py requires every title to promise something
        # beyond the sign and the period - "a reason to click" - and the retitling dropped the
        # career/love words to make room for the Roman phrase. Both fit; one word of the Roman
        # phrase had to go instead, and "Aajche" is the one people type.
        "today": ("{n} राशी भविष्य आज: करिअर, प्रेम - Aajche {l}",
                  "{n} राशी: आजचे राशीभविष्य ({l} Rashi Bhavishya)"),
        "weekly": ("{n} साप्ताहिक राशीभविष्य: करिअर - {l} Saptahik",
                   "{n} साप्ताहिक राशीभविष्य ({l} Saptahik Rashi Bhavishya)"),
        # UNSPACED EN DASH, which buys the two characters that put this inside 60. वृश्चिक is the
        # longest sign and फेब्रुवारी the longest month, and together with " - " they made 62 - so
        # this title was over the limit in February and November and nowhere else, which is why it
        # appeared the morning the calendar rolled to नोव्हेंबर rather than when it was written.
        # Both keyword phrases are kept: the Devanagari one is what a Marathi reader types and the
        # Latin one is what the page matches on. The sign and month names are closed sets, so the
        # worst case is enumerable rather than a guess, and all 144 pairs are swept in
        # tests/test_rashifal_titles.py. Same fix as the weekly hub's title took.
        "monthly": ("{n} राशीभविष्य {month} {year}–{l} Rashi Bhavishya",
                    "{n} राशीभविष्य {month} {year} ({l} Masik Rashi Bhavishya)"),
        "6-months": ("{n} राशीभविष्य {covers} - {l}",
                     "{n} राशीभविष्य {covers} ({l} Rashi Bhavishya)"),
        "yearly": ("{n} राशीभविष्य {year} - {l} Varshik Rashi Bhavishya",
                   "{n} वार्षिक राशीभविष्य {year} ({l} Varshik Rashi Bhavishya)"),
    },
}

_META = {
    "en": {
        # Under 160, because that is where a result is cut - and these ran to 205, so the part that
        # disappeared was "Updated every day", which is the reason to come back.
        "today": "Free {e} horoscope today ({s} rashi): career, money, love and wellbeing from today's exact "
                 "transits. Updated every day.",
        "weekly": "Free {e} weekly horoscope ({s} rashi), Monday to Sunday: career, money and love, with the "
                  "week's key dates. Updated every Monday.",
        "monthly": "Free {e} horoscope for {month} {year} ({s} rashi): career, money, love and wellbeing, with "
                   "every sign change and retrograde date.",
        # The date range goes FIRST in both, because it is the one thing a searcher cannot get from the title of
        # a rival result, and the sentence has to survive being cut at about 160 characters.
        "6-months": "{e} horoscope for {covers} ({s} rashi): career, money, love and health, with every major "
                    "transit date. Free Vedic reading, no sign-up.",
        "yearly": "{e} horoscope for {year} ({s} rashi): career, money, love, health and sade sati, with the date "
                  "of every major transit. Free Vedic reading, no sign-up.",
    },
    "mr": {
        # ONE NATURAL USE OF THE ROMAN PHRASE PEOPLE TYPE. "dainik rashi bhavishya" and "marathi
        # rashi bhavishya today" are 50,000 searches a month each; they read as part of the sentence
        # rather than appended to it, which is the only way a description is worth writing.
        "today": "{n} राशीचे आजचे राशीभविष्य - dainik rashi bhavishya ({l}): करिअर, पैसा, प्रेम आणि आरोग्य, आजच्या "
                 "अचूक ग्रहस्थितीवरून. मोफत, रोज अपडेट.",
        "weekly": "{n} राशीचे साप्ताहिक राशीभविष्य ({l} saptahik rashi bhavishya): या आठवड्यातील करिअर, पैसा आणि प्रेम, "
                  "महत्त्वाच्या तारखांसह. मोफत, दर सोमवारी अपडेट.",
        "monthly": "{n} राशीचे {month} {year} चे राशीभविष्य ({l} masik rashi bhavishya): करिअर, पैसा, प्रेम आणि आरोग्य, "
                   "प्रत्येक राशीबदल आणि वक्री तारखेसह. मोफत.",
        "6-months": "{n} राशीभविष्य {covers} ({l} rashi bhavishya): करिअर, पैसा, प्रेम आणि आरोग्य, प्रत्येक मोठ्या "
                    "गोचराच्या तारखेसह. मोफत, साइन-अप नाही.",
        "yearly": "{n} राशीचे {year} चे राशीभविष्य ({l} varshik): करिअर, पैसा, प्रेम, आरोग्य आणि साडेसाती, प्रत्येक "
                  "मोठ्या गोचराच्या तारखेसह. मोफत.",
    },
    # SHORTER, BECAUSE GOOGLE CUTS AT ABOUT 155. These ran to 180 characters once the sign name was
    # substituted, so the part that got cut was the end - which is where "free" and "no sign-up" were.
    # What survives now is what the page contains and what it costs.
    "hi": {
        "today": "{n} राशि का आज का राशिफल ({l} rashifal today): करियर, धन, प्रेम और सेहत, आज की सटीक ग्रहस्थिति से। "
                 "मुफ़्त, रोज़ अपडेट।",
        "weekly": "{n} राशि का साप्ताहिक राशिफल ({l} saptahik rashifal): इस हफ़्ते करियर, धन और प्रेम, हर अहम तारीख़ के साथ। "
                  "मुफ़्त, हर सोमवार अपडेट।",
        "monthly": "{n} राशि का {month} {year} राशिफल ({l} masik rashifal): करियर, धन, प्रेम और सेहत, हर राशि-परिवर्तन "
                   "और वक्री तारीख़ के साथ। मुफ़्त।",
        "6-months": "{n} राशिफल {covers} ({l} rashifal): करियर, धन, प्रेम और सेहत, हर बड़े गोचर की तारीख़ के साथ। "
                    "मुफ़्त, बिना साइन-अप।",
        "yearly": "{n} राशि का {year} का राशिफल ({l} varshik rashifal): करियर, धन, प्रेम, सेहत और साढ़ेसाती, हर बड़े "
                  "गोचर की तारीख़ के साथ। मुफ़्त।",
    },
}

# Hub pages: all 12 rashis on one page. Daily hubs (period "today") and weekly hubs. (title, h1, meta description)
_HUBS = {
    "en": {
        "today": ("Horoscope Today: All 12 Signs, Free Daily Reading", "Horoscope Today",
                  "Today's horoscope for all 12 zodiac signs, Aries to Pisces: a short daily reading for "
                  "each sign from exact planetary transits, by Vedic Moon sign. Free."),
        # "All 12 Signs" is what the page is; the DATE is what distinguishes it from eleven other
        # sites saying the same thing, so the date is what keeps the room when one has to go.
        "weekly": ("Weekly Horoscope {covers}", "Weekly Horoscope, {covers}",
                   "This week's horoscope for all 12 zodiac signs, Monday to Sunday: a short weekly reading "
                   "for each sign from exact planetary transits. Free."),
    },
    "hi": {
        "today": ("Aaj Ka Rashifal – आज का राशिफल | सभी 12 राशियाँ", "Aaj Ka Rashifal – आज का राशिफल",
                  "आज का राशिफल, मेष से मीन तक सभी 12 राशियों के लिए: हर राशि का संक्षिप्त दैनिक राशिफल, "
                  "आज के सटीक ग्रह गोचर पर आधारित। मुफ़्त, हर दिन अपडेट।"),
        # TRIMMED TO FIT THE WORST WEEK. The phrase was printed twice, in both scripts, which cost
        # nineteen characters of a sixty-character budget and said nothing the second time.
        "weekly": ("साप्ताहिक राशिफल {covers} Saptahik Rashifal",
                   "Saptahik Rashifal – साप्ताहिक राशिफल, {covers}",
                   "इस सप्ताह का राशिफल, सोमवार से रविवार, सभी 12 राशियों के लिए: हर राशि का संक्षिप्त "
                   "साप्ताहिक राशिफल, सटीक ग्रह गोचर पर आधारित। मुफ़्त, हर सोमवार अपडेट।"),
    },
    "mr": {
        # THE SPELLING IS SETTLED NOW: राशीभविष्य, long ī, in the title AND in the body.
        #
        # This block used to carry a long apology for spelling it one way in the <title> and another
        # in the H1. The site wrote राशिभविष्य (short i) in 140 places and a test pinned that; the
        # comment here called it "a holding position, not an answer - the site-wide question is for a
        # Marathi speaker to settle". The proprietor has settled it, and Keyword Planner agrees:
        # "aajche rashi bhavishya" is 50,000 searches a month against 5,000 for the forms built on
        # the short vowel. The other spelling stays in the body copy once, so a reader who types it
        # still lands here.
        "today": ("आजचे राशीभविष्य | Aajche Rashi Bhavishya Marathi",
                  "आजचे राशीभविष्य (दैनिक राशीभविष्य)",
                  "आजचे राशीभविष्य मराठीत, सर्व 12 राशींसाठी: प्रत्येक राशीचे थोडक्यात दैनिक "
                  "राशीभविष्य, आजच्या अचूक ग्रहगोचरावर आधारित. मोफत, दररोज अपडेट."),
        # THE WEEKLY HUB STAYS DATED. "Saptahik Rashi Bhavishya" is true of every week ever
        # published; {covers} is what says this one is about the week the reader is in.
        # THE ROMAN IS CUT TO ONE WORD HERE, not dropped. {covers} is a date range and a week
        # spanning two long month names is 23 characters by itself, so the full "Saptahik Rashi
        # Bhavishya" took the title to 65 and it would have been cut mid-phrase. "Saptahik" alone is
        # the word that is searched, and it keeps the title at 55 in the worst week of the year.
        "weekly": ("साप्ताहिक राशीभविष्य {covers} Saptahik",
                   "साप्ताहिक राशीभविष्य, {covers} (Saptahik Rashi Bhavishya Marathi)",
                   "या आठवड्याचे राशीभविष्य, सोमवार ते रविवार, सर्व 12 राशींसाठी: प्रत्येक राशीचे "
                   "थोडक्यात साप्ताहिक राशीभविष्य, अचूक ग्रहगोचरावर आधारित. मोफत, दर सोमवारी अपडेट."),
    },
}

UI = {
    "en": {
        "jumps_aria": "Jump to a section",
        "back_to_top": "Back to top",
        "jump_career": "Career",
        "jump_money": "Money",
        "jump_property": "Property",
        "jump_education": "Education",
        "jump_marriage": "Marriage",
        "jump_relationships": "Relationships",
        "jump_health": "Health",
        "jump_dates": "Key dates",
        "jump_remedy": "Remedy",
        "ask_career": "Ask about YOUR {rashi} career",
        "ask_relationships": "Ask about YOUR {rashi} relationships",
        "ask_health": "Ask about YOUR {rashi} health",
        "ask_dates": "Ask what these dates mean for YOUR chart",
        "ask_remedy": "Ask which remedy fits YOUR {rashi} chart",
        "ask_job": "Ask about YOUR {rashi} job prospects",
        "ask_money": "Ask about YOUR {rashi} finances",
        "ask_marriage": "Ask about YOUR {rashi} marriage prospects",
        "ask_upay": "Ask which upay fits YOUR {rashi} chart",
        "breadcrumb_home": "Home", "breadcrumb_rashifal": "Rashifal",
        "period_covers": "Period", "updated": "Last updated", "language": "Language",
        "reading_heading": "The reading", "reading_for": "Reading for",
        "career_money": "Career and money", "love_family": "Love and family", "health_wellbeing": "Health and wellbeing",
        # The long-form sections, printed on the yearly and monthly pages only.
        "career_job": "Career and job", "business": "Business", "money_finance": "Money and finance",
        "property_vehicle": "Property and vehicle", "education": "Education and exams",
        "foreign_travel": "Travel abroad", "love": "Love", "marriage": "Marriage",
        "family": "Family", "santati": "Children", "bhagyoday": "Bhagyoday",
        "best_periods": "The best stretches", "caution_periods": "Stretches to go carefully",
        "upay": "Upay", "gemstone": "Gemstone",
        "gemstone_note": "A gemstone is chosen from the whole birth chart, not from the Moon sign alone - which planet rules which house, which is malefic for you, and which is already strong. Two people of the same rashi are often told to wear different stones. See your own chart first:",
        "health_note": "This is a reading, not a diagnosis. Anything that lasts more than a fortnight, or that frightens you, belongs with a doctor rather than with a horoscope.",
        "upay_note": "A remedy is a practice, not a guarantee. Nothing here replaces medical, legal or financial advice, and a fast should be kept only if your health allows it.",
        "key_dates": "Key dates", "tip": "Tip for this period",
        "months_heading": "{year} month by month",
        "lucky_heading": "Colour and number of the day", "lucky_colour": "Colour", "lucky_number": "Number",
        "lucky_day_lord": "Chandra (Moon) supports your rashi today, so the day follows the lord of the weekday, {graha}.",
        "lucky_rashi_lord": "Chandra (Moon) is in a quieter place from your rashi today, so lean on your own rashi lord, {graha}.",
        "panchang_heading": "Panchang today", "vara": "Vara (day)", "tithi": "Tithi", "nakshatra": "Nakshatra",
        "sunrise": "Sunrise", "until": "until", "panchang_note": "Values at sunrise in {place}; times in IST.",
        "moon_heading": "Chandra (Moon) for your rashi",
        "moon_line": "Chandra is in {sign}, nakshatra {nakshatra} - house {house} from your rashi.",
        "chandra_bala_good": "Chandra bala: favourable", "chandra_bala_quiet": "Chandra bala: quieter day",
        "facts_heading": "Graha positions for {rashi}", "facts_as_of": "Positions on {date} (start of the period). "
        "Houses are whole-sign houses counted from {rashi}.",
        "col_graha": "Graha", "col_sign": "Sign (rashi)", "col_nakshatra": "Nakshatra", "col_house": "House from {rashi}",
        "col_motion": "Motion", "retrograde": "Retrograde", "direct": "Direct",
        "events_heading": "Sign changes and retrogrades in this period", "no_events": "No graha changes sign or direction in this period.",
        "col_date": "Date", "col_event": "What happens",
        "stays_heading": "Where the slow grahas stay", "col_from": "From", "col_to": "To",
        "saturn_heading": "Sade sati and dhaiya status",
        "eclipses_heading": "2027 eclipses, as seen from India",
        "eclipse_solar": "solar ",
        "eclipse_lunar": "lunar ",
        "eclipse_partial": "{date}: {what}eclipse in your house {house}. Partial from India - about {percent}% covered, around {time} IST. The tradition observes this one.",
        "eclipse_penumbral": "{date}: penumbral {what} eclipse in your house {house}. The Moon passes through the outer shadow and the change is barely visible; no sutak is observed, so it is not a date to plan around.",
        "eclipse_none": "{date}: {what} eclipse in your house {house}, not visible from India.",
        "faq_heading": "Common questions about {rashi} in {when}",
        "saturn_note_label": "What to do about it",
        "sade_sati_active": "Sade sati is active for {rashi}: {phase} phase, with Shani in house {house} from your rashi"
                            " (this phase: {start} to {end}).",
        "sade_sati_paused": "Sade sati is in progress for {rashi}, but Shani has stepped out of the three signs for now "
                            "(cycle: {start} to {end}).",
        "sade_sati_inactive": "Sade sati is not active for {rashi}. Shani is in house {house} from your rashi.",
        "dhaiya_active": "Shani dhaiya is active: Shani is in house {house} from your rashi ({start} to {end}).",
        "phase_rising": "rising (first)", "phase_peak": "peak (second)", "phase_setting": "setting (third)",
        "pending_title": "A new reading is being prepared",
        "pending_text": "The written reading for this period is on its way. Meanwhile, here are the exact planetary "
                        "facts for {rashi} - calculated with the Swiss Ephemeris, not estimated.",
        "stale_note": "This reading was written for {range}. The next one is being prepared.",
        "other_periods": "More {rashi} rashifal", "other_rashis": "{period} rashifal for other rashis",
        # The bridge after the summary. See _rashifal_reading_body.html for why it is here and not
        # only in the rail - the rail card sits about two thirds of the way down a 6,000px phone page.
        "bridge_text": "This reading is for everyone born under {rashi}. Your own chart narrows it "
                       "down - your lagna, all nine grahas and the dasha you are in.",
        "bridge_link": "See your free janam kundali",
        "cta_kundali_title": "Your own chart says more than your rashi",
        "cta_kundali_text": "A rashifal reads only your Moon sign. Your janam kundali shows your lagna, all nine grahas and your dasha - free.",
        "cta_kundali_button": "Create free Janam Kundali",
        "cta_chat_title": "Ask about your own chart",
        "cta_chat_text": "Career, marriage, this year - ask our AI astrologer, who reads your exact birth chart. First 2 answers free.",
        "cta_chat_button": "Start AI consultation",
        "about_heading": "How this rashifal is made",
        "about_text": "Planet positions, sign changes, retrograde dates, tithi and nakshatra on this page are calculated "
                      "with the Swiss Ephemeris (sidereal zodiac, Lahiri ayanamsa). The written reading interprets those "
                      "transits for {rashi} as the Moon sign (janma rashi); it is a general reading, not a personal birth-chart reading.",
        "disclaimer": "Astrology is a traditional faith-based practice. This rashifal is a general reading for a Moon sign, "
                      "offered for reflection and guidance only - not a prediction of certain events and not a substitute "
                      "for professional advice. For health, legal or financial matters, please consult a qualified professional.",
        "ist": "IST",
    },
    "mr": {
        "jumps_aria": "कोणत्याही भागावर जा",
        "back_to_top": "वर जा",
        "jump_career": "करिअर",
        "jump_money": "पैसा",
        "jump_property": "मालमत्ता",
        "jump_education": "शिक्षण",
        "jump_marriage": "विवाह",
        "jump_relationships": "नाती",
        "jump_health": "आरोग्य",
        "jump_dates": "महत्त्वाच्या तारखा",
        "jump_remedy": "उपाय",
        "ask_career": "तुमच्या {rashi} करिअरबद्दल विचारा",
        "ask_relationships": "तुमच्या {rashi} नात्यांबद्दल विचारा",
        "ask_health": "तुमच्या {rashi} आरोग्याबद्दल विचारा",
        "ask_dates": "या तारखा तुमच्या कुंडलीसाठी काय सांगतात, विचारा",
        "ask_remedy": "तुमच्या {rashi} कुंडलीसाठी कोणता उपाय, विचारा",
        "ask_job": "तुमच्या {rashi} नोकरीबद्दल विचारा",
        "ask_money": "तुमच्या {rashi} आर्थिक स्थितीबद्दल विचारा",
        "ask_marriage": "तुमच्या {rashi} विवाहाबद्दल विचारा",
        "ask_upay": "तुमच्या {rashi} कुंडलीसाठी कोणता उपाय, विचारा",
        "breadcrumb_home": "मुख्यपृष्ठ", "breadcrumb_rashifal": "राशिभविष्य",
        "period_covers": "कालावधी", "updated": "शेवटचे अपडेट", "language": "भाषा",
        "reading_heading": "राशिभविष्य", "reading_for": "कालावधी",
        "career_money": "करिअर आणि पैसा", "love_family": "प्रेम आणि कुटुंब", "health_wellbeing": "आरोग्य आणि स्वास्थ्य",
        "career_job": "करिअर आणि नोकरी", "business": "व्यवसाय", "money_finance": "पैसा आणि आर्थिक स्थिती",
        "property_vehicle": "मालमत्ता आणि वाहन", "education": "शिक्षण आणि परीक्षा",
        "foreign_travel": "परदेश प्रवास", "love": "प्रेम", "marriage": "विवाह",
        "family": "कुटुंब", "santati": "संतती", "bhagyoday": "भाग्योदय",
        "best_periods": "अनुकूल काळ", "caution_periods": "जपून वागण्याचा काळ",
        "upay": "उपाय", "gemstone": "रत्न",
        "gemstone_note": "रत्न संपूर्ण जन्मपत्रिका पाहून निवडले जाते, केवळ राशीवरून नाही - कोणता ग्रह कोणत्या स्थानाचा स्वामी आहे, कोण तुमच्यासाठी मारक आहे, आणि कोण आधीच बलवान आहे. म्हणूनच एकाच राशीच्या दोन माणसांना वेगळे रत्न सांगितले जाते. आधी आपली पत्रिका पाहा:",
        "health_note": "हे राशिभविष्य आहे, निदान नाही. कोणताही त्रास दोन आठवड्यांपेक्षा जास्त राहिला, किंवा भीती वाटली, तर त्याचे ठिकाण डॉक्टर आहे - ज्योतिष नाही.",
        "upay_note": "उपाय ही एक साधना आहे, कोणत्या परिणामाची हमी नाही. हे वैद्यकीय, कायदेशीर किंवा आर्थिक सल्ल्याचा पर्याय नाही, आणि व्रत प्रकृती पाहूनच ठेवावे.",
        "months_heading": "{year} महिन्या-महिन्याने",
        "key_dates": "महत्त्वाच्या तारखा", "tip": "या काळासाठी उपाय",
        "lucky_heading": "आजचा शुभ रंग आणि अंक", "lucky_colour": "शुभ रंग", "lucky_number": "शुभ अंक",
        "lucky_day_lord": "आज चंद्र तुमच्या राशीला अनुकूल आहे, म्हणून आजचा रंग वाराच्या स्वामीचा - {graha}.",
        "lucky_rashi_lord": "आज चंद्र तुमच्या राशीपासून शांत स्थानात आहे, म्हणून तुमच्या राशीस्वामीचा आधार घ्या - {graha}.",
        "panchang_heading": "आजचे पंचांग", "vara": "वार", "tithi": "तिथी", "nakshatra": "नक्षत्र",
        "sunrise": "सूर्योदय", "until": "पर्यंत", "panchang_note": "{place} येथील सूर्योदयाच्या वेळची स्थिती; वेळा भारतीय प्रमाणवेळेनुसार.",
        "moon_heading": "तुमच्या राशीसाठी चंद्र",
        "moon_line": "चंद्र {sign} राशीत, {nakshatra} नक्षत्रात - तुमच्या राशीपासून स्थान {house}.",
        "chandra_bala_good": "चंद्रबळ: अनुकूल", "chandra_bala_quiet": "चंद्रबळ: शांत दिवस",
        "facts_heading": "{rashi} राशीसाठी ग्रहस्थिती", "facts_as_of": "{date} रोजीची (कालावधीच्या सुरुवातीची) ग्रहस्थिती. "
        "स्थाने {rashi} राशीपासून मोजली आहेत.",
        "col_graha": "ग्रह", "col_sign": "राशी", "col_nakshatra": "नक्षत्र", "col_house": "{rashi} राशीपासून स्थान",
        "col_motion": "गती", "retrograde": "वक्री", "direct": "मार्गी",
        "events_heading": "या काळातील राशीबदल आणि वक्री-मार्गी तारखा", "no_events": "या काळात कोणताही ग्रह रास किंवा गती बदलत नाही.",
        "col_date": "तारीख", "col_event": "काय घडते",
        "stays_heading": "मंद गतीचे ग्रह कुठे आहेत", "col_from": "पासून", "col_to": "पर्यंत",
        "saturn_heading": "साडेसाती आणि अडीचकीची स्थिती",
        "eclipses_heading": "2027 ची ग्रहणे, भारतातून कशी दिसतील",
        "eclipse_solar": "सूर्य",
        "eclipse_lunar": "चंद्र",
        "eclipse_partial": "{date}: तुमच्या {ordinal} स्थानात {what}ग्रहण. भारतातून आंशिक - सुमारे {percent} टक्के भाग झाकलेला, {time} च्या सुमारास. परंपरा याला ग्रहण मानते आणि सुतक पाळते.",
        "eclipse_penumbral": "{date}: तुमच्या {ordinal} स्थानात उपच्छाया {what}ग्रहण. चंद्र पृथ्वीच्या बाहेरील छायेतून जातो आणि डोळ्याला फरक जवळपास जाणवत नाही; सुतक पाळले जात नाही, म्हणून ही सावधगिरीची तारीख नाही.",
        "eclipse_none": "{date}: तुमच्या {ordinal} स्थानात {what}ग्रहण, भारतातून दिसत नाही.",
        "faq_heading": "{rashi} राशी {when}: सामान्य प्रश्न",
        "saturn_note_label": "याचा व्यावहारिक अर्थ",
        "sade_sati_active": "{rashi} राशीला साडेसाती सुरू आहे: {phase}, शनी तुमच्या राशीपासून स्थान {house} मध्ये"
                            " (हा टप्पा: {start} ते {end}).",
        "sade_sati_paused": "{rashi} राशीची साडेसाती सुरू आहे, पण सध्या शनी त्या तीन राशींच्या बाहेर आहे (चक्र: {start} ते {end}).",
        "sade_sati_inactive": "{rashi} राशीला सध्या साडेसाती नाही. शनी तुमच्या राशीपासून स्थान {house} मध्ये आहे.",
        "dhaiya_active": "शनीची अडीचकी सुरू आहे: शनी तुमच्या राशीपासून स्थान {house} मध्ये ({start} ते {end}).",
        # One set of names for the three phases, everywhere (B4). app/pdf/labels.py and app/ai/prompts.py
        # both said पहिला / मधला / शेवटचा while this file said दुसरा (मधला) / तिसरा, so a reader who bought the
        # book after reading the free page met a different word for the same phase.
        "phase_rising": "पहिला टप्पा", "phase_peak": "मधला टप्पा", "phase_setting": "शेवटचा टप्पा",
        "pending_title": "नवीन राशिभविष्य तयार होत आहे",
        "pending_text": "या कालावधीचे लिखित राशिभविष्य लवकरच येथे दिसेल. तोपर्यंत {rashi} राशीसाठी अचूक ग्रहस्थिती पाहा - "
                        "स्विस एफेमेरिसने गणित केलेली, अंदाजे नाही.",
        "stale_note": "हे राशिभविष्य {range} या कालावधीसाठी लिहिले होते. पुढील राशिभविष्य तयार होत आहे.",
        "other_periods": "{rashi} राशीचे आणखी राशिभविष्य", "other_rashis": "इतर राशींचे {period} राशिभविष्य",
        "bridge_text": "हे भविष्य {rashi} राशीच्या सर्वांसाठी आहे. तुमची कुंडली ते अधिक नेमके करते - "
                       "तुमचे लग्न, नऊ ग्रह आणि सध्याची दशा.",
        "bridge_link": "तुमची मोफत जन्मकुंडली पाहा",
        "cta_kundali_title": "तुमची कुंडली राशीपेक्षा बरेच काही सांगते",
        "cta_kundali_text": "राशिभविष्य फक्त चंद्रराशीवर आधारित असते. जन्मकुंडलीत तुमचे लग्न, नऊ ग्रह आणि दशा दिसतात - मोफत.",
        "cta_kundali_button": "मोफत जन्मकुंडली बनवा",
        "cta_chat_title": "तुमच्या कुंडलीबद्दल प्रश्न विचारा",
        "cta_chat_text": "करिअर, विवाह, हे वर्ष - तुमची अचूक जन्मकुंडली वाचणाऱ्या AI ज्योतिषाला विचारा. पहिली 2 उत्तरे मोफत.",
        "cta_chat_button": "AI सल्ला सुरू करा",
        "about_heading": "हे राशिभविष्य कसे तयार होते",
        "about_text": "या पानावरील ग्रहस्थिती, राशीबदल, वक्री तारखा, तिथी आणि नक्षत्र स्विस एफेमेरिसने (निरयन राशिचक्र, लाहिरी "
                      "अयनांश) गणित केले आहेत. लिखित राशिभविष्य हे {rashi} या चंद्रराशीसाठी त्या गोचराचे विवेचन आहे; ते सर्वसाधारण "
                      "भविष्य आहे, वैयक्तिक जन्मकुंडलीचे नाही.",
        "disclaimer": "ज्योतिष ही एक पारंपरिक, श्रद्धेवर आधारित विद्या आहे. हे राशिभविष्य चंद्रराशीसाठीचे सर्वसाधारण विवेचन असून "
                      "केवळ चिंतन आणि मार्गदर्शनासाठी आहे - ही निश्चित घटनांची भविष्यवाणी नाही आणि व्यावसायिक सल्ल्याला पर्याय नाही. "
                      "आरोग्य, कायदेशीर किंवा आर्थिक बाबींसाठी कृपया पात्र तज्ज्ञांचा सल्ला घ्या.",
        "ist": "भारतीय वेळ",
    },
    "hi": {
        "jumps_aria": "किसी भाग पर जाइए",
        "back_to_top": "ऊपर जाइए",
        "jump_career": "करियर",
        "jump_money": "पैसा",
        "jump_property": "संपत्ति",
        "jump_education": "शिक्षा",
        "jump_marriage": "विवाह",
        "jump_relationships": "रिश्ते",
        "jump_health": "स्वास्थ्य",
        "jump_dates": "मुख्य तारीख़ें",
        "jump_remedy": "उपाय",
        "ask_career": "अपने {rashi} करियर के बारे में पूछिए",
        "ask_relationships": "अपने {rashi} रिश्तों के बारे में पूछिए",
        "ask_health": "अपने {rashi} स्वास्थ्य के बारे में पूछिए",
        "ask_dates": "ये तारीख़ें आपकी कुंडली के लिए क्या कहती हैं, पूछिए",
        "ask_remedy": "आपकी {rashi} कुंडली के लिए कौन सा उपाय, पूछिए",
        "ask_job": "अपनी {rashi} नौकरी के बारे में पूछिए",
        "ask_money": "अपनी {rashi} आर्थिक स्थिति के बारे में पूछिए",
        "ask_marriage": "अपने {rashi} विवाह के बारे में पूछिए",
        "ask_upay": "आपकी {rashi} कुंडली के लिए कौन सा उपाय, पूछिए",
        "breadcrumb_home": "मुखपृष्ठ", "breadcrumb_rashifal": "राशिफल",
        "period_covers": "अवधि", "updated": "अंतिम अपडेट", "language": "भाषा",
        "reading_heading": "राशिफल", "reading_for": "अवधि",
        "career_money": "करियर और धन", "love_family": "प्रेम और परिवार", "health_wellbeing": "स्वास्थ्य और दिनचर्या",
        "career_job": "करियर और नौकरी", "business": "व्यापार", "money_finance": "धन और आर्थिक स्थिति",
        "property_vehicle": "संपत्ति और वाहन", "education": "शिक्षा और प्रतियोगी परीक्षाएँ",
        "foreign_travel": "विदेश यात्रा", "love": "प्रेम", "marriage": "विवाह",
        "family": "परिवार", "santati": "संतान", "bhagyoday": "भाग्योदय",
        "best_periods": "अनुकूल समय", "caution_periods": "सावधानी का समय",
        "upay": "उपाय", "gemstone": "रत्न",
        "gemstone_note": "रत्न पूरी जन्म कुंडली देखकर चुना जाता है, केवल राशि से नहीं - कौन सा ग्रह किस भाव का स्वामी है, कौन आपके लिए मारक है, और कौन पहले से बलवान है। यही कारण है कि एक ही राशि के दो लोगों को परंपरा अलग रत्न बताती है। पहले अपनी कुंडली देखिए:",
        "health_note": "यह राशिफल है, निदान नहीं। कोई तकलीफ़ दो हफ़्ते से ज़्यादा रहे, या डराए, तो उसका ठिकाना डॉक्टर है - ज्योतिष नहीं।",
        "upay_note": "उपाय एक अभ्यास है, किसी परिणाम की गारंटी नहीं। यह चिकित्सा, कानूनी या आर्थिक सलाह का विकल्प नहीं है, और व्रत स्वास्थ्य की स्थिति देखकर ही रखना चाहिए।",
        "months_heading": "{year} महीने-दर-महीने",
        "key_dates": "महत्वपूर्ण तिथियाँ", "tip": "इस अवधि का उपाय",
        "lucky_heading": "आज का शुभ रंग और अंक", "lucky_colour": "शुभ रंग", "lucky_number": "शुभ अंक",
        "lucky_day_lord": "आज चंद्र आपकी राशि के अनुकूल है, इसलिए आज का रंग वार के स्वामी का - {graha}.",
        "lucky_rashi_lord": "आज चंद्र आपकी राशि से शांत भाव में है, इसलिए अपने राशि स्वामी का सहारा लें - {graha}.",
        "panchang_heading": "आज का पंचांग", "vara": "वार", "tithi": "तिथि", "nakshatra": "नक्षत्र",
        "sunrise": "सूर्योदय", "until": "तक", "panchang_note": "{place} में सूर्योदय के समय की स्थिति; समय भारतीय मानक समय में।",
        "moon_heading": "आपकी राशि के लिए चंद्र",
        "moon_line": "चंद्र {sign} राशि में, {nakshatra} नक्षत्र में - आपकी राशि से भाव {house}.",
        "chandra_bala_good": "चंद्र बल: अनुकूल", "chandra_bala_quiet": "चंद्र बल: शांत दिन",
        "facts_heading": "{rashi} राशि के लिए ग्रह स्थिति", "facts_as_of": "{date} (अवधि के आरंभ) की ग्रह स्थिति। "
        "भाव {rashi} राशि से गिने गए हैं।",
        "col_graha": "ग्रह", "col_sign": "राशि", "col_nakshatra": "नक्षत्र", "col_house": "{rashi} राशि से भाव",
        "col_motion": "गति", "retrograde": "वक्री", "direct": "मार्गी",
        "events_heading": "इस अवधि के राशि परिवर्तन और वक्री-मार्गी तिथियाँ", "no_events": "इस अवधि में कोई ग्रह राशि या गति नहीं बदलता।",
        "col_date": "तिथि", "col_event": "क्या होता है",
        "stays_heading": "धीमी गति के ग्रह कहाँ हैं", "col_from": "से", "col_to": "तक",
        "saturn_heading": "साढ़ेसाती और ढैया की स्थिति",
        "eclipses_heading": "2027 के ग्रहण, भारत से कैसे दिखेंगे",
        "eclipse_solar": "सूर्य",
        "eclipse_lunar": "चंद्र",
        "eclipse_partial": "{date}: आपके {ordinal} भाव में {what}ग्रहण। भारत से आंशिक - लगभग {percent} प्रतिशत भाग ढका, {time} बजे के आसपास। परंपरा इसे ग्रहण मानती है और सूतक का पालन करती है।",
        "eclipse_penumbral": "{date}: आपके {ordinal} भाव में उपच्छाया {what}ग्रहण। चंद्रमा पृथ्वी की बाहरी छाया से गुज़रता है और आँख को फ़र्क़ लगभग नहीं दिखता; सूतक नहीं रखा जाता, इसलिए यह सावधानी की तारीख़ नहीं है।",
        "eclipse_none": "{date}: आपके {ordinal} भाव में {what}ग्रहण, भारत से दिखाई नहीं देता।",
        "faq_heading": "{rashi} राशि {when}: आम सवाल",
        "saturn_note_label": "इसका व्यावहारिक मतलब",
        "sade_sati_active": "{rashi} राशि पर साढ़ेसाती चल रही है: {phase}, शनि आपकी राशि से भाव {house} में"
                            " (यह चरण: {start} से {end}).",
        "sade_sati_paused": "{rashi} राशि की साढ़ेसाती जारी है, पर अभी शनि उन तीन राशियों से बाहर है (चक्र: {start} से {end}).",
        "sade_sati_inactive": "{rashi} राशि पर अभी साढ़ेसाती नहीं है। शनि आपकी राशि से भाव {house} में है।",
        "dhaiya_active": "शनि की ढैया चल रही है: शनि आपकी राशि से भाव {house} में ({start} से {end}).",
        "phase_rising": "पहला चरण", "phase_peak": "दूसरा (मध्य) चरण", "phase_setting": "तीसरा चरण",
        "pending_title": "नया राशिफल तैयार हो रहा है",
        "pending_text": "इस अवधि का लिखित राशिफल जल्द ही यहाँ दिखेगा। तब तक {rashi} राशि के लिए सटीक ग्रह स्थिति देखें - "
                        "स्विस एफेमेरिस से गणना की हुई, अनुमानित नहीं।",
        "stale_note": "यह राशिफल {range} की अवधि के लिए लिखा गया था। अगला राशिफल तैयार हो रहा है।",
        "other_periods": "{rashi} राशि के और राशिफल", "other_rashis": "अन्य राशियों का {period} राशिफल",
        "bridge_text": "यह राशिफल {rashi} राशि के सभी लोगों के लिए है। आपकी कुंडली इसे और सटीक करती है - "
                       "आपका लग्न, नौ ग्रह और आपकी वर्तमान दशा।",
        "bridge_link": "अपनी मुफ़्त जन्मकुंडली देखें",
        "cta_kundali_title": "आपकी कुंडली राशि से कहीं अधिक बताती है",
        "cta_kundali_text": "राशिफल केवल चंद्र राशि पर आधारित होता है। जन्म कुंडली में आपका लग्न, नौ ग्रह और दशा दिखती है - मुफ़्त।",
        "cta_kundali_button": "मुफ़्त जन्म कुंडली बनाएँ",
        "cta_chat_title": "अपनी कुंडली के बारे में पूछें",
        "cta_chat_text": "करियर, विवाह, यह वर्ष - आपकी सटीक जन्म कुंडली पढ़ने वाले AI ज्योतिषी से पूछें। पहले 2 उत्तर मुफ़्त।",
        "cta_chat_button": "AI परामर्श शुरू करें",
        "about_heading": "यह राशिफल कैसे बनता है",
        "about_text": "इस पृष्ठ की ग्रह स्थिति, राशि परिवर्तन, वक्री तिथियाँ, तिथि और नक्षत्र स्विस एफेमेरिस (निरयन राशिचक्र, लाहिरी "
                      "अयनांश) से गणना किए गए हैं। लिखित राशिफल {rashi} चंद्र राशि के लिए उसी गोचर की व्याख्या है; यह सामान्य "
                      "राशिफल है, व्यक्तिगत जन्म कुंडली का नहीं।",
        "disclaimer": "ज्योतिष एक पारंपरिक, आस्था पर आधारित विद्या है। यह राशिफल चंद्र राशि के लिए सामान्य व्याख्या है और केवल "
                      "आत्मचिंतन व मार्गदर्शन के लिए है - यह निश्चित घटनाओं की भविष्यवाणी नहीं है और पेशेवर सलाह का विकल्प नहीं है। "
                      "स्वास्थ्य, कानूनी या आर्थिक विषयों में कृपया योग्य विशेषज्ञ से सलाह लें।",
        "ist": "भारतीय समय",
    },
}

_EVENT_TEXT = {
    "en": {"ingress": "{graha} enters {sign} - house {house} from your rashi",
           "ingress_retro": "{graha}, moving retrograde, re-enters {sign} - house {house} from your rashi",
           "retrograde": "{graha} turns retrograde in {sign} - house {house} from your rashi",
           "direct": "{graha} turns direct in {sign} - house {house} from your rashi"},
    "mr": {"ingress": "{graha} {sign} राशीत प्रवेश करतो - तुमच्या राशीपासून {ordinal} स्थान",
           "ingress_retro": "वक्री {graha} पुन्हा {sign} राशीत येतो - तुमच्या राशीपासून {ordinal} स्थान",
           "retrograde": "{graha} {sign} राशीत वक्री होतो - तुमच्या राशीपासून {ordinal} स्थान",
           "direct": "{graha} {sign} राशीत मार्गी होतो - तुमच्या राशीपासून {ordinal} स्थान"},
    "hi": {"ingress": "{graha} {sign} राशि में प्रवेश करता है - आपकी राशि से {ordinal} भाव",
           "ingress_retro": "वक्री {graha} फिर {sign} राशि में आता है - आपकी राशि से {ordinal} भाव",
           "retrograde": "{graha} {sign} राशि में वक्री होता है - आपकी राशि से {ordinal} भाव",
           "direct": "{graha} {sign} राशि में मार्गी होता है - आपकी राशि से {ordinal} भाव"},
}


def normalise_language(code: str | None) -> str | None:
    """'en' for None/empty, the code if supported, None for anything else (-> 404)."""
    if not code:
        return "en"
    return code if code in LANGUAGES else None


def rashi_name(index: int, language: str) -> str:
    sign = sign_info(index - 1)
    if language == "en":
        return sign["key"]  # English readers search by zodiac sign: Aries ... Pisces (the Sanskrit name is secondary)
    if language == "mr":
        return _MR_SIGN.get(index, sign["devanagari"])
    return sign["devanagari"]


def rashi_names(slug: str) -> dict:
    """Every way a rashi is named: `en` Libra, `hi` तुला, `mr` तूळ, `sanskrit` Tula, `latin` Tula / Kumbh / Singh (the
    transliteration Hindi and Marathi searchers type), plus `english`, `devanagari`, `index`, `slug` (internal key)."""
    index = RASHI_SLUGS.index(slug) + 1
    sign = sign_info(index - 1)
    return {"slug": slug, "index": index, "english": sign["key"], "sanskrit": sign["name"],
            "latin": URL_RASHI_SLUGS["hi"][slug].capitalize(), "devanagari": sign["devanagari"],
            **{code: rashi_name(index, code) for code in LANGUAGES}}


def sign_name(sign: dict, language: str) -> str:
    """A sign in running facts (tables, events): English pages give both names, "Virgo (Kanya)"."""
    if language == "en":
        info = sign_info(sign["index"] - 1)
        return f"{info['key']} ({info['name']})"
    return rashi_name(sign["index"], language)


def graha_name(graha: dict, language: str) -> str:
    if language == "en":
        english = _EN_GRAHA[graha["key"]]
        return english if graha["name"] == english else f"{english} ({graha['name']})"
    if language == "mr":
        return _MR_GRAHA.get(graha["key"], graha["devanagari"])
    return graha["devanagari"]


def nakshatra_name(nakshatra: dict, language: str) -> str:
    if language == "en":
        return nakshatra["name"]
    if language == "mr":
        return _MR_NAKSHATRA.get(nakshatra["name"], nakshatra["devanagari"])
    return nakshatra["devanagari"]


def tithi_name(tithi: dict, language: str) -> str:
    if language == "en":
        return f"{tithi['paksha']['name']} {tithi['name']}"
    name = _HI_TITHI.get(tithi["name"], tithi["devanagari"]) if language == "hi" else tithi["devanagari"]
    return f"{tithi['paksha']['devanagari']} {name}"


def place_name(name: str, language: str) -> str:
    return name if language == "en" else _PLACES.get(name, name)


def weekday_name(day: dt.date, language: str) -> str:
    return _WEEKDAYS[language][day.weekday()]


def format_date(value: str | dt.date, language: str, weekday: bool = False) -> str:
    day = dt.date.fromisoformat(value[:10]) if isinstance(value, str) else value
    text = f"{day.day} {_MONTHS[language][day.month - 1]} {day.year}"
    return f"{weekday_name(day, language)}, {text}" if weekday else text


def format_range(start: str, end: str, language: str, compact: bool = False) -> str:
    """"28 सितंबर 2026 – 4 अक्टूबर 2026", or compact "28 सितंबर – 4 अक्टूबर 2026".

    `compact` drops the year from the first date when both fall in the same year. It exists for the weekly
    hub, whose title has a length budget the page body does not: a <title> is cut at around 60 characters in
    a result list, and eleven wasted characters there push the Devanagari phrase a searcher actually typed
    out of what they can see. The hub prints the SAME compact string on the page, so its heading and its
    title cannot date the same week differently.
    """
    if start == end:
        return format_date(start, language, weekday=True)
    if compact:
        # THE FIRST YEAR IS ALWAYS DROPPED, including across a new year. "28 December – 3 January
        # 2027" is not ambiguous: December comes before January, so the December is 2026, and a
        # reader resolves that without being told. The rule used to apply only WITHIN a year, which
        # left exactly one week a year - the one spanning the turn - carrying both years and
        # pushing the weekly hub's <title> past sixty characters in all three trees at once. It is
        # the longest week of the year and it is also the one most worth being found in.
        # An UNSPACED en dash, which is what a date range takes anyway, and two characters the
        # weekly title does not have to spare. The long form below keeps the spaced dash: it sits in
        # running prose where the operands are further apart.
        first = dt.date.fromisoformat(start[:10])
        if start[:7] == end[:7]:
            return f"{first.day}–{format_date(end, language)}"
        return f"{first.day} {_MONTHS[language][first.month - 1]}–{format_date(end, language)}"
    return f"{format_date(start, language)} – {format_date(end, language)}"


def format_time(iso_datetime: str, language: str, reference_date: str | None = None) -> str:
    """'20:01' or, when the moment falls on another day than `reference_date`, '22 September 2026, 07:07'."""
    date_part, time_part = iso_datetime[:10], iso_datetime[11:16]
    if reference_date and date_part != reference_date:
        return f"{format_date(date_part, language)}, {time_part}"
    return time_part


def format_timestamp(iso_utc: str, language: str) -> str:
    from .periods import IST

    moment = dt.datetime.fromisoformat(iso_utc).astimezone(IST)
    return f"{format_date(moment.date(), language)}, {moment:%H:%M} {UI[language]['ist']}"


def period_label(period: str, language: str) -> str:
    """The label for a period. A dated month names itself ("जनवरी 2027"); everything else is fixed.

    "मासिक" is right for the rolling page and wrong for january-2027, which exists precisely so a
    reader can see which month they are looking at.
    """
    # A DATED YEAR NAMES ITSELF TOO, for the same reason a dated month does: "वार्षिक" is right for
    # the rolling page and wrong for a page that exists so a reader can see WHICH year they are on.
    # The year alone, in every tree - a four-digit number reads the same in all three, and the
    # surrounding copy already says what it is.
    if (named_year := dated_year(period)) is not None:
        return str(named_year)
    named = dated_month(period)
    if not named:
        return PERIOD_LABELS[language][period]
    year, month = named
    return f"{month_name(month, language)} {year}"


def ordinal(house: int, language: str) -> str:
    return str(house) if language == "en" else _ORDINALS[language][house - 1]


def ordinal_oblique(house: int, language: str) -> str:
    """The ordinal as it must read BEFORE an inflected noun: "आठवें भाव में", "आठव्या स्थानात"."""
    return str(house) if language == "en" else _ORDINALS_OBLIQUE[language][house - 1]


def describe_event(event: dict, language: str) -> str:
    if event["type"] == "ingress":
        kind, sign = ("ingress_retro" if event.get("retrograde_entry") else "ingress"), event["to_sign"]
    else:
        kind, sign = event["direction"], event["sign"]
    return _EVENT_TEXT[language][kind].format(graha=graha_name(event["graha"], language), sign=sign_name(sign, language),
                                              house=event["house"], ordinal=ordinal(event["house"], language))


def month_name(month: int, language: str) -> str:
    """The month as this tree writes it: "September", "सितंबर", "सप्टेंबर"."""
    return _MONTHS[language][month - 1]


def date_range(start: "dt.date", end: "dt.date") -> str:
    """"Sep 2026-Feb 2027" - the months a window actually covers, for a title a searcher can date.

    A 6-month page titled "Next 6 Months" tells a searcher nothing about WHICH six months, and in a result
    list next to eleven other horoscope sites that is the whole difference between a click and a scroll.
    Always both months and both years, even inside one year: "Sep-Dec" saves five characters and makes the
    reader work out the year from context, which is the opposite of the job here.
    """
    return f"{_MONTHS['en'][start.month - 1][:3]} {start.year}-{_MONTHS['en'][end.month - 1][:3]} {end.year}"


def _fill(template: str, slug: str, language: str, year: int | None = None, month: str = "",
          covers: str = "") -> str:
    """`year`, `month` and `covers` come from the page's own window. Only the templates that spell a
    placeholder use it; `str.format` ignores a keyword no template mentions, so the other periods are
    untouched by all three."""
    names = rashi_names(slug)
    # `month` is this tree's spelling, `month_latin` the English one. The Latin half of a Devanagari title
    # exists for people typing "dhanu rashifal september 2026"; putting सितंबर inside it answers neither
    # query well, so each half of the title stays in one script.
    return template.format(n=names[language], e=names["english"], s=names["sanskrit"], l=names["latin"],
                           year="" if year is None else year, month=month, covers=covers,
                           month_latin=_MONTHS["en"][_MONTHS[language].index(month)] if month else "")


# A DATED MONTH TITLES AS A MONTHLY PAGE. The monthly template already reads "{n} राशिफल {month}
# {year}", which is exactly what january-2027 wants - it was only ever filled with whatever month
# the reader happened to arrive in. `base_period` makes the dated page fill it with its own.
def page_title(slug: str, period: str, language: str, year: int | None = None, month: str = "",
               covers: str = "") -> str:
    return _fill(_TITLES[language][base_period(period)][0], slug, language, year, month, covers)


def page_h1(slug: str, period: str, language: str, year: int | None = None, month: str = "",
            covers: str = "") -> str:
    return _fill(_TITLES[language][base_period(period)][1], slug, language, year, month, covers)


def page_meta(slug: str, period: str, language: str, year: int | None = None, month: str = "",
              covers: str = "") -> str:
    return _fill(_META[language][base_period(period)], slug, language, year, month, covers)


def _fill_hub(template: str, covers: str) -> str:
    """`str.format` ignores a keyword no template mentions, so the DAILY hub is untouched by `covers` - and
    it should be: a page titled "Aaj Ka Rashifal" is about today, and dating it would make the title stale
    the moment the date passes while the page is still correct."""
    return template.format(covers=covers).replace("  ", " ").strip(" ,–-")


def hub_title(period: str, language: str, covers: str = "") -> str:
    """Hub = all 12 rashis on one page. `period` is "today" (daily hub) or "weekly".

    THE WEEKLY HUB IS DATED, in the title and the H1. "Saptahik Rashifal" is true of every week ever
    published, and in a result list beside eleven other sites saying the same thing there is nothing to
    choose between them; "28 सितंबर – 4 अक्टूबर" says this one is about the week the searcher is in. Same
    reasoning as the English 6-month and yearly titles, which had the same problem and the same fix.

    The range is passed in rather than computed here, because the page has already worked out its own window
    and a second computation of it is a second thing that can disagree with the date printed on the page.
    """
    return _fill_hub(_HUBS[language][period][0], covers)


def hub_h1(period: str, language: str, covers: str = "") -> str:
    return _fill_hub(_HUBS[language][period][1], covers)


def hub_meta(period: str, language: str, covers: str = "") -> str:
    return _fill_hub(_HUBS[language][period][2], covers)
