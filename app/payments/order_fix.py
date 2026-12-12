"""Let a customer correct the birth details of a paid order, and get the report they paid for.

A customer paid Rs 99 for a Kundali report whose birth date was the day they paid. Six attempts could
not help, and nothing on the site could take a corrected date: the only repair path was
scripts/fulfil_order.py --born, which is restricted to numerology orders placed before 6 November. So
the customer's choices were a refund or an e-mail to support, and what they actually wanted was their
report.

This is the third option. The order's own token is the credential - the same one that serves
/order/{token} - so it works from the link already in their inbox, on any device, with no login the
site does not have. Nothing here can change WHAT was bought, only the details the report is cast from,
and it cannot run on an order that was delivered.

WHY NUMEROLOGY IS REFUSED, and it is not an oversight. A numerology report IS its date: the order's
`subject` digest records the numbers it was sold for, and service._numerology_facts refuses to
generate a different report under a paid order's id. A corrected date there is a different product,
which is a refund-and-rebuy, not a correction. The form says so and points to support.

WHY A CREDITED REFUND CLOSES THE WINDOW. Once settle.py has put the money in the wallet, delivering
the report as well would be giving it away - so the page says the balance is waiting and invites them
to buy it again with money they already have. This is also why settle.py waits 24 hours on an input
error: the correction window comes first, deliberately.
"""
from __future__ import annotations

import datetime as dt
import logging
import time

from app import db

from . import store, wallet

log = logging.getLogger(__name__)

# Reasons a correction cannot be offered. The page turns each into a sentence; they are codes rather
# than text so the three languages live in one place.
NOT_PAID = "not_paid"
ALREADY_DELIVERED = "already_delivered"
NOT_FAILED = "not_failed"
NO_BIRTHS = "no_births"
NUMEROLOGY = "numerology"
REFUNDED = "refunded"
MATCHING = "matching"


def already_refunded(order: dict) -> bool:
    """Whether settle.py has already put this order's money back."""
    email = (order.get("email") or "").strip()
    if not email:
        return False
    return any(e.order_id == order["id"] and e.kind == wallet.REFUND
               for e in wallet.entries(email, limit=200))


def why_not(order: dict) -> str | None:
    """The reason this order cannot be corrected here, or None if it can."""
    if order.get("status") != "paid":
        return NOT_PAID
    if order.get("fulfilment") == "ready":
        return ALREADY_DELIVERED
    if order.get("fulfilment") != "failed":
        # Still pending or generating: there is nothing wrong with it yet, and a form that re-queues a
        # job already in flight would be a way to make two reports out of one payment.
        return NOT_FAILED
    request = order.get("request") or {}
    if (request.get("numerology") or {}).get("born"):
        return NUMEROLOGY
    births = request.get("births") or []
    if not births:
        return NO_BIRTHS
    if len(births) > 1:
        # A matching report has two charts and this form has one set of fields. Honest refusal beats a
        # form that silently corrects the first person and leaves the second one wrong.
        return MATCHING
    if already_refunded(order):
        return REFUNDED
    return None


def stored_birth(order: dict) -> dict:
    """The single birth this order is cast from, for pre-filling the form."""
    return ((order.get("request") or {}).get("births") or [{}])[0]


def apply_correction(order: dict, birth, *, now: float | None = None) -> None:
    """Replace the order's birth details and put it back in the queue, once.

    `birth` is an app.api.BirthDetails that has already resolved its own place, so the latitude and
    longitude written here are the ones the engine would have been given at the time of sale - this
    function does no geocoding of its own and cannot invent a location the API would not accept.
    """
    now = now or time.time()
    request = dict(order.get("request") or {})
    before = stored_birth(order)
    request["births"] = [{"date": birth.date.isoformat(), "time": birth.time.isoformat(),
                          "lat": birth.lat, "lon": birth.lon,
                          "timezone": birth.timezone, "city": birth.city}]
    store.set_request(order["id"], request)
    _repin_report_id(order, request)
    _reopen(order["id"], now)
    # The DATE is what went wrong in the incident this exists for, and whether it moved is the one
    # fact worth having in the log when somebody asks later why a paid order produced two charts.
    # The dates themselves are not logged: they are the customer's, and this file is read by anyone
    # with the journal.
    log.info("order %s birth details corrected by the customer (date changed: %s)",
             order["id"], before.get("date") != birth.date.isoformat())


def _repin_report_id(order: dict, request: dict) -> None:
    """Move the order's pinned report id to the one the corrected details produce.

    WITHOUT THIS THE WHOLE PAGE IS USELESS, which a test found rather than a reading of the code. An
    order pins `report_id` at the moment of sale, and fulfilment refuses a report whose id does not
    match it - "differs from the purchased" - which is itself one of the hopeless signatures that
    stops the retries. So every correction would have re-queued the order, generated the right chart,
    thrown it away, and written the order off: the customer no better off than before, by a route that
    looked like it worked.

    AND IT DOES NOT WEAKEN THE GUARD. That check exists to catch the ID RECIPE changing between
    purchase and generation - a deployment problem nobody consented to. Here the SUBJECT changed, on
    the customer's own instruction, at a price that has not moved. Re-pinning at the moment the
    details change leaves the guard doing exactly its job for the recipe, which is why the pin is
    computed with the same function fulfilment uses rather than cleared or ignored.
    """
    from app.ai.report import as_of_for, report_id
    from app.payments.service import _birth_from_json, report_product

    product = report_product(order)
    if not product or not order.get("report_id"):
        return      # nothing was pinned (a consultation, say), so there is nothing to move
    births = [_birth_from_json(b) for b in request["births"]]
    # THROUGH as_of_for, the third and last site that computes a report id. The stored `as_of` is
    # already the right date for every order written since year-scoped products existed, so this is
    # idempotent today - it is here because this function's whole purpose is that the pin and the
    # generator agree, and the generator asks that helper. A fourth rule living quietly in this line
    # is exactly the shape of the bug that put one id on the order and another on the report.
    fresh = report_id(product, order["language"], births,
                      as_of_for(product, dt.date.fromisoformat(order["as_of"])))
    with db.transaction() as conn:
        conn.execute("UPDATE orders SET report_id = ? WHERE id = ?", (fresh, order["id"]))


def _reopen(order_id: str, now: float) -> None:
    """Make a failed order an ordinary waiting one again.

    `attempts` goes back to 0 because the retry budget belongs to a set of details, not to a payment:
    corrected details deserve the same three attempts the original ones had. `retryable` goes back to
    1 for the same reason - the classification was about the old date - and `error` is cleared so no
    page goes on showing a failure that has been dealt with.
    """
    with db.transaction() as conn:
        conn.execute(
            "UPDATE orders SET fulfilment = 'pending', attempts = 0, retryable = 1, next_retry_at = 0, "
            "lease_until = 0, error = NULL, updated_at = ? WHERE id = ?", (now, order_id))


# The page's own words, in the language stored on the order - the same rule /order/{token} follows.
# A customer whose report failed is already having a bad day; none of this blames them for the date.
WORDS = {
    "en": {
        "title": "Check the birth details",
        "heading": "Check the birth details",
        "intro": ("We could not make your report from the birth details on this order. Please check "
                  "them below and send them again - we will make the report straight away, and there "
                  "is nothing more to pay."),
        "submit": "Save and make my report",
        "no_charge": "You have already paid for this report. Correcting the details costs nothing.",
        "done_heading": "Thank you - we are making your report now",
        "done_body": ("Your report is being made from the details you just sent. It usually takes a "
                      "few minutes, and we will e-mail it to you. You can also watch this page."),
        "back": "Back to your order",
        NOT_PAID: "This order has not been paid, so there is nothing to make yet.",
        ALREADY_DELIVERED: "Your report is ready - there is nothing to correct. Open it from your order page.",
        NOT_FAILED: "Your report is still being made. Give it a few minutes before changing anything.",
        NO_BIRTHS: "This order was not made from birth details, so there is nothing to correct here.",
        NUMEROLOGY: ("A numerology report is written from the date itself, so a different date is a "
                     "different report and we cannot simply remake this one. Write to {support_email} "
                     "and we will sort it out with you."),
        MATCHING: ("This order has two people's details, which this page cannot correct one at a "
                   "time. Write to {support_email} and we will put it right."),
        REFUNDED: ("We have already put the full amount back into your wallet, so there is nothing to "
                   "remake here. You can order the report again with that balance whenever you like."),
    },
    "hi": {
        "title": "जन्म विवरण जाँच लें",
        "heading": "जन्म विवरण जाँच लें",
        "intro": ("इस ऑर्डर में दर्ज जन्म विवरण से हम आपकी रिपोर्ट नहीं बना सके। कृपया नीचे उन्हें "
                  "जाँचकर फिर भेजें - हम रिपोर्ट तुरंत बना देंगे, और कुछ भी और देना नहीं है।"),
        "submit": "सेव करें और रिपोर्ट बनाएँ",
        "no_charge": "इस रिपोर्ट का भुगतान आप पहले ही कर चुके हैं। विवरण सुधारने का कोई शुल्क नहीं है।",
        "done_heading": "धन्यवाद - हम आपकी रिपोर्ट बना रहे हैं",
        "done_body": ("आपके भेजे विवरण से रिपोर्ट बनाई जा रही है। इसमें आम तौर पर कुछ मिनट लगते हैं, "
                      "और हम वह आपको ई-मेल कर देंगे। आप इस पेज पर भी देख सकते हैं।"),
        "back": "अपने ऑर्डर पर वापस",
        NOT_PAID: "इस ऑर्डर का भुगतान नहीं हुआ है, इसलिए अभी कुछ बनाना नहीं है।",
        ALREADY_DELIVERED: "आपकी रिपोर्ट तैयार है - सुधारने की ज़रूरत नहीं। उसे अपने ऑर्डर पेज से खोलें।",
        NOT_FAILED: "आपकी रिपोर्ट अभी बन रही है। कुछ बदलने से पहले कुछ मिनट रुकें।",
        NO_BIRTHS: "यह ऑर्डर जन्म विवरण से नहीं बना था, इसलिए यहाँ सुधारने के लिए कुछ नहीं है।",
        NUMEROLOGY: ("अंक ज्योतिष रिपोर्ट तिथि से ही लिखी जाती है, इसलिए दूसरी तिथि का अर्थ दूसरी "
                     "रिपोर्ट है और हम इसे वैसे ही दोबारा नहीं बना सकते। {support_email} पर लिखें, "
                     "हम आपके साथ इसे सुलझा लेंगे।"),
        MATCHING: ("इस ऑर्डर में दो लोगों के विवरण हैं, जिन्हें यह पेज एक-एक कर नहीं सुधार सकता। "
                   "{support_email} पर लिखें, हम ठीक कर देंगे।"),
        REFUNDED: ("हमने पूरी राशि आपके वॉलेट में वापस डाल दी है, इसलिए यहाँ दोबारा बनाने के लिए कुछ "
                   "नहीं है। उस बैलेंस से आप जब चाहें रिपोर्ट फिर मँगा सकते हैं।"),
    },
    "mr": {
        "title": "जन्मतपशील तपासा",
        "heading": "जन्मतपशील तपासा",
        "intro": ("या ऑर्डरवरील जन्मतपशिलांवरून आम्ही तुमचा अहवाल तयार करू शकलो नाही. कृपया खाली ते "
                  "तपासून पुन्हा पाठवा - आम्ही अहवाल लगेच तयार करू, आणि आणखी काही देण्याची गरज नाही."),
        "submit": "सेव्ह करा आणि अहवाल तयार करा",
        "no_charge": "या अहवालाचे पैसे तुम्ही आधीच दिले आहेत. तपशील दुरुस्त करण्यासाठी काहीही शुल्क नाही.",
        "done_heading": "धन्यवाद - आम्ही तुमचा अहवाल तयार करत आहोत",
        "done_body": ("तुम्ही पाठवलेल्या तपशिलांवरून अहवाल तयार होत आहे. याला सहसा काही मिनिटे लागतात, "
                      "आणि आम्ही तो तुम्हाला ई-मेल करू. तुम्ही या पानावरही पाहू शकता."),
        "back": "तुमच्या ऑर्डरकडे परत",
        NOT_PAID: "या ऑर्डरचे पैसे भरलेले नाहीत, म्हणून आता तयार करण्यासारखे काही नाही.",
        ALREADY_DELIVERED: "तुमचा अहवाल तयार आहे - दुरुस्त करण्याची गरज नाही. तो तुमच्या ऑर्डर पानावरून उघडा.",
        NOT_FAILED: "तुमचा अहवाल तयार होत आहे. काही बदलण्यापूर्वी काही मिनिटे थांबा.",
        NO_BIRTHS: "ही ऑर्डर जन्मतपशिलांवरून तयार झाली नव्हती, म्हणून येथे दुरुस्त करण्यासारखे काही नाही.",
        NUMEROLOGY: ("अंकशास्त्र अहवाल तारखेवरूनच लिहिला जातो, म्हणून वेगळी तारीख म्हणजे वेगळा अहवाल; "
                     "हा तसाच पुन्हा तयार करता येत नाही. {support_email} वर लिहा, आम्ही तुमच्यासोबत "
                     "हे सोडवू."),
        MATCHING: ("या ऑर्डरमध्ये दोन व्यक्तींचे तपशील आहेत, जे हे पान एक-एक करून दुरुस्त करू शकत नाही. "
                   "{support_email} वर लिहा, आम्ही ठीक करू."),
        REFUNDED: ("पूर्ण रक्कम आम्ही तुमच्या वॉलेटमध्ये परत जमा केली आहे, म्हणून येथे पुन्हा तयार "
                   "करण्यासारखे काही नाही. त्या रकमेतून तुम्ही कधीही अहवाल पुन्हा मागवू शकता."),
    },
}


def words(language: str) -> dict:
    return WORDS.get(language) or WORDS["en"]
