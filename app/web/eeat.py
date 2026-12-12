"""Who wrote a page, when it was last touched, and how its numbers were worked out.

These are the signals search guidelines group under experience, expertise, authoritativeness and
trust, and they are worth having for a plainer reason: a reader who is told how a date was arrived
at can decide whether to believe it. A page that states a transit to the day and says nothing about
where the figure came from is asking to be taken on faith.

EVERY CLAIM HERE HAS TO BE TRUE. The byline says the editorial team wrote and reviewed the page, and
for the hand-written year readings it did. The method box names the Swiss Ephemeris and the Lahiri
(Chitrapaksha) ayanamsa because that is what app/engine/core.py actually sets - not because those
are impressive words. If the engine ever changes, this copy is wrong and tests/test_seo.py should
fail rather than the page quietly misdescribe itself.

The wording follows app/web/mantra_copy.py, which carried the site's first byline: the brand stays
in Latin script in every tree, because "रashiकुंडली" is not a word in either script.
"""
from __future__ import annotations

#: Who wrote it. Present tense, no individual named - the decision is attributed, not the person.
BYLINE = {
    "en": "Written and reviewed by the RashiKundli editorial team",
    "hi": "RashiKundli संपादकीय टीम द्वारा लिखित और समीक्षित",
    "mr": "RashiKundli संपादकीय टीमने लिहिलेले आणि तपासलेले",
}

#: The author named in Article schema. An organisation, never a person - the site's standing rule
#: is that the decision is attributed and the individual is not.
AUTHOR_NAME = "RashiKundli editorial team"

UPDATED_LABEL = {"en": "Last updated", "hi": "अंतिम अद्यतन", "mr": "शेवटचे अद्यतन"}

#: The heading of the method box.
METHOD_HEADING = {
    "en": "How this is calculated",
    "hi": "यह गणना कैसे की जाती है",
    "mr": "ही गणना कशी केली जाते",
}

#: What the box says. Three short claims, each of which is checkable against the code: the ephemeris,
#: the zodiac and ayanamsa, and the fact that the interpretation is written by people while the dates
#: are not. The last one matters most - it is the honest description of how these pages are made.
METHOD_POINTS = {
    "en": [
        "Every planetary position and date on this page is computed with the Swiss Ephemeris, not "
        "copied from an almanac or another website.",
        "The sidereal zodiac is used with the Lahiri (Chitrapaksha) ayanamsa, which is the standard "
        "followed by the Indian ephemeris and by most Vedic astrologers.",
        "Eclipse visibility is calculated for India specifically, so a page says partial or not "
        "visible where that is what you would actually see.",
        "The dates are calculated; the interpretation around them is written and reviewed by a "
        "person. Nothing on this page is generated and published without being read first.",
    ],
    "hi": [
        "इस पृष्ठ पर हर ग्रह स्थिति और तारीख़ Swiss Ephemeris से गणना की गई है - किसी पंचांग या "
        "किसी दूसरी वेबसाइट से नहीं ली गई है।",
        "निरयन (सायडरियल) राशिचक्र और लाहिड़ी (चित्रपक्ष) अयनांश का प्रयोग किया गया है, जो भारतीय "
        "पंचांग और अधिकांश वैदिक ज्योतिषियों का मानक है।",
        "ग्रहण की दृश्यता भारत के लिए अलग से गणना की जाती है, इसलिए जहाँ आंशिक या अदृश्य लिखा है, "
        "वहाँ वास्तव में वही दिखेगा।",
        "तारीख़ें गणना से आती हैं; उनके आसपास का विश्लेषण व्यक्ति लिखता और जाँचता है। इस पृष्ठ पर "
        "कुछ भी बिना पढ़े प्रकाशित नहीं होता।",
    ],
    "mr": [
        "या पानावरील प्रत्येक ग्रहस्थिती आणि तारीख Swiss Ephemeris वापरून गणली आहे - कोणत्या "
        "पंचांगातून किंवा दुसऱ्या संकेतस्थळावरून घेतलेली नाही.",
        "निरयन राशिचक्र आणि लाहिरी (चित्रपक्ष) अयनांश वापरले आहेत, जे भारतीय पंचांग आणि बहुतेक "
        "वैदिक ज्योतिषांचे प्रमाण आहे.",
        "ग्रहणाची दृश्यता भारतासाठी स्वतंत्रपणे गणली जाते, म्हणून जिथे आंशिक किंवा अदृश्य लिहिले "
        "आहे तिथे प्रत्यक्षात तेच दिसेल.",
        "तारखा गणनेतून येतात; त्यांच्याभोवतीचे विवेचन माणूस लिहितो आणि तपासतो. या पानावर काहीही "
        "न वाचता प्रकाशित होत नाही.",
    ],
}


def block(language: str, updated: str | None = None) -> dict:
    """The context a page needs to render its EEAT block. Falls back to English for an unknown tree."""
    lang = language if language in BYLINE else "en"
    return {
        "byline": BYLINE[lang],
        "updated_label": UPDATED_LABEL[lang],
        "updated": updated or "",
        "method_heading": METHOD_HEADING[lang],
        "method_points": METHOD_POINTS[lang],
    }
