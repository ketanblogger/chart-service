"""The one e-mail this app sends at payment: the permanent link to the order.

WHY AT PAYMENT AND NOT WHEN THE REPORT IS READY. The link exists for the moment the customer loses the
page - a closed tab, a dead battery, a phone handed back. That moment is most likely DURING the five to
ten minutes the report takes, so an e-mail that waits for the report misses exactly the window it is
there to cover. The link is permanent and shows whatever the order is doing, so it is useful before the
report exists and stays useful after.

Plain text, in the language the order was placed in. The address is the one typed at checkout, which is
required from 2026-09-26 (with a re-typed confirmation) precisely so this can be relied on.
"""

import logging

from app import mailer
from app.web import site

from .order_page import PRODUCT_NAMES, order_language

log = logging.getLogger(__name__)

# {site}, {product}, {link}, {reference}. No marketing, no footer, no images: this is a receipt-shaped
# message to someone who paid sixty seconds ago, and every extra part of it costs deliverability.
TEXTS = {
    "en": (
        "{site}: your order link",
        "Thank you for your purchase.\n\n"
        "Your {product} is being prepared. This page is your permanent link to it - it works on any "
        "device, and you can open it any time to download the PDF again:\n\n"
        "{link}\n\n"
        "Keep this e-mail. Anyone who has this link can open the order, so share it only with people "
        "you trust.\n\n"
        "Order reference: {reference}\n"
        "Need help? Reply to this e-mail and quote that reference.\n"
    ),
    "hi": (
        "{site}: आपकी ख़रीद का लिंक",
        "आपकी ख़रीद के लिए धन्यवाद।\n\n"
        "आपकी {product} तैयार की जा रही है। यह पेज उसका स्थायी लिंक है - यह किसी भी डिवाइस पर खुलता है "
        "और आप जब चाहें इसे खोलकर PDF दोबारा डाउनलोड कर सकते हैं:\n\n"
        "{link}\n\n"
        "इस ई-मेल को सँभालकर रखें। जिसके पास यह लिंक है वह इस ऑर्डर को खोल सकता है, इसलिए इसे केवल "
        "भरोसेमंद लोगों के साथ साझा करें।\n\n"
        "ऑर्डर संदर्भ: {reference}\n"
        "मदद चाहिए? इसी ई-मेल का उत्तर दें और यह संदर्भ बताएँ।\n"
    ),
    "mr": (
        "{site}: तुमच्या खरेदीचा दुवा",
        "तुमच्या खरेदीबद्दल धन्यवाद.\n\n"
        "तुमचा {product} तयार होत आहे. हे पान त्याचा कायमचा दुवा आहे - तो कोणत्याही डिव्हाइसवर उघडतो "
        "आणि तुम्ही केव्हाही तो उघडून PDF पुन्हा डाउनलोड करू शकता:\n\n"
        "{link}\n\n"
        "हा ई-मेल जपून ठेवा. ज्याच्याकडे हा दुवा आहे तो ही ऑर्डर उघडू शकतो, म्हणून तो फक्त विश्वासू "
        "व्यक्तींनाच द्या.\n\n"
        "ऑर्डर क्रमांक: {reference}\n"
        "मदत हवी आहे? याच ई-मेलला उत्तर द्या आणि हा क्रमांक सांगा.\n"
    ),
}


# Appended only when the sale actually HAS a tax invoice (app/payments/invoice.assign returns None for a
# pre-GST sale). A sentence about an invoice that does not exist is worse than silence in a receipt, and the
# number is allocated before this e-mail is composed - see the ordering in service.confirm_payment.
#
# Two links, and the PDF first: the file is what somebody forwards to an accountant, which is the thing people
# do with an invoice. The HTML is named as well because its text can be copied and a Chromium PDF's Devanagari
# cannot (app/pdf/browser.py), and a figure read off a phone is the other thing people do with one.
INVOICE_LINES = {
    "en": "\nYour GST invoice {number}:\n{pdf}\n(or read it in the browser: {html})\n",
    "hi": "\nआपका जीएसटी इनवॉइस {number}:\n{pdf}\n(ब्राउज़र में पढ़ें: {html})\n",
    "mr": "\nतुमचा जीएसटी इनव्हॉइस {number}:\n{pdf}\n(ब्राउझरमध्ये वाचा: {html})\n",
}


def product_name(order: dict, lang: str) -> str:
    """What this order's product is CALLED, in this language.

    Extracted because the late reminder has to rewrite a sentence containing it, and resolving the
    name a second time there would be a second implementation of "what did they buy" - the Rs 59
    simple report and the Rs 299 detailed one have different names and the mail must not use the
    wrong one.
    """
    names = PRODUCT_NAMES.get(order.get("product") or "", {})
    name = names.get(lang) or order.get("product_name") or (order.get("product") or "")
    return name.replace("{n}", str(order.get("messages") or 0))


def compose(order: dict) -> tuple[str, str, str]:
    """(to, subject, body) for one paid order, in the order's own language."""
    lang = order_language(order)
    subject, body = TEXTS[lang]
    product = product_name(order, lang)
    base = site.base_url().rstrip("/")
    fields = {"site": site.SITE_NAME, "product": product,
              "link": f"{base}/order/{order['token']}",
              "reference": order["razorpay_order_id"]}
    text = body.format(**fields)
    if order.get("invoice_no"):
        text += INVOICE_LINES[lang].format(
            number=order["invoice_no"],
            pdf=f"{base}/api/payments/invoice/{order['token']}/pdf",
            html=f"{base}/api/payments/invoice/{order['token']}")
    return (order.get("email") or "").strip(), subject.format(**fields), text


def send_order_link(order: dict) -> bool:
    """Send it. False when there is no address, or the mailer is off, or the provider refused.

    Never raises: the caller is the payment path, where a failed send must cost nothing. The order page
    link is reachable without this e-mail, which is what makes that acceptable rather than lossy.
    """
    to, subject, body = compose(order)
    if not to:
        return False
    result = mailer.send_recorded(to, subject, body)
    # RECORDED AGAINST THE ORDER, so "did they get the e-mail" has an answer later. The status is the
    # provider's, the id is the provider's; neither carries an address.
    try:
        from app.payments import store

        store.record_mail(order["id"], status="sent" if result.ok else (result.detail or "refused"),
                          message_id=result.message_id)
    except Exception:  # noqa: BLE001 - recording a send must never fail a payment path
        log.exception("could not record the delivery of order %s", str(order.get("id"))[:12])
    return result.ok


def compose_reminder(order: dict, now: float | None = None) -> tuple[str, str, str]:
    """The one nudge for a report nobody has opened: the same link, and no second ask.

    Deliberately the same order link rather than a new one - there is only ever one way in, and a mail
    that introduced a second would be a mail somebody could not tell from a phishing attempt.
    """
    to, _subject, body = compose(order)
    language = order.get("language") if order.get("language") in REMINDER_SUBJECT else "en"

    # A REMINDER SENT WEEKS LATE IS AN APOLOGY, NOT A NUDGE. The ordinary lead says "we noticed you
    # have not opened your report yet", which is fair a day after the purchase and reads as blame
    # after a month - the person did not miss anything, we failed to write. The reminder job was
    # never scheduled until 30 Nov 2026, so the first run has an order that was paid 36 days
    # earlier, and that mail must say whose fault the delay was.
    paid = order.get("paid_at")
    import time as _time

    late = bool(paid) and ((now if now is not None else _time.time()) - float(paid)
                           ) > LATE_AFTER_DAYS * 86400
    if not late:
        return to, REMINDER_SUBJECT[language], REMINDER_LEAD[language] + "\n\n" + body

    # THE BODY CONTRADICTED THE APOLOGY. It opens "Your {product} is being prepared", which is right
    # in the mail sent at the moment of purchase and absurd under "it has been ready for a while" -
    # the advisor caught it in the sample. The sentence is replaced rather than the whole body
    # rewritten, so the link, the invoice lines and the product name keep coming from one place.
    #
    # AND THE REPLACEMENT IS ASSERTED. If the copy upstream is reworded, a silent no-op here would
    # put the contradiction back and nothing would say so.
    shown = product_name(order, language)
    preparing = PREPARING[language].replace("{product}", shown)
    ready = READY[language].replace("{product}", shown)
    if preparing not in body:
        raise AssertionError(
            f"the {language} order mail no longer contains the sentence this reminder rewrites; "
            "update PREPARING/READY in app/payments/order_email.py")
    return to, LATE_SUBJECT[language], LATE_LEAD[language] + "\n\n" + body.replace(preparing, ready, 1)


REMINDER_SUBJECT = {
    "en": "Your RashiKundli report is ready to download",
    "hi": "आपकी RashiKundli रिपोर्ट डाउनलोड के लिए तैयार है",
    "mr": "तुमचा RashiKundli अहवाल डाउनलोडसाठी तयार आहे",
}
REMINDER_LEAD = {
    "en": "We noticed you have not opened your report yet - here is the link again. "
          "Nothing more is needed from you, and we will not write about this again.",
    "hi": "लगता है आपने अपनी रिपोर्ट अभी तक नहीं खोली - लिंक फिर से भेज रहे हैं। "
          "आपको और कुछ नहीं करना है, और इस बारे में हम दोबारा नहीं लिखेंगे।",
    "mr": "तुम्ही अजून तुमचा अहवाल उघडलेला दिसत नाही - ही पुन्हा लिंक. "
          "तुम्हाला आणखी काही करायचे नाही, आणि याबद्दल आम्ही पुन्हा लिहिणार नाही.",
}

#: Past this, the reminder apologises instead of nudging. A week is the point where "we noticed you
#: have not opened it" stops being a helpful observation and starts being an accusation.
LATE_AFTER_DAYS = 7

LATE_SUBJECT = {
    "en": "Your RashiKundli report is ready - sorry for the delay",
    "hi": "आपकी RashiKundli रिपोर्ट तैयार है - देरी के लिए क्षमा करें",
    "mr": "तुमचा RashiKundli अहवाल तयार आहे - उशिरासाठी क्षमस्व",
}
#: NO DURATION AND NO DATE IN THIS COPY, deliberately. "For some weeks" is wrong at eight days and
#: a formatted date is one more thing that can be wrong in a mail nobody gets to preview twice. The
#: apology does not need a number to be sincere.
LATE_LEAD = {
    "en": "Your report has been ready for a while and we should have sent you this link sooner. "
          "That is our mistake, not anything you missed. Here is the link again. Nothing more is "
          "needed from you, and we will not write about this again.",
    "hi": "आपकी रिपोर्ट कुछ समय से तैयार है, और यह लिंक हमें आपको पहले भेजना चाहिए था। यह हमारी "
          "चूक है, आपसे कुछ छूटा नहीं है। लिंक फिर से यहाँ है। आपको और कुछ नहीं करना है, और इस "
          "बारे में हम दोबारा नहीं लिखेंगे।",
    "mr": "तुमचा अहवाल काही काळापासून तयार आहे, आणि ही लिंक आम्ही तुम्हाला आधीच पाठवायला हवी "
          "होती. ही आमची चूक आहे, तुमचे काहीही चुकले नाही. लिंक पुन्हा येथे आहे. तुम्हाला आणखी "
          "काही करायचे नाही, आणि याबद्दल आम्ही पुन्हा लिहिणार नाही.",
}

#: The one sentence the late reminder has to rewrite, and what it becomes. Kept as a pair per
#: language rather than a regex: an exact string either matches or raises, and a regex that stops
#: matching after a copy edit fails quietly.
PREPARING = {
    "en": "Your {product} is being prepared.",
    "hi": "आपकी {product} तैयार की जा रही है।",
    "mr": "तुमचा {product} तयार होत आहे.",
}
READY = {
    "en": "Your {product} is ready.",
    "hi": "आपकी {product} तैयार है।",
    "mr": "तुमचा {product} तयार आहे.",
}
