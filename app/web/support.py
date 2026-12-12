"""/support - the customer's way to reach a person, in all three trees.

WHY A FORM AND NOT THE CONTACT PAGE. /contact already exists and prints an address. That is how a
paid order's six failures sat unnoticed for about twenty-five hours: an e-mail has no state, no owner
and nothing that can be counted, so nobody could see that anything was waiting. This page writes a
row into `tickets`, which /admin/tickets counts and shows open-first.

IN THE FOOTER OF EVERY PAGE, not the header, and in every language. Nobody looks for support until
something has gone wrong, and the customer whose report failed is not on the page they bought it from
- they are wherever they landed when they came back to find out why. So the entry point has to be in
the chrome, everywhere.

NO JAVASCRIPT, NO MULTIPART AND NO CSRF TOKEN, following the rest of this codebase's forms: a plain
urlencoded POST parsed with stdlib. The thing a CSRF token protects is an action taken AS the victim;
the worst a forged post here achieves is a support ticket nobody wrote, which the rate limit already
bounds and a human closes in one click.

THE ORDER ID IS OPTIONAL AND UNVERIFIED, deliberately. Asking a customer to prove which order they
mean, when their complaint is that the order did not work, is how a support form turns into a second
problem. An id that matches nothing still produces a ticket; /admin/tickets links it and the link
simply 404s, which tells the reader what they need to know.
"""
from __future__ import annotations

import datetime as dt
import logging
from urllib.parse import parse_qs

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app import tickets

from app.web import accounts
from app.web import i18n, seo
from app.web.routes import _json_ld, page_context, respond

log = logging.getLogger(__name__)

router = APIRouter()

#: What the body may weigh before we stop reading it. A support message is a few paragraphs; this is
#: the only thing standing between a public POST and an arbitrarily large read.
#: The six the decision names, in its order. THE KEY IS STORED, NOT THE LABEL THEY SAW: a Marathi
#: customer's ticket has to sort beside an English one on /admin/tickets, and a label can be
#: re-worded in one tree without turning one category into two. `category_label` renders the key
#: back into whichever language is asking.
CATEGORIES = ("report_not_received", "wrong_birth_details", "payment_or_wallet",
              "refund", "report_content", "other")

#: What /admin/tickets shows, and what goes in the ticket's `subject`. English on purpose: the admin
#: screen is English, and a stable string there is worth more than a translated one.
CATEGORY_SUBJECTS = {
    "report_not_received": "Report not received",
    "wrong_birth_details": "Wrong birth details",
    "payment_or_wallet": "Payment or wallet",
    "refund": "Refund",
    "report_content": "Report content question",
    "other": "Other",
}


def category_subject(key: str) -> str:
    """The subject a chosen category becomes. An unknown key falls to "Other" rather than being
    stored raw: the select is the only thing that should ever produce one, so anything else arrived
    by hand and naming it in the queue would be repeating a stranger's text back at us."""
    return CATEGORY_SUBJECTS.get((key or "").strip(), CATEGORY_SUBJECTS["other"])


#: The English subject back to the key it came from, so a customer reading their own thread sees
#: the category in their own language. The stored subject stays English - the admin screen is
#: English and a stable string there is worth more than a translated one - but showing a Marathi
#: reader "Report not received" on a page that is otherwise entirely in Marathi is us forgetting
#: which side of the conversation they are on. A browser screenshot is what showed it; no test
#: compares a label on the page against the language of the page it is on.
_SUBJECT_TO_KEY = {v: k for k, v in CATEGORY_SUBJECTS.items()}


def local_status(status: str, copy: dict) -> str:
    """The ticket's status in the reader's language.

    The customer's own page showed the stored `open` / `answered` / `closed` - English words on a
    page that is otherwise entirely Marathi or Hindi, which is the same oversight as the subject
    beside it and was just as invisible to every test. The STORED value does not change: the admin
    queue sorts on it and the audit trail is written in it.
    """
    return copy.get(f"st_{status}", status)


def local_subject(subject: str, copy: dict, *, automatic: bool = False) -> str:
    """The ticket's subject in the reader's language.

    AN AUTOMATIC TICKET GETS ONE FIXED SENTENCE rather than a translation of its own subject. Those
    subjects are composed - "Paid order could not be delivered", "Paid order refunded to wallet
    after fulfilment gave up" - so there is no fixed string to look up, and the distinction they
    draw is an operational one. From the customer's side both mean the same thing: something went
    wrong with their order. The detail belongs in the thread, where a person can write it properly.

    The STORED subject never changes either way. The admin queue sorts on it and the audit trail is
    written in it; this is a display decision and lives in the web module.
    """
    if automatic:
        return copy.get("auto_subject", subject)
    key = _SUBJECT_TO_KEY.get((subject or "").strip())
    return copy.get(f"cat_{key}", subject) if key else subject


MAX_BODY_BYTES = 64 * 1024

COPY = {
    "en": {
        "title": "Support",
        "description": "A problem with an order, a report that did not arrive, or a question - "
                       "write to us here and we will answer by e-mail.",
        "heading": "How can we help?",
        "intro": "Tell us what happened. If it is about an order, add its number and we will look it "
                 "up - you do not need to find anything else.",
        "email_label": "Your e-mail address",
        "email_help": "We answer here, so please check it is the address you can read.",
        "order_label": "Order number (if you have one)",
        "order_help": "It is in your payment e-mail. Leave it blank if you cannot find it.",
        "subject_label": "What is it about?",
        "body_label": "What happened?",
        "submit": "Send",
        "thanks_heading": "We have it",
        # THE PROMISE DECISION 36 ASKS US TO MAKE. It is a commitment, so it is stated once, in
        # the copy, rather than being implied differently on three pages.
        "within_24": "We reply within 24 hours.",
        "order_none": "Not about one order",
        "st_open": "Open", "st_answered": "Answered", "st_closed": "Closed",
        "auto_subject": "A problem with your order",
        "your_reference": "Your reference is %s - quote it if you write to us again.",
        "mail_subject": "We have your message (%s)",
        "mail_body": "Thank you - your message is in our queue.\n\nYour reference is %s. "
                     "We reply within 24 hours. You can read our answer, and reply to it, on "
                     "the support page when you are signed in.\n\n- RashiKundli\n",
        "thanks": "Thank you - this is now in our queue and we will answer by e-mail. If it is about "
                  "a paid order that failed, the money is returned to your wallet automatically.",
        "need_email": "Please give an e-mail address we can answer on.",
        "need_body": "Please tell us what happened, so there is something to answer.",
        "too_many": "You have sent us several messages in the last hour. They are all in the queue - "
                    "please give us a little time to answer rather than sending another.",
        "broke": "Something went wrong on our side saving this. Please try once more in a minute.",
        "category_label": "What is it about?",
        "cat_report_not_received": "Report not received",
        "cat_wrong_birth_details": "Wrong birth details",
        "cat_payment_or_wallet": "Payment or wallet",
        "cat_refund": "Refund",
        "cat_report_content": "A question about what the report says",
        "cat_other": "Something else",
        "thread_heading": "Your messages",
        "thread_from_us": "RashiKundli",
        "thread_from_you": "You",
        "thread_reply": "Reply",
        "thread_send": "Send reply",
        "thread_closed": "This conversation is closed. Start a new message above if you need us again.",
        "thread_none": "Nothing open at the moment.",
        "reply_closed": "That conversation has been closed. Please send a new message above.",
        "reply_not_yours": "We could not find that conversation on your account.",
    },
    "hi": {
        "title": "मदद",
        "description": "ऑर्डर में कोई दिक्कत, रिपोर्ट नहीं मिली, या कोई सवाल - यहाँ लिखिए, हम ई-मेल पर जवाब देंगे।",
        "heading": "हम क्या मदद कर सकते हैं?",
        "intro": "क्या हुआ, वह लिखिए। अगर बात किसी ऑर्डर की है तो उसका नंबर लिख दीजिए, हम देख लेंगे - "
                 "और कुछ ढूँढने की ज़रूरत नहीं।",
        "email_label": "आपका ई-मेल पता",
        "email_help": "जवाब यहीं आएगा, इसलिए वही पता लिखिए जो आप पढ़ पाते हैं।",
        "order_label": "ऑर्डर नंबर (अगर है)",
        "order_help": "यह आपके पेमेंट ई-मेल में है। न मिले तो खाली छोड़ दीजिए।",
        "subject_label": "बात किस बारे में है?",
        "body_label": "क्या हुआ?",
        "submit": "भेजिए",
        "thanks_heading": "मिल गया",
        "within_24": "हम 24 घंटे के अंदर जवाब देते हैं।",
        "order_none": "किसी एक ऑर्डर के बारे में नहीं",
        "st_open": "खुला", "st_answered": "जवाब दिया गया", "st_closed": "बंद",
        "auto_subject": "आपके ऑर्डर में एक दिक्कत",
        "your_reference": "आपका रेफरेंस %s है - दोबारा लिखना हो तो यही बताइए।",
        "mail_subject": "आपका संदेश मिल गया (%s)",
        "mail_body": "धन्यवाद - आपकी बात हमारी सूची में आ गई है।\n\nआपका रेफरेंस %s है। "
                     "हम 24 घंटे के अंदर जवाब देते हैं। साइन इन करके सपोर्ट पेज पर आप हमारा जवाब "
                     "पढ़ सकते हैं और उसका जवाब भी दे सकते हैं।\n\n- RashiKundli\n",
        "thanks": "धन्यवाद - आपकी बात हमारी सूची में आ गई है, हम ई-मेल पर जवाब देंगे। अगर किसी पेमेंट वाले "
                  "ऑर्डर में दिक्कत आई है तो पैसे अपने आप आपके वॉलेट में वापस आ जाते हैं।",
        "need_email": "जवाब देने के लिए एक ई-मेल पता लिखिए।",
        "need_body": "क्या हुआ, वह लिखिए - जवाब देने के लिए कुछ तो चाहिए।",
        "too_many": "आपने पिछले एक घंटे में कई संदेश भेजे हैं। सब हमारी सूची में हैं - एक और भेजने की जगह "
                    "हमें जवाब देने का थोड़ा समय दीजिए।",
        "broke": "हमारी तरफ़ से इसे सहेजने में कुछ गड़बड़ हुई। एक मिनट बाद दोबारा कोशिश कीजिए।",
        "category_label": "यह किस बारे में है?",
        "cat_report_not_received": "रिपोर्ट नहीं मिली",
        "cat_wrong_birth_details": "जन्म विवरण ग़लत है",
        "cat_payment_or_wallet": "भुगतान या वॉलेट",
        "cat_refund": "रिफ़ंड",
        "cat_report_content": "रिपोर्ट में लिखी बात पर सवाल",
        "cat_other": "कुछ और",
        "thread_heading": "आपके संदेश",
        "thread_from_us": "RashiKundli",
        "thread_from_you": "आप",
        "thread_reply": "जवाब",
        "thread_send": "जवाब भेजिए",
        "thread_closed": "यह बातचीत बंद हो चुकी है। ज़रूरत हो तो ऊपर नया संदेश भेजिए।",
        "thread_none": "इस समय कुछ खुला नहीं है।",
        "reply_closed": "यह बातचीत बंद हो चुकी है। कृपया ऊपर नया संदेश भेजिए।",
        "reply_not_yours": "आपके खाते में वह बातचीत नहीं मिली।",
    },
    "mr": {
        "title": "मदत",
        "description": "ऑर्डरमध्ये अडचण, रिपोर्ट मिळाला नाही, किंवा काही प्रश्न - इथे लिहा, आम्ही ई-मेलवर उत्तर देऊ.",
        "heading": "आम्ही कशी मदत करू शकतो?",
        "intro": "काय झाले ते लिहा. ऑर्डरबद्दल असेल तर त्याचा नंबर लिहा, आम्ही पाहून घेऊ - "
                 "दुसरे काही शोधायची गरज नाही.",
        "email_label": "तुमचा ई-मेल पत्ता",
        "email_help": "उत्तर इथेच येईल, म्हणून तुम्ही वाचू शकता तोच पत्ता लिहा.",
        "order_label": "ऑर्डर नंबर (असल्यास)",
        "order_help": "तो तुमच्या पेमेंट ई-मेलमध्ये आहे. सापडला नाही तर रिकामा ठेवा.",
        "subject_label": "कशाबद्दल आहे?",
        "body_label": "काय झाले?",
        "submit": "पाठवा",
        "thanks_heading": "मिळाले",
        "within_24": "आम्ही 24 तासांत उत्तर देतो.",
        "order_none": "कोणत्या एका ऑर्डरबाबत नाही",
        "st_open": "उघडे", "st_answered": "उत्तर दिले", "st_closed": "बंद",
        "auto_subject": "तुमच्या ऑर्डरमध्ये एक अडचण",
        "your_reference": "तुमचा संदर्भ %s आहे - पुन्हा लिहिल्यास हाच कळवा.",
        "mail_subject": "तुमचा संदेश मिळाला (%s)",
        "mail_body": "धन्यवाद - तुमची तक्रार आमच्या सूचीत आली आहे.\n\nतुमचा संदर्भ %s आहे. "
                     "आम्ही 24 तासांत उत्तर देतो. साइन इन करून सपोर्ट पेजवर तुम्ही आमचे "
                     "उत्तर वाचू शकता आणि त्याला उत्तरही देखू शकता.\n\n- RashiKundli\n",
        "thanks": "धन्यवाद - तुमची तक्रार आमच्या सूचीत आली आहे, आम्ही ई-मेलवर उत्तर देऊ. पेमेंट झालेल्या "
                  "ऑर्डरमध्ये अडचण आली असेल तर पैसे आपोआप तुमच्या वॉलेटमध्ये परत येतात.",
        "need_email": "उत्तर देण्यासाठी एक ई-मेल पत्ता लिहा.",
        "need_body": "काय झाले ते लिहा - उत्तर देण्यासाठी काहीतरी हवे.",
        "too_many": "तुम्ही गेल्या तासात अनेक संदेश पाठवले आहेत. सगळे आमच्या सूचीत आहेत - आणखी एक "
                    "पाठवण्याऐवजी आम्हाला उत्तर द्यायला थोडा वेळ द्या.",
        "broke": "आमच्या बाजूने हे जतन करताना काहीतरी चुकले. एका मिनिटाने पुन्हा प्रयत्न करा.",
        "category_label": "हे कशाबद्दल आहे?",
        "cat_report_not_received": "रिपोर्ट मिळाली नाही",
        "cat_wrong_birth_details": "जन्मतपशील चुकीचा आहे",
        "cat_payment_or_wallet": "पेमेंट किंवा वॉलेट",
        "cat_refund": "परतावा",
        "cat_report_content": "रिपोर्टमधील मजकुराबद्दल प्रश्न",
        "cat_other": "आणखी काही",
        "thread_heading": "तुमचे संदेश",
        "thread_from_us": "RashiKundli",
        "thread_from_you": "तुम्ही",
        "thread_reply": "उत्तर",
        "thread_send": "उत्तर पाठवा",
        "thread_closed": "हा संवाद बंद झाला आहे. गरज असल्यास वर नवा संदेश पाठवा.",
        "thread_none": "सध्या काहीही उघडे नाही.",
        "reply_closed": "हा संवाद बंद केला गेला आहे. कृपया वर नवा संदेश पाठवा.",
        "reply_not_yours": "तुमच्या खात्यावर तो संवाद सापडला नाही.",
    },
}


def _ip_key(request: Request) -> str:
    """Through the admin's own helper, so the support limit counts a visitor the same way the login
    limit and the audit log do - a second notion of "who is this" would disagree with both."""
    from app.admin import audit

    return audit.ip_key_of(request)


def _mine(request: Request, copy: dict) -> list[dict]:
    """The signed-in customer's tickets, newest first, each with its whole thread.

    KEYED ON THE SESSION, never on a form field. An id in a URL or a hidden input would let anybody
    holding a ticket id read a stranger's conversation, and ticket ids travel in e-mail. The session
    cookie is the only thing here that says who somebody is.
    """
    email = accounts.session_email(request)
    if not email:
        return []
    out = []
    for one in tickets.for_email(email):
        out.append({"ticket": one, "thread": tickets.thread(one.id),
                    # in the reader's own language, not the English the admin screen stores
                    "subject": local_subject(one.subject, copy, automatic=one.automatic),
                    "status": local_status(one.status, copy),
                    "open": one.status != tickets.CLOSED})
    return out


def _my_orders(request: Request) -> list[dict]:
    """Their own paid orders, for the picker decision 36 asks for: "pick one of their orders".

    The field was a free-text box, which asks somebody who already has a problem to go and find an
    order id in a payment e-mail and copy it correctly. That is the friction that turns a complaint
    into a shrug, on the one form whose whole purpose is to be easy to reach.

    PRODUCT AND DATE ONLY in the label. Not a birth date, not a name - guardrail (4) says no birth
    details in a ticket unless the customer typed them, and a dropdown that spells somebody's date
    of birth into the page would put it there on every visit without anybody choosing to.

    Signed out there is no list to show, and the free-text field stays: that route still works for
    the visitor who has an order and no account.
    """
    signed_in = accounts.session_email(request)
    if not signed_in:
        return []
    try:
        from app.payments import store

        mine = store.orders_for_email(accounts.normalise(signed_in), limit=20)
    except Exception:          # noqa: BLE001 - a broken picker may not take the whole form down
        log.exception("could not list orders for the support picker")
        return []
    out = []
    for order in mine:
        when = dt.datetime.fromtimestamp(order["created_at"]).strftime("%d %b %Y")
        out.append({"id": str(order["id"]), "label": f'{order["product"]} - {when}'})
    return out


def _confirm(ticket, copy: dict) -> bool:
    """The confirmation decision 36 asks for, in the language they wrote in.

    SAME RULE AS THE OWNER'S NOTIFICATION: the ticket is already stored, so this may not fail the
    request. A customer told "something went wrong" after we have their message sends it again, and
    now there are two tickets about one problem and they still have not been answered.

    It carries the reference because an id a person cannot see is not a reference. It does NOT
    repeat their own message back at them: the page they are looking at already has it, and a
    support e-mail is not the place to put somebody's words about a payment problem into another
    mailbox.
    """
    from app import mailer

    try:
        reference = ticket.reference or ticket.id
        return bool(mailer.send(ticket.email,
                                copy["mail_subject"] % reference,
                                copy["mail_body"] % reference))
    except Exception:
        log.exception("could not confirm ticket %s to the customer", ticket.id)
        return False


def _context(request: Request, lang: str, *, problem: str = "", done: bool = False,
             sent: dict | None = None, reference: str | None = None) -> dict:
    copy = COPY[lang]
    context = page_context("support", lang)
    # ?order=... from the order page's "Problem with this order?" link, so the form opens already
    # naming the purchase. Only ever used to PREFILL a form field - it is the customer's own words
    # and their own session that decide anything, never this.
    sent = dict(sent or {})
    # THEIR OWN ADDRESS, PREFILLED when we know it. The field is `required`, so a signed-in
    # customer who left it blank was stopped by their own browser before the form was ever sent -
    # which the browser check found by being unable to submit the page at all. Asking somebody who
    # is signed in to type the address we already have them signed in under is friction on the one
    # form whose purpose is to be easy to reach.
    signed_in_email = accounts.session_email(request)
    if not sent.get("email") and signed_in_email:
        sent["email"] = signed_in_email
    if not sent.get("order_id"):
        sent["order_id"] = (request.query_params.get("order") or "").strip()[:64]
    context.update(copy=copy, problem=problem, done=done, sent=sent or {},
                   # FROM THE MODULE THAT ENFORCES IT. The two textareas hardcoded 4000 while
                   # tickets.MAX_BODY said 2000, so the browser would happily accept a message the
                   # server then truncated without a word - a form that takes what it throws away.
                   max_body=tickets.MAX_BODY,
                   my_orders=_my_orders(request),
                   # The reference, so the page they land on after writing to us tells them what to
                   # quote. An id that only exists in an e-mail is no use to somebody whose e-mail
                   # has not arrived yet.
                   reference=reference or "",
                   # THEIR OWN TICKETS, when we know who they are. Before this the page could take a
                   # problem and never show an answer: the reply went out as an e-mail and left
                   # nothing here to open. Signed out this is empty and the page is exactly what it
                   # was - decision 36 keeps the e-mail route for visitors we cannot identify.
                   mine=_mine(request, copy),
                   categories=[(key, copy[f"cat_{key}"]) for key in CATEGORIES],
                   title=copy["title"], description=copy["description"],
                   # EVERY SITEMAP URL CARRIES STRUCTURED DATA, which tests/test_seo.py asserts over
                   # the whole population rather than over a sample - so a new registered page cannot
                   # quietly ship without it.
                   # Through routes._json_ld, which is what serialises a block to JSON and marks it
                   # safe. Handing base.html a bare dict renders a PYTHON repr - single quotes - and
                   # the structured data silently fails to parse while the page looks perfect. And
                   # i18n.HTML_LANG, not the bare key: "hi-IN", the code every other block uses.
                   # AND A BREADCRUMB, which this page shipped without. Every other page carries
                   # one and tests/test_pages_i18n.py checks that the first crumb is the reader's
                   # own home - this page had only the ContactPage block, so the list was empty and
                   # that check had been red since the page landed.
                   json_ld=[_json_ld(seo.breadcrumbs([(page_context("support", lang)["ui"]["home"],
                                                       i18n.url_for("home", lang)),
                                                      (copy["heading"], i18n.url_for("support", lang))])),
                            _json_ld(seo.contact_page(copy["title"], i18n.url_for("support", lang),
                                                      copy["description"], i18n.HTML_LANG[lang]))],
                   # INDEXABLE, after trying the opposite. noindex was the instinct - a form that
                   # writes rows has nothing to rank, and a crawlable public writer is a spam target -
                   # but tests/test_seo.py refuses it, and it is right: the sitemap is asserted equal
                   # to the registry, so a registered page IS submitted to Google, and submitting a
                   # url while telling Google not to index it is a contradiction rather than a
                   # precaution. A support page is also a thing a buyer looks for before paying. The
                   # spam answer is the rate limit in app/tickets.py, not hiding from crawlers.
                   robots="max-image-preview:large")
    return context


def _render(request: Request, context: dict, status: int = 200) -> HTMLResponse:
    """`respond` takes no status code - it returns the response, so the code is set on it here, the
    same way app/admin/offers_web.py does. Going through `respond` rather than building a
    TemplateResponse is what gives this page the account menu and the private-cache headers that
    every other page has."""
    response = respond(request, "support.html", context)
    response.status_code = status
    return response


def _reply(request: Request, lang: str, ticket_id: str, body: str) -> HTMLResponse:
    """A customer answering us in their own thread.

    THE OWNERSHIP CHECK IS THE WHOLE OF THE SECURITY HERE, and it is deliberately not a comparison
    against a form field. Ticket ids travel in e-mail, so anybody who has ever been forwarded one
    could otherwise post into a stranger's conversation - and read our reply to them on the next
    page load. The session cookie is the only thing on this page that says who somebody is, so the
    ticket's address is compared against THAT, normalised the same way the writer stores it.

    A visitor we cannot identify is told nothing about whether the ticket exists. "We could not find
    that conversation on your account" is the same answer for a stranger's ticket and for a
    misremembered id, which is the point: a different message for each would confirm which ids are
    real.
    """
    copy = COPY[lang]
    signed_in = accounts.session_email(request)
    if not signed_in:
        return _render(request, _context(request, lang, problem=copy["reply_not_yours"]), 403)

    one = tickets.get(ticket_id)
    mine = one is not None and (one.email or "").strip().lower() == signed_in.strip().lower()
    if not mine:
        return _render(request, _context(request, lang, problem=copy["reply_not_yours"]), 404)
    if not body:
        return _render(request, _context(request, lang, problem=copy["need_body"]), 400)

    try:
        tickets.reply(ticket_id, tickets.CUSTOMER, body, ip_key=_ip_key(request))
    except tickets.TicketClosed:
        return _render(request, _context(request, lang, problem=copy["reply_closed"]), 409)
    except tickets.TooManyTickets:
        return _render(request, _context(request, lang, problem=copy["too_many"]), 429)
    except Exception:
        log.exception("could not add a reply to ticket %s", ticket_id)
        return _render(request, _context(request, lang, problem=copy["broke"]), 500)

    return _render(request, _context(request, lang, done=True))


def _page(lang: str):
    def support_page(request: Request) -> HTMLResponse:
        return _render(request, _context(request, lang))

    return support_page


def _submit(lang: str):
    async def support_submit(request: Request) -> HTMLResponse:
        copy = COPY[lang]
        raw = (await request.body())[:MAX_BODY_BYTES].decode("utf-8", "replace")
        posted = {key: values[-1] for key, values in parse_qs(raw, keep_blank_values=True).items()}
        # A REPLY TO AN EXISTING THREAD, which arrives at the same URL because this page has no
        # JavaScript and one urlencoded POST per language is the whole form machinery it has.
        reply_to = (posted.get("reply_to") or "").strip()[:64]
        if reply_to:
            return _reply(request, lang, reply_to, (posted.get("body") or "").strip())

        email = (posted.get("email") or "").strip()
        # THE CATEGORY IS NOW THE SUBJECT. The decision replaces a free-text "what is it about?"
        # with six named choices, because a queue sorted by whatever people typed cannot be
        # triaged. The chosen KEY comes back on a refusal so the select keeps their answer.
        category = (posted.get("category") or "").strip()
        subject = category_subject(category)
        body = (posted.get("body") or "").strip()
        order_id = (posted.get("order_id") or "").strip()[:64] or None
        # WHAT THEY TYPED COMES BACK on every refusal. A support form that empties itself when it
        # complains has taken a person who already has one problem and given them a second.
        sent = {"email": email, "category": category, "body": body, "order_id": order_id or ""}

        if "@" not in email or "." not in email.split("@")[-1]:
            return _render(request,
                           _context(request, lang, problem=copy["need_email"], sent=sent), 400)
        if not body:
            return _render(request,
                           _context(request, lang, problem=copy["need_body"], sent=sent), 400)

        try:
            one = tickets.open_customer_ticket(email, subject, body, order_id=order_id,
                                               language=lang, ip_key=_ip_key(request))
        except tickets.TooManyTickets:
            return _render(request,
                           _context(request, lang, problem=copy["too_many"], sent=sent), 429)
        except Exception:
            # NEVER A TRACEBACK AT A PERSON WITH A PROBLEM, and never a silent success either: this
            # page's whole purpose is that somebody hears them, so a failure has to say so.
            log.exception("could not open a support ticket")
            return _render(request,
                           _context(request, lang, problem=copy["broke"], sent=sent), 500)

        # THE TICKET IS STORED BY NOW, so neither of these may fail the request. The e-mails are
        # how somebody finds out: the order that prompted decision 36 sat twenty-five hours because
        # nothing told anybody, and a ticket nobody is told about is that same silence with a
        # database row in it. But answering a customer with an error after we have their message
        # would only make them send it again, so a mail failure is logged, not shown.
        if one is not None:
            tickets.notify_owner(one)
            _confirm(one, copy)
        return _render(request, _context(request, lang, done=True, reference=getattr(one, "reference", None)))

    return support_submit


for _lang, _path in i18n.PAGES["support"].items():
    router.add_api_route(_path, _page(_lang), methods=["GET"], include_in_schema=False)
    router.add_api_route(_path, _submit(_lang), methods=["POST"], include_in_schema=False)
