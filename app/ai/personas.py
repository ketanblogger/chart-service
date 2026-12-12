"""The named AI astrologers: what each one actually does differently, and what none of them is.

THE DECISION, 5 December (3 of 3): three or four named AI astrologer personas with illustrated
faces, never photographs of real people, each badged "AI astrologer".

WHY A PERSONA HAS TO CHANGE THE ANSWER. Three faces over one model that replies identically to all
of them is decoration pretending to be a choice, and on a site whose whole argument is that it
computes rather than performs, that is the wrong kind of lie to tell for a prettier page. So a
persona here is a FOCUS, not a personality: choosing one appends a short block to the system prompt
saying what this conversation leads with. The reader gets a different reading because they asked a
different question of the same chart - which is what choosing an astrologer means anywhere else.

WHAT THEY ARE NOT, and the badge says so on every card: not people. Not a photograph, not a name
borrowed from anybody living or dead, not a claim of experience or lineage. Each face is drawn here
in SVG - this repository is public and AGPL, so there is no stock art and nothing traced.

THE PROMPT IS APPENDED, NEVER WOVEN IN. The chat's system prompt is the cached prefix of every paid
conversation on this site. A persona block goes after it, beside the style rule, in the part that
already varies per chat - and a conversation with NO persona chosen gets exactly the bytes it gets
today. That is also the honest default: the astrologer you have been talking to is unchanged.
"""

from __future__ import annotations

#: The personas. `key` is stored on the session; `focus` is the only thing that reaches the model.
#:
#: Three, not four. Each one has to correspond to something the engine genuinely computes and the
#: chat can genuinely lead with - timing, remedies, compatibility - and a fourth invented to round
#: out a row of cards would be the decoration this module exists to avoid.
PERSONAS = ("kaal", "upaya", "sangati")

#: What each persona leads with, in English, appended to the system prompt. Written as instructions
#: about EMPHASIS, never as permission: nothing here loosens a safety rule, promises an outcome, or
#: authorises a prediction of harm. The base prompt still governs all of that.
FOCUS = {
    "kaal": (
        "This conversation is led by the timing astrologer. Lead with WHEN: the mahadasha and "
        "antardasha running now with their dates, the transits that open and close windows, and "
        "the dated periods in the chart. Where a question has no timing in it, answer it and then "
        "say what the chart's dates add. Never attach an outcome to a date."),
    "upaya": (
        "This conversation is led by the remedies astrologer. Lead with what the tradition "
        "PRESCRIBES for this chart: the mantra, the fast, the daan, the discipline - naming the "
        "graha each one addresses and the texts it comes from. Say plainly that a remedy is a "
        "practice, not a guarantee, and never present one as a substitute for medical, legal or "
        "financial advice."),
    "sangati": (
        "This conversation is led by the compatibility astrologer. Lead with RELATIONSHIPS: the "
        "seventh house and its lord, Venus and Mars, the Moon's nakshatra, and what guna milan "
        "does and does not measure. Never say a match is doomed, never tell anybody to leave or "
        "stay, and say that a chart describes tendencies between two people and not their worth."),
}

#: Name, one line of what they do, and the face drawn for them. Three languages, same keys, because
#: a persona whose card is half in English is a worse card than one that is not offered at all.
COPY = {
    "en": {
        "heading": "Choose an AI astrologer",
        "intro": "Each one reads the same chart and leads with something different. None of them "
                 "is a person: every reply is written by a language model from what this site's "
                 "engine computed for your birth details.",
        "badge": "AI astrologer",
        "none": "No preference",
        "none_sub": "Answers your question first, whatever it is about.",
        "people": {
            "kaal": ("Kaal", "Dates and periods", "Leads with when: your dasha, its end date, and "
                                                  "the transits that open and close windows."),
            "upaya": ("Upaya", "Remedies from the texts", "Leads with what the tradition prescribes "
                                                          "- mantra, fast, daan - and which graha "
                                                          "each one addresses."),
            "sangati": ("Sangati", "Marriage and matching", "Leads with the seventh house, Venus "
                                                            "and Mars, and what guna milan does "
                                                            "and does not measure."),
        },
    },
    "hi": {
        "heading": "एक AI ज्योतिषी चुनें",
        "intro": "तीनों एक ही कुंडली पढ़ते हैं और अलग-अलग बात से शुरू करते हैं। इनमें से कोई व्यक्ति नहीं है: "
                 "हर उत्तर एक भाषा मॉडल लिखता है, उन्हीं गणनाओं से जो इस साइट का इंजन आपकी जन्म जानकारी से "
                 "करता है।",
        "badge": "AI ज्योतिषी",
        "none": "कोई पसंद नहीं",
        "none_sub": "आपका प्रश्न जिस बारे में हो, पहले उसी का उत्तर।",
        "people": {
            "kaal": ("काल", "तिथियाँ और दशाएँ", "शुरुआत समय से: आपकी दशा, उसकी समाप्ति तिथि, और वे गोचर "
                                               "जो अवधि खोलते और बंद करते हैं।"),
            "upaya": ("उपाय", "ग्रंथों से उपाय", "शुरुआत परंपरा के विधान से - मंत्र, व्रत, दान - और हर उपाय "
                                                "किस ग्रह के लिए है।"),
            "sangati": ("संगति", "विवाह और मिलान", "शुरुआत सप्तम भाव, शुक्र और मंगल से, और गुण मिलान क्या "
                                                   "मापता है और क्या नहीं।"),
        },
    },
    "mr": {
        "heading": "एक AI ज्योतिषी निवडा",
        "intro": "तिघेही तीच कुंडली वाचतात आणि वेगळ्या गोष्टीपासून सुरुवात करतात. यांपैकी कोणीही व्यक्ती नाही: "
                 "प्रत्येक उत्तर एक भाषा मॉडेल लिहिते, याच साइटच्या इंजिनाने तुमच्या जन्मतपशिलांवरून केलेल्या "
                 "गणितांवरून.",
        "badge": "AI ज्योतिषी",
        "none": "कोणतीही पसंती नाही",
        "none_sub": "तुमचा प्रश्न ज्याबद्दल असेल, आधी त्याचेच उत्तर.",
        "people": {
            "kaal": ("काल", "तारखा आणि दशा", "सुरुवात वेळेपासून: तुमची दशा, तिची समाप्ती तारीख, आणि कालखंड "
                                             "उघडणारे व बंद करणारे गोचर."),
            "upaya": ("उपाय", "ग्रंथांतील उपाय", "सुरुवात परंपरेच्या विधानापासून - मंत्र, व्रत, दान - आणि "
                                                "प्रत्येक उपाय कोणत्या ग्रहासाठी."),
            "sangati": ("संगती", "विवाह आणि गुणमेलन", "सुरुवात सप्तम स्थान, शुक्र आणि मंगळ यांपासून, आणि "
                                                      "गुणमेलन काय मोजते व काय नाही."),
        },
    },
}


def languages() -> tuple[str, ...]:
    """Only languages with a complete card set. A half-translated chooser is never shown."""
    return tuple(lang for lang, copy in COPY.items()
                 if set(copy["people"]) == set(PERSONAS)
                 and all(all(part.strip() for part in copy["people"][key]) for key in PERSONAS))


def valid(key: str | None) -> str | None:
    """The stored key, or None. Anything unrecognised is None - never passed through to a prompt."""
    return key if key in PERSONAS else None


def focus_rule(key: str | None) -> str:
    """The block appended to the system prompt. "" when nothing was chosen, byte for byte.

    THE DEFAULT IS SILENCE, and it has to be: the chat's system prompt is the cached prefix of every
    paid conversation here, and a chat with no persona must be exactly the chat it is today.
    """
    chosen = valid(key)
    if not chosen:
        return ""
    return f"\n# The focus of this conversation\n\n{FOCUS[chosen]}\n"


def cards(lang: str) -> list[dict]:
    """The chooser, for the page. [] in a language whose cards are not complete."""
    if lang not in languages():
        return []
    copy = COPY[lang]
    out = []
    for key in PERSONAS:
        name, role, blurb = copy["people"][key]
        out.append({"key": key, "name": name, "role": role, "blurb": blurb,
                    "badge": copy["badge"], "face": key})
    return out


__all__ = ["COPY", "FOCUS", "PERSONAS", "cards", "focus_rule", "languages", "valid"]
