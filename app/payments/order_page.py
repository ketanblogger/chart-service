"""Texts of the permanent purchase page /order/{token} in the ORDER's language (en / hi / mr).

The language is the one stored on the order: the report language the buyer chose, or - for a consultation purchase -
the language of that consultation. `context(order, view)` returns everything templates/order.html prints, so the
route (app/web/routes.py `order_page`) only has to pass it on and render the page with `<html lang>` = `lang`.

The status title / text are the server-rendered first paint of what static/js/pay.js `AstroPay.describe(view, lang)`
shows after its refresh; tests/test_payments.py asserts that the two are word-for-word identical in all three
languages, so the page never flickers between two wordings. Vocabulary follows each tree's page copy (Hindi सवाल,
Marathi प्रश्न).
"""

import datetime as dt

from . import gst
from .catalogue import report_product

LANGS = ("en", "hi", "mr")
_IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
_MONTHS = {
    "en": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
    "hi": ["जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर"],
    "mr": ["जानेवारी", "फेब्रुवारी", "मार्च", "एप्रिल", "मे", "जून", "जुलै", "ऑगस्ट", "सप्टेंबर", "ऑक्टोबर", "नोव्हेंबर", "डिसेंबर"],
}
LANGUAGE_NAMES = {"en": {"en": "English", "hi": "Hindi", "mr": "Marathi"},
                  "hi": {"en": "अंग्रेज़ी", "hi": "हिन्दी", "mr": "मराठी"},
                  "mr": {"en": "इंग्रजी", "hi": "हिंदी", "mr": "मराठी"}}
#: What each product is CALLED to the customer, in their own language - on the order page and in every
#: order e-mail.
#:
#: WHY THIS IS NOT JUST `catalogue.product_name()`. The catalogue carries Hindi and Marathi for the two
#: renamed reports and nothing for the rest: ask it for `matching-report` in Hindi and it answers in
#: English, and for a consultation tier it answers with the product id. Replacing this table with
#: catalogue lookups would therefore have shown "consultation-basic" to a paying customer. So the
#: catalogue is the authority on the NAMES IT HAS, this table holds the translations it does not, and
#: `tests/test_order_page_web.py` fails if the two disagree, or if the catalogue names a
#: product this table has no words for.
PRODUCT_NAMES = {
    # RENAMED 5 DECEMBER, and these two must match `catalogue.product_name()` exactly - a customer who
    # bought Jeevan Darpan may not be e-mailed about a "Detailed Janam Kundali Report". The product IDS
    # are unchanged, which is what keeps paid orders and entitlements valid across the rename.
    "kundali-report": {"en": "Jeevan Darpan", "hi": "जीवन दर्पण", "mr": "जीवन दर्पण"},
    "kundali-report-simple": {"en": "Kundli Darshan", "hi": "कुंडली दर्शन", "mr": "कुंडली दर्शन"},
    "matching-report": {"en": "Kundali Matching Report", "hi": "कुंडली मिलान रिपोर्ट", "mr": "कुंडली गुणमेलन अहवाल"},
    # THE WORDS ON THE COVER. Both of these were missing, so the e-mail fell through to the name
    # stored on the order and told a Hindi buyer their "Numerology Report" was being prepared - in
    # Latin, in a Devanagari message, about a book whose own cover says अंक ज्योतिष रिपोर्ट. With no
    # stored name it was worse: the raw product id. Taken from app/pdf/labels.py so the cover and the
    # e-mail cannot drift apart.
    "numerology-report": {"en": "Numerology Report", "hi": "अंक ज्योतिष रिपोर्ट", "mr": "अंकज्योतिष अहवाल"},
    # RENAMED ON THE BUYER PATH ONLY, and this one DELIBERATELY BREAKS the rule four lines above.
    # (57) renames what Google and the buyer see and freezes the book - cover, headers, prompts - so
    # that no generated book has to be thrown away. The consequence, which is worth saying plainly:
    # a buyer is e-mailed about "Varshphal 2027" and opens a PDF whose cover still reads "Varsh
    # Darpan 2027". That is the decision as written, not an oversight here, and the cover is a one
    # line change whenever he wants the two to agree again.
    "varsh-darpan-2027": {"en": "Varshphal 2027", "hi": "वर्षफल 2027", "mr": "वर्षफळ 2027"},
    "mangal-dosha-remedy": {"en": "Mangal Dosha Remedy Guide", "hi": "मंगल दोष उपाय मार्गदर्शिका", "mr": "मंगळ दोष उपाय मार्गदर्शिका"},
    "sade-sati-guide": {"en": "Sade Sati Guide", "hi": "साढ़े साती मार्गदर्शिका", "mr": "साडेसाती मार्गदर्शिका"},
    # the two consultation tiers, and the id they were sold under before the tiers existed
    "consultation-basic": {"en": "AI consultation: {n} questions + Kundali PDF report", "hi": "AI ज्योतिष परामर्श: {n} सवाल + कुंडली PDF रिपोर्ट",
                           "mr": "AI ज्योतिष सल्ला: {n} प्रश्न + कुंडली PDF अहवाल"},
    "consultation-premium": {"en": "AI consultation: {n} questions + the detailed Kundali book",
                             "hi": "AI ज्योतिष परामर्श: {n} सवाल + विस्तृत कुंडली पुस्तिका",
                             "mr": "AI ज्योतिष सल्ला: {n} प्रश्न + सविस्तर कुंडली पुस्तिका"},
    "consultation-pack": {"en": "AI consultation: {n} questions + Kundali PDF report", "hi": "AI ज्योतिष परामर्श: {n} सवाल + कुंडली PDF रिपोर्ट",
                          "mr": "AI ज्योतिष सल्ला: {n} प्रश्न + कुंडली PDF अहवाल"},
}

LABELS = {
    # `amount` is the single row shown for a sale with no recorded tax (anything paid before 2026-09-28).
    # `price_before_tax` / `gst` / `total` replace it once there is a split to show: three rows, because a
    # customer asks exactly one question about a charge that is not the round number they expected, and it
    # deserves an answer on the page rather than in an e-mail. "{rate}" is the rate that was CHARGED on this
    # order, not the rate configured today - a page about a past payment must state the past rate.
    #
    # "Price before GST" rather than "Price", and that wording is deliberate in BOTH modes rather than a
    # third variant: under inclusive pricing this row is SMALLER than the price the page advertised, and
    # calling it "Price" there would raise the very question the breakdown exists to answer.
    "en": {"title": "Your order", "description": "Your purchase: payment status and downloads.", "heading": "Your order",
           "problem": "Problem with this order?",
        # THE ONE-TAP RATING, shown only once the report has actually been delivered. No comment box:
        # a free-text field is somewhere for a customer to type their name, their birth details or
        # their phone number, and the simplest way not to hold any of those is to have nowhere to
        # put them. Nothing is shown publicly until five real ratings exist.
        "rate_prompt": "Was the report useful?", "rate_thanks": "Thank you - recorded.",
        "rate_failed": "Could not record that. Your report is unaffected.",
        "rate_aria": "Rate this report {n} out of 5",
           "purchase": "Purchase", "amount": "Amount", "paid_on": "Paid on", "report_language": "Report language",
           "price_before_tax": "Price before GST", "gst": "GST at {rate}%", "total": "Total paid",
           "invoice": "Download GST invoice",
           # One label, however many notes there are: a partial refund followed by another one gets two
           # credit notes, and each link carries its own number after the label.
           "credit_note": "Download credit note",
           # The PDF is the button; the HTML document it is printed from stays one click away, because its
           # text can be COPIED and a Chromium PDF's Devanagari cannot (app/pdf/browser.py). An accountant
           # wants the file; somebody checking a figure on a phone wants the page.
           "view_in_browser": "view in browser",
           "download": "Download your PDF", "reference": "Order reference: ", "continue": "Continue your consultation",
           "email_copy": "We have e-mailed your permanent download link to {email}. It works even if you close this page.",
           "keep": "Bookmark this page: it is your permanent link to this purchase, and it works on any device. Anyone who has "
                   "this link can open it, so share it only with people you trust. Need help? Quote the order reference above."},
    "hi": {"title": "आपका ऑर्डर", "description": "आपकी ख़रीद: भुगतान की स्थिति और डाउनलोड।", "heading": "आपका ऑर्डर",
           "problem": "इस ऑर्डर में कोई दिक्कत?",
        "rate_prompt": "क्या रिपोर्ट उपयोगी रही?", "rate_thanks": "धन्यवाद - दर्ज हो गया।",
        "rate_failed": "दर्ज नहीं हो सका। आपकी रिपोर्ट पर कोई असर नहीं पड़ा।",
        "rate_aria": "इस रिपोर्ट को 5 में से {n} दें",
           "purchase": "ख़रीद", "amount": "राशि", "paid_on": "भुगतान की तारीख़", "report_language": "रिपोर्ट की भाषा",
           "price_before_tax": "क़ीमत (जीएसटी से पहले)", "gst": "जीएसटी {rate}%", "total": "कुल भुगतान",
           "invoice": "जीएसटी इनवॉइस डाउनलोड करें",
           "credit_note": "क्रेडिट नोट डाउनलोड करें",
           "view_in_browser": "ब्राउज़र में देखें",
           "download": "अपना PDF डाउनलोड करें", "reference": "ऑर्डर संदर्भ: ", "continue": "अपनी बातचीत जारी रखें",
           "email_copy": "आपका स्थायी डाउनलोड लिंक हमने {email} पर ई-मेल कर दिया है। यह पेज बंद करने पर भी वह काम करता है।",
           "keep": "इस पेज को बुकमार्क कर लें: यह आपकी इस ख़रीद का स्थायी लिंक है और किसी भी डिवाइस पर खुलता है। जिसके पास यह लिंक है "
                   "वह इसे खोल सकता है, इसलिए इसे केवल भरोसेमंद लोगों के साथ साझा करें। मदद चाहिए? ऊपर दिया ऑर्डर संदर्भ बताएँ।"},
    "mr": {"title": "तुमची ऑर्डर", "description": "तुमची खरेदी: पेमेंटची स्थिती आणि डाउनलोड.", "heading": "तुमची ऑर्डर",
           "problem": "या ऑर्डरमध्ये काही अडचण?",
        "rate_prompt": "अहवाल उपयुक्त ठरला का?", "rate_thanks": "धन्यवाद - नोंद झाली.",
        "rate_failed": "नोंद होऊ शकली नाही. तुमच्या अहवालावर काहीही परिणाम नाही.",
        "rate_aria": "या अहवालाला 5 पैकी {n} द्या",
           "purchase": "खरेदी", "amount": "रक्कम", "paid_on": "पेमेंटची तारीख", "report_language": "अहवालाची भाषा",
           "price_before_tax": "किंमत (जीएसटीपूर्वी)", "gst": "जीएसटी {rate}%", "total": "एकूण भरणा",
           "invoice": "जीएसटी इनव्हॉइस डाउनलोड करा",
           "credit_note": "क्रेडिट नोट डाउनलोड करा",
           "view_in_browser": "ब्राउझरमध्ये पाहा",
           "download": "तुमचा PDF डाउनलोड करा", "reference": "ऑर्डर क्रमांक: ", "continue": "तुमची सल्लामसलत पुढे सुरू ठेवा",
           "email_copy": "तुमचा कायमचा डाउनलोड दुवा आम्ही {email} या पत्त्यावर ई-मेलने पाठवला आहे. हे पान बंद केले तरी तो चालतो.",
           "keep": "हे पान बुकमार्क करून ठेवा: हा तुमच्या या खरेदीचा कायमचा दुवा आहे आणि तो कोणत्याही डिव्हाइसवर उघडतो. ज्याच्याकडे हा "
                   "दुवा आहे तो हे पान उघडू शकतो, म्हणून तो फक्त विश्वासू व्यक्तींनाच द्या. मदत हवी आहे? वरील ऑर्डर क्रमांक सांगा."},
}

# How long we tell the customer the report takes. MEASURED, one real billed run per tier (Sept 2026):
#   detailed book   12 calls, four waves   528s = 8.8 min  -> promise "5-10"
#   simple report    3 calls, one wave     240s = 4.0 min  -> promise "3-5"
# The simple run took 5 attempts for 3 calls, so 240s already includes a retry: a fair typical figure rather
# than a best case. Both are ONE measurement on ONE chart, so each promise keeps headroom above what we saw.
# Only the RANGE is substituted, never the unit word - every language keeps its own noun and its own case
# ("5-10 minutes" / "5-10 मिनट" / "5-10 मिनिटे"). Mirrored in pay.js; tests/test_payments.py asserts they agree.
# RE-EXPORTED, NOT DECLARED. These lived here first and the suite asserts them here; they are now
# owned by app/payments/wait_quote.py, which is the single place that answers "how long will this
# take" for the buy box and the order page alike. Two dicts with the same name in two modules is how
# a shop ends up quoting two different waits for one report.
from app.payments.wait_quote import DEFAULT_WAIT, WAIT_RANGE, tier_range as wait_range  # noqa: E402


# state -> (title, text); "{n}" = number of questions. MUST equal pay.js TEXT[lang] (creditedTitle/Text, bundle*, ready*, delayed*, preparing*).
STATUS = {
    "en": {
        "credited": ("Payment received - thank you", "{n} questions have been added to your consultation."),
        "bundle_preparing": ("Payment received - {n} questions added",
                             "You can continue your consultation now. Your Kundali PDF report, which is included, is being written "
                             "from your exact chart - this takes {wait} minutes. It will appear here and on your order page."),
        "bundle_ready": ("{n} questions added - your Kundali PDF is ready",
                         "Payment received - thank you. Download your Kundali report below; you can download it again at any time from your order page."),
        "bundle_delayed": ("{n} questions added - your Kundali PDF is delayed",
                           "Your payment is safe and your questions are ready to use. Preparing the included Kundali report is taking "
                           "longer than it should; we will complete it and it will appear on your order page. Please keep the link below."),
        "ready": ("Your report is ready", "Payment received - thank you. Download your PDF below. You can download it again at any time from your order page."),
        "delayed": ("Payment received - we hit a problem making your report",
                    "Your payment is safe and recorded. Something went wrong while making your report. We know about "
                    "it and are on it: we will e-mail you when it is ready, or refund you in full if we cannot make it. "
                    "Please keep the link below."),
        "preparing": ("Payment received - preparing your report",
                      "Your report is being written from your exact chart. This takes {wait} minutes. You can keep this page open, "
                      "or come back later using your order page link below."),
        # BUSY: the same promise with the queue admitted. "{others} other reports" is COMPANY, never
        # a position - a customer told they are fourth in line has been given a number they can
        # only watch, and one we cannot honour if a retry jumps ahead of them.
        "preparing_busy": ("Payment received - preparing your report",
                           "Your report is being written from your exact chart. {others} other reports are being "
                           "prepared at the same time, so this one should be ready in about {minutes} minutes "
                           "rather than the usual {wait}. You can keep this page open, or come back later using "
                           "your order page link below."),
    },
    "hi": {
        "credited": ("भुगतान मिल गया - धन्यवाद", "आपकी बातचीत में {n} सवाल जोड़ दिए गए हैं।"),
        "bundle_preparing": ("भुगतान मिल गया - {n} सवाल जोड़ दिए गए",
                             "अब आप अपनी बातचीत जारी रख सकते हैं। इसके साथ मिलने वाली आपकी कुंडली PDF रिपोर्ट आपकी सटीक कुंडली से लिखी जा रही है - "
                             "इसमें {wait} मिनट लगते हैं। यह यहाँ और आपके ऑर्डर के पेज पर दिखेगी।"),
        "bundle_ready": ("{n} सवाल जोड़ दिए गए - आपकी कुंडली PDF तैयार है",
                         "भुगतान मिल गया - धन्यवाद। नीचे से अपनी कुंडली रिपोर्ट डाउनलोड करें; ऑर्डर के पेज से इसे कभी भी दोबारा डाउनलोड किया जा सकता है।"),
        "bundle_delayed": ("{n} सवाल जोड़ दिए गए - कुंडली PDF में देर हो रही है",
                           "आपका भुगतान सुरक्षित है और आपके सवाल उपयोग के लिए तैयार हैं। साथ की कुंडली रिपोर्ट बनने में अपेक्षा से अधिक समय लग रहा है; "
                           "हम इसे पूरा करेंगे और यह आपके ऑर्डर के पेज पर दिखेगी। कृपया नीचे दिया लिंक सँभालकर रखें।"),
        "ready": ("आपकी रिपोर्ट तैयार है", "भुगतान मिल गया - धन्यवाद। नीचे से अपना PDF डाउनलोड करें। ऑर्डर के पेज से इसे कभी भी दोबारा डाउनलोड किया जा सकता है।"),
        "delayed": ("भुगतान मिल गया - रिपोर्ट बनाने में दिक्कत आई",
                    "आपका भुगतान सुरक्षित है और दर्ज हो चुका है। रिपोर्ट बनाते समय कुछ गड़बड़ हो गई। हमें इसकी जानकारी है "
                    "और हम इस पर काम कर रहे हैं: तैयार होते ही हम आपको ई-मेल करेंगे, और अगर बना नहीं पाए तो पूरा पैसा वापस करेंगे। "
                    "कृपया नीचे दिया लिंक सँभालकर रखें।"),
        "preparing": ("भुगतान मिल गया - आपकी रिपोर्ट तैयार हो रही है",
                      "आपकी सटीक कुंडली से रिपोर्ट लिखी जा रही है। इसमें {wait} मिनट लगते हैं। यह पेज खुला रखें, या नीचे दिए "
                      "ऑर्डर के पेज के लिंक से बाद में लौटें।"),
        "preparing_busy": ("भुगतान मिल गया - आपकी रिपोर्ट तैयार हो रही है",
                           "आपकी सटीक कुंडली से रिपोर्ट लिखी जा रही है। इसी समय {others} और रिपोर्ट भी तैयार हो रही हैं, "
                           "इसलिए यह आम {wait} मिनट के बजाय लगभग {minutes} मिनट में तैयार होगी। यह पेज खुला रखें, "
                           "या नीचे दिए ऑर्डर के पेज के लिंक से बाद में लौटें।"),
    },
    "mr": {
        "credited": ("पेमेंट मिळाले - धन्यवाद", "तुमच्या सल्लामसलतीत {n} प्रश्न जमा झाले आहेत."),
        "bundle_preparing": ("पेमेंट मिळाले - {n} प्रश्न जमा झाले",
                             "तुम्ही आता सल्लामसलत पुढे सुरू ठेवू शकता. यासोबत मिळणारा तुमचा कुंडली PDF अहवाल तुमच्या नेमक्या कुंडलीवरून "
                             "लिहिला जात आहे - याला {wait} मिनिटे लागतात. तो येथे आणि तुमच्या ऑर्डरच्या पानावर दिसेल."),
        "bundle_ready": ("{n} प्रश्न जमा झाले - तुमचा कुंडली PDF तयार आहे",
                         "पेमेंट मिळाले - धन्यवाद. खालील बटणाने कुंडली अहवाल डाउनलोड करा; ऑर्डरच्या पानावरून तो केव्हाही पुन्हा डाउनलोड करता येईल."),
        "bundle_delayed": ("{n} प्रश्न जमा झाले - कुंडली PDF ला उशीर होत आहे",
                           "तुमचे पेमेंट सुरक्षित आहे आणि तुमचे प्रश्न वापरासाठी तयार आहेत. सोबतचा कुंडली अहवाल तयार होण्यास अपेक्षेपेक्षा जास्त "
                           "वेळ लागत आहे; आम्ही तो पूर्ण करू आणि तो तुमच्या ऑर्डरच्या पानावर दिसेल. कृपया खालील दुवा जपून ठेवा."),
        "ready": ("तुमचा अहवाल तयार आहे", "पेमेंट मिळाले - धन्यवाद. खालील बटणाने PDF डाउनलोड करा. तुमच्या ऑर्डरच्या पानावरून तो केव्हाही पुन्हा डाउनलोड करता येईल."),
        "delayed": ("पेमेंट मिळाले - अहवाल तयार करताना अडचण आली",
                    "तुमचे पेमेंट सुरक्षित आहे आणि त्याची नोंद झाली आहे. अहवाल तयार करताना काहीतरी चुकले. आम्हाला ते माहीत आहे "
                    "आणि आम्ही त्यावर काम करत आहोत: तयार झाल्यावर आम्ही तुम्हाला ई-मेल करू, आणि जर तो तयार करता आला नाही तर पूर्ण परतावा देऊ. "
                    "कृपया खालील दुवा जपून ठेवा."),
        "preparing": ("पेमेंट मिळाले - तुमचा अहवाल तयार होत आहे",
                      "तुमच्या नेमक्या कुंडलीवरून अहवाल लिहिला जात आहे. याला {wait} मिनिटे लागतात. हे पान उघडे ठेवा, किंवा खालील "
                      "ऑर्डरच्या पानाच्या दुव्यावरून नंतर परत या."),
        "preparing_busy": ("पेमेंट मिळाले - तुमचा अहवाल तयार होत आहे",
                           "तुमच्या नेमक्या कुंडलीवरून अहवाल लिहिला जात आहे. याच वेळी अजून {others} अहवाल तयार होत "
                           "आहेत, म्हणून हा नेहमीच्या {wait} मिनिटांऐवजी सुमारे {minutes} मिनिटांत तयार होईल. हे पान "
                           "उघडे ठेवा, किंवा खाली दिलेल्या ऑर्डरच्या पानाच्या दुव्याने नंतर परत या."),
    },
}


def order_language(order: dict) -> str:
    return order.get("language") if order.get("language") in LANGS else "en"


def status_key(view: dict) -> tuple[str, str, bool]:
    """(key into STATUS, css state, done) for a PAID order's public view - the same decision as pay.js describe()."""
    bundle = view["kind"] == "pack" and view.get("includes_report")
    if view["kind"] == "pack" and not bundle:
        return "credited", "credited", True
    if view["fulfilment"] == "ready":
        state = "ready"
    elif view["fulfilment"] == "failed" and not view.get("retrying"):
        state = "delayed"
    else:
        state = "preparing"
    return (f"bundle_{state}" if bundle else state), state, state != "preparing"


def money(order: dict, lang: str) -> dict | None:
    """The three money rows for this order, already formatted, or None when there is no tax to show.

    None covers both "paid before GST existed" (the columns are NULL) and "the rate was zero", and the
    template then prints the single `amount` row it always printed. Not zeros: a ₹0.00 GST row on a sale
    that was never taxed is a statement about tax, and a false one - see `gst.recorded`."""
    tax = gst.recorded(order)
    if tax is None or not tax.gst_paise:
        return None
    return {"base": gst.money(tax.base_paise), "gst": gst.money(tax.gst_paise), "total": gst.money(tax.total_paise),
            "gst_label": LABELS[lang]["gst"].replace("{rate}", tax.rate_text)}


def context(order: dict, view: dict) -> dict:
    """{"lang", "labels", "info": {state, title, text, done}, "product_name", "paid_on", "language_name", "money"}."""
    lang = order_language(order)
    key, state, done = status_key(view)
    # THE QUEUE IS ADMITTED WHEN THERE IS ONE. `wait_for` is the single source of this figure - the
    # buy box asks the same function - and `busy` is true only when other work actually pushes this
    # report past its usual time. When nothing else is being written the plain wording stands, because
    # mentioning a queue of nobody would be noise dressed as transparency.
    quoted = None
    if key in ("preparing", "bundle_preparing"):
        from app.payments import wait_quote

        quoted = wait_quote.wait_for(order)
        if quoted.busy and f"{key}_busy" in STATUS[lang]:
            key = f"{key}_busy"
    title, text = STATUS[lang][key]
    n = str(view.get("messages") or 0)
    paid = dt.datetime.fromtimestamp(order["paid_at"], _IST)
    names = PRODUCT_NAMES.get(order["product"], {})
    return {
        "lang": lang,
        "labels": LABELS[lang],
        "info": {"state": state, "title": title.replace("{n}", n),
                 "text": (text.replace("{n}", n)
                          .replace("{wait}", wait_range(order))
                          .replace("{others}", str(quoted.others) if quoted else "")
                          .replace("{minutes}", str(quoted.minutes) if quoted else "")), "done": done},
        "product_name": names.get(lang, view.get("product_name", order["product"])).replace("{n}", n),
        "paid_on": f"{paid.day} {_MONTHS[lang][paid.month - 1]} {paid.year}, {paid:%H:%M} IST",
        # base / GST / total, or None for a sale with no recorded tax. The template chooses between three
        # rows and one on this being None, so the decision is made here once rather than in Jinja twice.
        "money": money(order, lang),
        # the language the report is written in, named in the language of the page (they are the same language today)
        "language_name": LANGUAGE_NAMES[lang][order_language(order)] if report_product(order) else None,
        # Only while the report is still being written, and only when service.report_email_enabled() put an
        # address on the view - so this never promises an e-mail that nothing sends. Same words as pay.js.
        "email_copy": (LABELS[lang]["email_copy"].replace("{email}", view["email_copy"])
                       if state == "preparing" and view.get("email_copy") else None),
    }
