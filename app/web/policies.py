"""Trust / policy pages: /about /contact /pricing /delivery-policy /privacy /terms /refund-policy /disclaimer.

Plain MVP texts for a standalone Indian astrology site that sells digital goods through Razorpay (which asks for
these pages before activating live payments). Business details come from app/web/site.py - placeholders in
[SQUARE BRACKETS] until they are filled in. This is sensible default wording, not
legal advice; have it reviewed before launch. A block is a paragraph (str) or a bullet list (list[str]);
`{name}`-style fields are filled from `site` at render time.
"""

from dataclasses import dataclass

from app.web.pages import Section


@dataclass(frozen=True)
class PolicyPage:
    slug: str
    nav_label: str
    title: str
    meta_description: str
    h1: str
    intro: str
    sections: tuple[Section, ...]
    # "Last updated" for THIS page, when it differs from the set's date in site.POLICIES_UPDATED. /pricing and
    # /delivery-policy were written on 2026-09-29 and did not exist on the set's date, so printing that date
    # would be a claim about a page that had not been written yet.
    updated: str = ""

    @property
    def path(self) -> str:
        return f"/{self.slug}"


ABOUT = PolicyPage(
    slug="about", nav_label="About", title="About Us",
    meta_description="Who we are and how this site works: Vedic astrology charts calculated with the Swiss Ephemeris, "
                     "with optional AI-written interpretation reports and consultation.",
    h1="About {site_name}",
    intro="{site_name} offers accurate Vedic astrology tools in English, Hindi and Marathi - free to use, without sign-up.",
    sections=(
        Section("What we do", (
            "Every chart, date and degree on this site is calculated with the Swiss Ephemeris using the sidereal zodiac "
            "and the Lahiri ayanamsa followed by Indian panchangs. The janam kundali, kundali matching, mangal dosha and "
            "sade sati tools and all rashifal pages are free.",
            "For those who want more depth we sell a small number of digital products: detailed interpretation reports "
            "delivered as a PDF, and the AI consultation - a set of questions you can ask about your own chart, which "
            "always comes with your detailed Kundali report as a PDF. In these products an AI model explains "
            "the calculated chart in plain language. The AI never calculates positions or dates - it only interprets the "
            "Swiss Ephemeris results - and every report is checked automatically against the chart data before delivery.",
        )),
        Section("Two systems, and only one of them is AI", (
            "Everything here is built out of two layers that never swap jobs. The first is the Swiss Ephemeris - "
            "the astronomical calculation library professional astrology software and observatories use - which "
            "takes your date, time and place of birth and computes the exact positions of the nine grahas, your "
            "lagna, your nakshatra, every Vimshottari dasha date, your mangal dosha status and the exact start and "
            "end of a sade sati. That layer is arithmetic, not opinion: the same birth details give the same "
            "numbers today, next year, and on anybody else's machine.",
            "The second layer is the AI, and it only ever reads what the first layer produced. It explains your "
            "chart in plain English, Hindi or Marathi, the way a knowledgeable astrologer would, and it is not "
            "allowed to work out a position or a date for itself. Every report is checked automatically against "
            "the calculated chart before it is delivered - which is why the dates in a {site_name} report are the "
            "engine's dates and not a sentence an AI wrote.",
            "That split is the whole accuracy claim, and it is worth being plain about why. The mistake a careful "
            "human astrologer can still make is an arithmetic one - a missed minute of birth time, the wrong "
            "ayanamsa, a digit transposed halfway down a page of longhand - and that is precisely the step the "
            "Swiss Ephemeris removes. The AI removes none of the judgement; it only puts a correct chart into "
            "words you can read.",
        )),
        Section("A discipline of precise records", (
            "Indian astrology has always been a discipline of record-keeping. Maharishi Bhrigu, one of the "
            "Saptarishis, is said to have compiled hundreds of thousands of horoscopes by hand, over a lifetime, "
            "to build the body of material predictive astrology still draws on. What took a sage years of manual "
            "calculation, the Swiss Ephemeris now computes in well under a second, without the transcription slips "
            "that even patient hand-work cannot fully avoid.",
            "To be exact about what we are and are not claiming: we do not use the Bhrigu Samhita, and nothing on "
            "this site is drawn from its texts. The continuity we mean is one of precision-mindedness - the same "
            "insistence on getting the numbers exactly right, with better tools for the arithmetic.",
        )),
        Section("What we believe", (
            "Astrology is a traditional, faith-based practice. We present it constructively: no fear, no predictions of "
            "death, illness or disaster, no selling of gemstones or paid rituals. Use what you read here for reflection "
            "and guidance alongside your own judgement, and consult qualified professionals for health, legal or "
            "financial decisions.",
        )),
        Section("Who runs this site", (
            "{site_name} is operated by {legal_entity}, {legal_address}. {gstin_line}. Questions, feedback and "
            "support requests are welcome - see the contact page.",
        )),
        # AGPL section 13: people who use the site over the network are offered its source. Kept short and factual;
        # the position changes if the Swiss Ephemeris professional licence is bought (see LICENSE in the repository).
        Section("Source code and licence", (
            "This website's software is free software under the GNU Affero General Public License, version 3 or "
            "later, because it uses the Swiss Ephemeris through pyswisseph under that licence. The complete "
            "corresponding source code of the version running here is published at {source_url}.",
            "The Swiss Ephemeris itself is by Astrodienst AG, Zurich. If we move to the Swiss Ephemeris "
            "Professional License, this notice will be updated.",
        )),
    ),
)

CONTACT = PolicyPage(
    slug="contact", nav_label="Contact", title="Contact Us",
    meta_description="Contact and support details: e-mail, phone and postal address, and what to include when you write "
                     "about a payment or a report.",
    h1="Contact us",
    intro="We usually reply within two working days.",
    sections=(
        Section("How to reach us", (
            ["E-mail: {support_email}", "{support_phone_line}",
             "Postal address: {legal_entity}, {legal_address}", "{gstin_line}"],
        )),
        Section("About a payment or a report", (
            "Please include the order reference shown on your order page (it starts with order_) and the e-mail or "
            "phone number you entered while paying. Never send card numbers, UPI PINs or OTPs - we will never ask for them.",
            "If you paid but your report or questions did not arrive, write to us: every payment is recorded on our side "
            "and we will either deliver your purchase or refund it, as described in the refund policy.",
        )),
    ),
)

PRIVACY = PolicyPage(
    slug="privacy", nav_label="Privacy Policy", title="Privacy Policy",
    meta_description="What personal information this site collects - birth details, contact details for payments, chat "
                     "messages - why, who processes it, how long it is kept and how to have it deleted.",
    h1="Privacy policy",
    intro="This policy explains what information {site_name} (operated by {legal_entity}) collects, why, and what "
          "choices you have. Last updated: {policies_updated}.",
    sections=(
        Section("Information you give us", (
            ["Birth details (date, time and place of birth) and, optionally, a name. They are used to calculate your "
             "chart. For the free tools they are processed in memory to answer your request and are not stored with your "
             "identity.",
             "When you buy a report: the birth details, the language and the optional name for that report are stored "
             "with your order so that we can generate the report and let you download it again.",
             "When you use the AI consultation: your birth details and the messages of the conversation are stored so that "
             "the conversation can continue and your remaining questions can be counted. The chart itself is computed "
             "on our own servers with the Swiss Ephemeris, not by the AI.",
             "Your e-mail address, which checkout requires. We send you one message per purchase: the permanent "
             "link to your order, so that you can download your report again on any device. It is also how we "
             "reach you about that purchase if something goes wrong. The mobile number beside it stays optional.",
             "A mobile number, if you choose to give one, for your payment receipt and for support.",
             "When you sign in to the AI astrologer: your name and your e-mail address. The AI astrologer is "
             "the only part of this site that asks you to sign in, and it asks because its free questions "
             "belong to a person rather than to a browser - without an account the same free questions are "
             "available again in every private window, and we would have to stop offering them. The free "
             "tools - birth chart, matching, mangal dosha, sade sati and every horoscope page - never ask you "
             "to sign in.",
             "There is no password. Signing in sends a six-digit code to your address, which works once and "
             "expires in ten minutes. We store that code only as a one-way hash, never in a form that could "
             "be read back, and we delete it the moment it is used."],
        )),
        Section("What we count, and what we do not keep", (
            ["We count how many people visit, which pages they read, in which language, and which tools they "
             "use. We do this ourselves, on our own server - there is no third-party analytics script "
             "watching you here.",
             "WE DO NOT STORE YOUR IP ADDRESS. To count one person once a day without identifying them, "
             "your IP address and browser description are combined with a secret that changes every day and "
             "turned into a one-way hash. The hash is what we keep; the address itself is never written "
             "down. Because the secret changes daily, the same browser produces an unrelated value "
             "tomorrow, so these counts cannot be joined up into a history of you.",
             "Alongside that we record what the software did: which feature was used, in which language, "
             "whether it worked, and what it cost us to run. Where you are signed in this is recorded "
             "against your account identifier - itself a hash, not your address - so that we can see what "
             "the service costs and whether it is sustainable.",
             "We do not record the text of your questions or of the astrologer's answers in any of this. "
             "Our own dashboard shows counts and costs and cannot show a conversation. Reading the contents "
             "of a consultation is a separate act that requires a written reason and is itself recorded.",
             "Obvious crawlers and bots are excluded from these counts rather than stored."],
        )),
        Section("Your account, and how long we keep it", (
            ["Your name and e-mail address are kept while your account is in use and for three years after "
             "your last paid order, which is the period Indian tax law requires us to be able to produce an "
             "invoice for. After that they are deleted.",
             "We never sell your name or address, never pass them to anyone except the processors named "
             "below, and never send you marketing you did not ask for. The only e-mail we send you without "
             "being asked is about a purchase you made.",
             "Under the Digital Personal Data Protection Act, 2023 you may ask us what we hold about you, ask "
             "us to correct it, ask us to delete it, and withdraw consent at any time. Write to the grievance "
             "officer at the address at the foot of this page and we will act within thirty days. Deleting "
             "your account does not delete the invoices for orders you have already placed, because we are "
             "required to keep those.",
             "A sign-in session is a cookie named sid that holds your verified address and nothing else. It "
             "lasts thirty days and can do only two things: spend questions your account has already paid "
             "for, and show you your own orders. Signing out removes it."],
        )),
        Section("Information collected automatically", (
            ["A first-party cookie named uid that holds a random identifier. It remembers your free and paid consultation "
             "questions and your purchases. It is not used for advertising or cross-site tracking.",
             "Google Analytics cookies, named _ga and _ga_ followed by the property's identifier, set by Google's "
             "measurement script on every page. They count visits and show us which pages are used, on what kind of "
             "device, and the general region a visit came from. They hold a random identifier, not your name, and we "
             "do not use them for advertising or to build a profile of you. Google's own privacy policy applies to "
             "what its script collects. Any content blocker, or your browser's Do Not Track setting where Google "
             "honours it, stops the script; the site works exactly the same without it.",
             "Your browser's local storage keeps your last entered birth details and chat session on your own device for "
             "convenience; it is not sent anywhere except with your own requests.",
             "Server logs (IP address, time, page requested, browser type) kept for security and troubleshooting. For "
             "rate limiting we store only a keyed hash of your network address, never the address itself.",
             "Your location, and only if you tap \u201cUse My Location\u201d on one of the tool pages. Your browser asks "
             "your permission first. The coordinates it returns are used on your own device, to pick the nearest city "
             "from the public list of cities this site has already sent to your browser. Those coordinates are never "
             "transmitted to us or to anyone else, we never see them and we do not store them - the only thing "
             "submitted with your chart request is the city name you end up with, exactly as if you had typed it. The "
             "button is never required: typing the city does the same thing."],
        )),
        Section("Payments", (
            "Payments are processed by Razorpay. Card, UPI, netbanking and wallet details are entered on Razorpay's secure "
            "checkout and never reach our servers. We receive and store the payment and order identifiers, the amount and "
            "the payment status. Razorpay's own privacy policy applies to the information you give them.",
        )),
        Section("AI processing", (
            "Your chart is never written by an AI: it is calculated on our own servers with the Swiss Ephemeris. "
            "For paid reports and the AI consultation, the calculated chart data and (for the consultation) your messages "
            "are sent to our AI provider, Anthropic, to write the interpretation. Your name, e-mail address and phone "
            "number are not sent to the AI provider. Rashifal pages are general readings and involve no personal data.",
        )),
        # REQUIRED BY THE YOUTUBE API SERVICES TERMS, not optional wording. A client that uploads through
        # the API must disclose that it does, link to the YouTube Terms of Service and to Google's privacy
        # policy, and say how its access can be revoked. The upload client is NOT in this repository - it
        # lives in the video pipeline - which is exactly why the disclosure has to live here: the obligation
        # follows the site that publishes the videos, not the code that happens to call the API.
        Section("YouTube API Services", (
            "{site_name} uses YouTube API Services to upload our own videos to our own YouTube channel. We do "
            "not access, collect or store any YouTube data of our visitors. By watching our videos on YouTube "
            "you are bound by the YouTube Terms of Service (https://www.youtube.com/t/terms). For how Google "
            "handles data, see the Google Privacy Policy (https://policies.google.com/privacy). Our access can "
            "be revoked at any time via https://security.google.com/settings/security/permissions.",
            "We do not embed YouTube players in these pages. Our videos are watched on YouTube itself, so no "
            "player, script or cookie from YouTube is loaded while you are reading this site.",
        )),
        Section("How we use and share information", (
            ["To provide the tools, reports and consultation you ask for, and to give you access to what you bought.",
             "To prevent abuse, keep the service secure and meet legal and tax obligations.",
             "We do not sell personal information. We share it only with the service providers needed to run the site "
             "(hosting, Razorpay for payments, Anthropic for AI interpretation of the chart the Swiss Ephemeris has already "
             "calculated here, Google Analytics for measuring traffic, Resend for sending that one e-mail) and "
             "when the law requires it.",
             "If advertising is shown on free pages in the future, this policy will be updated before it starts to name "
             "the advertising partner and the cookies involved.",
             # THIS IS THAT UPDATE, written before the tags were switched on rather than after, which is
             # what the sentence above commits us to. It describes what happens IF the identifiers are
             # configured; nothing below runs on a site that has not been given them.
             "Advertising measurement, if it is switched on, uses Meta (Facebook) Pixel and Google Ads. "
             "Meta's pixel sets cookies named _fbp, and reads a _fbc value from an advertisement's own "
             "click identifier; Google Ads sets cookies in the _gcl family. They are used for one thing: "
             "to tell which advertisement brought somebody to the site and whether an order followed. "
             "They are never loaded until you have been asked and have said yes - saying no, or simply "
             "not answering, means the scripts are not fetched at all and no advertising cookie is set. "
             "Your answer is kept in a first-party cookie named ad_consent that holds only the word yes "
             "or no, for six months, after which you are asked again. Clearing your cookies clears it. "
             "A purchase is reported to those partners as an amount and a currency - never a name, an "
             "e-mail address, a birth date or anything from your chart."],
        )),
        Section("Retention and your choices", (
            "Order records are kept for as long as tax and accounting law requires. Purchased reports stay available from "
            "your order page so that you can download them again. Consultation conversations are kept so that you can "
            "return to them.",
            "You can ask us to delete your consultation conversations, the birth details attached to your orders, or your "
            "contact details by writing to {support_email}. We will act on the request within 30 days, except where we are "
            "legally required to keep a record. You can clear the cookie and local storage in your browser at any time; "
            "keep your order page link, because it is what lets you reach a purchase without the cookie.",
        )),
        Section("Children", (
            "The paid services are intended for adults (18 and over). A parent or guardian may create a child's chart.",
        )),
        Section("Contact and grievances", (
            "For any privacy question or complaint, contact the grievance officer at {legal_entity}: "
            "{contact_details}.",
        )),
    ),
    # THE YOUTUBE CLAUSE WAS ADDED ON 2 DECEMBER 2026, after the set's date in site.POLICIES_UPDATED.
    # A privacy policy whose "last updated" line predates its newest clause tells the reader the
    # opposite of the truth, so this page dates itself, exactly as /pricing and /delivery-policy do.
    updated="2 December 2026",
)

TERMS = PolicyPage(
    slug="terms", nav_label="Terms of Use", title="Terms of Use",
    meta_description="Terms for using the free astrology tools and buying digital reports and consultation questions: "
                     "prices in INR, delivery, acceptable use, liability and governing law.",
    h1="Terms of use",
    intro="By using {site_name} you agree to these terms. The site is operated by {legal_entity}. "
          "Last updated: {policies_updated}.",
    sections=(
        Section("Who you are buying from", (
            "{site_name} is a service of {legal_entity}, {legal_address}. {gstin_line}. Support is by e-mail at "
            "{support_email}; all prices on this site are in Indian rupees (INR) and include any applicable taxes.",
        )),
        Section("Your account for the AI astrologer", (
            ["The AI astrologer requires a free account: your name and an e-mail address you can receive mail "
             "at. Everything else on this site - birth chart, horoscope matching, mangal dosha, sade sati and "
             "every horoscope page - is free to use with no account at all. The account changes nothing about "
             "how the answers are produced: every position and date is still calculated with the Swiss "
             "Ephemeris, and the AI only ever explains what that calculation found.",
             "The account exists so that the free questions belong to a person rather than to a browser. One "
             "person, one account: addresses that are aliases of the same inbox are treated as one account, "
             "and temporary-inbox providers are not accepted. Opening accounts to collect free questions "
             "repeatedly is a misuse of the service and we may decline or close such accounts.",
             "Questions you have PAID for are not affected by any of this. They belong to the account that "
             "bought them, and your purchase e-mail always contains a link that opens your order without "
             "signing in at all.",
             "There is no password. Anyone who can read your e-mail can sign in as you, which is why we never "
             "ask you for the code and nobody from {site_name} will ever telephone or message you about it."],
        )),
        Section("The service", (
            "{site_name} provides Vedic astrology calculations made with the Swiss Ephemeris (sidereal zodiac, Lahiri "
            "ayanamsa), general rashifal readings, AI-written interpretation reports of those calculations and an "
            "AI consultation chat. Astrology is a traditional, faith-based practice: the content is offered "
            "for guidance and reflection only. It is not a prediction of certain events and not medical, legal, "
            "financial or psychological advice. Decisions you take remain your own responsibility.",
        )),
        Section("Accuracy", (
            "Planetary positions are computed with the Swiss Ephemeris and depend on the birth details you enter; a wrong "
            "birth time or place gives a different chart. Interpretations are written by an AI model from that chart and "
            "checked automatically, but they may still contain mistakes. Tell us if you find one.",
        )),
        Section("Paid products, prices and delivery", (
            ["Prices are shown in Indian rupees (INR) and include applicable taxes unless stated otherwise.",
             "Reports are digital goods delivered as a PDF download, normally within a few minutes of a successful payment. "
             "Your order page is the permanent link to your purchase - please keep it.",
             "A consultation purchase adds a fixed number of questions to your consultation in this browser and includes "
             "the detailed Kundali report (PDF) for the birth details of that consultation. Questions do not expire.",
             "Payments are handled by Razorpay. Refunds are described in the refund policy.",
             "Purchased content is for your personal, non-commercial use."],
        )),
        # PUBLISHED BEFORE THE WALLET UI GOES LIVE, which is the condition set for it. Stored value
        # with no written terms is the kind of gap that only shows up in a complaint.
        #
        # EVERY CLAUSE HERE WAS CHECKED AGAINST THE CODE, not just written down. No expiry and no
        # interest: nothing in app/payments/wallet*.py implements either. No withdrawal or transfer:
        # there is no such path in the module at all. GST on spend and not on recharge: that is
        # wallet_topup.py's own documented reasoning - a top-up is money in, not a supply, so the tax
        # point belongs to the moment the balance buys something. Corrections by a logged admin entry:
        # app/admin/wallet_web.adjust records the reason and the actor.
        #
        # THE CLAUSE THAT WAS HELD BACK, AND IS NOW KEPT. The instruction was that a failed or late
        # report is "refunded to the wallet automatically". When this page was written that was not true
        # of the code, so it was not written down: a promise the code does not keep, in the one document
        # a customer could hold us to, is worse than a clause that is merely less generous. settle.py is
        # now the caller - the full amount, keyed on the order id so it happens once, driven by
        # alerts.timer every fifteen minutes - so the FAILED half is written below as a promise.
        # 
        # ONE CORRECTION TO THE REASONING I GAVE THEN. I said nothing schedules the lateness check
        # because alerts.send_digest is reachable only from that module's own __main__. That __main__ IS
        # the entry point: deploy/systemd/alerts.timer runs `python -m app.admin.alerts` every fifteen
        # minutes and scripts/deploy.sh enables it. The other two reasons stood on their own.
        # 
        # LATE IS STILL NOT AUTOMATIC, and the wording keeps the two apart. A report that FAILED is
        # settled by settle.py. A report that merely ARRIVED LATE is not: delivery_miss_credit still has
        # no caller, and its credit is bonus_paise() (Rs 50, an apology) rather than the price. So the
        # late case asks the customer to write to us, which is what we actually do.
        Section("Your wallet", (
            ["Your wallet is a closed prepaid balance: it can be spent on {site_name} and nowhere "
             "else. It is not a payment instrument, and it cannot be withdrawn as cash, transferred "
             "to another person or account, or moved to a bank or UPI address.",
             "The balance does not expire and does not earn interest. Money you add stays on your "
             "account until you spend it.",
             "A GST invoice is issued when the balance BUYS something, not when you add money. "
             "Adding money is not itself a purchase of anything, so there is nothing to invoice yet; "
             "the invoice for a report is issued when the report is bought, whether you paid for it "
             "from your wallet, from your card, or partly from each.",
             "If you add money by mistake, write to {support_email} within 7 days and we will refund "
             "it to the payment method you used, provided none of it has been spent.",
             "If you have paid for a report and we cannot deliver it, the full amount you paid - "
             "including tax - is credited to your wallet automatically, and we e-mail you to say so. "
             "You do not have to ask, and you do not have to notice. If you would rather have that "
             "money back on the card or UPI you paid with, reply to that e-mail and we will arrange it.",
             "If a report arrives later than the time we promised you, write to {support_email} and "
             "we will put it right: a credit to your wallet or a refund to your original payment "
             "method, whichever you prefer.",
             "If a balance is ever wrong, we may correct it. Every correction is made as a recorded "
             "entry in your wallet's history, with the reason and who made it, so a correction is "
             "always visible to you rather than a silent change to a number."],
        ), anchor="wallet"),
        Section("Acceptable use", (
            ["Do not misuse the site: no automated scraping or bulk requests, no attempts to bypass payment, quotas or "
             "security, no unlawful, abusive or harmful content in the consultation.",
             "Enter birth details of other people only with their knowledge.",
             "We may limit or suspend access that harms the service or other users."],
        )),
        Section("Intellectual property", (
            "The site, its texts, design and software belong to {legal_entity} or its licensors. Astronomical calculations "
            "use the Swiss Ephemeris by Astrodienst AG under its licence terms.",
        )),
        Section("Liability", (
            "The service is provided as is. To the extent the law allows, {legal_entity} is not liable for indirect or "
            "consequential loss, and its total liability for a paid product is limited to the amount you paid for it.",
        )),
        Section("Changes, governing law and contact", (
            "We may update these terms; the date above shows the latest version. These terms are governed by the laws of "
            "India, and the courts at {jurisdiction} have jurisdiction. Contact: {legal_entity}, "
            "{contact_details}.",
        )),
    ),
)

REFUND = PolicyPage(
    slug="refund-policy", nav_label="Refund & Cancellation", title="Refund and Cancellation Policy",
    meta_description="Refund and cancellation policy for digital reports and consultation packs: full refund when a paid "
                     "purchase cannot be delivered, how to ask, and how long refunds take.",
    h1="Refund and cancellation policy",
    intro="Our paid products are digital and are delivered immediately, so this policy is simple. "
          "Last updated: {policies_updated}.",
    sections=(
        Section("When we refund", (
            ["We could not deliver what you paid for: if your report cannot be generated within 24 hours of payment, or "
             "your consultation questions were not added, we refund the full amount. For a consultation purchase whose "
             "questions were added but whose included Kundali report could not be generated, we refund the price of the "
             "report.",
             "You were charged more than once for the same order.",
             "The report has a clear technical fault (for example it is for different birth details than you entered, is "
             "unreadable, or is in the wrong language) and we cannot correct it within 3 working days of your message."],
        )),
        Section("When we do not refund", (
            ["A report that has been delivered correctly, or consultation questions that have been used. As with other "
             "digital content, a delivered report cannot be returned.",
             "Disagreement with an astrological interpretation. Astrology is a faith-based practice and we do not promise "
             "outcomes.",
             "Wrong birth details entered by the customer. Write to us within 7 days and we will regenerate the report "
             "once with the corrected details at no charge."],
        )),
        Section("Cancellation", (
            "An order can be cancelled any time before payment simply by closing the payment window - nothing is charged. "
            "After payment, delivery starts at once, so an order cannot be cancelled; the refund rules above apply. There "
            "are no subscriptions and no recurring charges.",
        )),
        Section("How to ask and how long it takes", (
            "Write to {support_email} within 7 days of payment with your order reference (it starts with order_). We reply "
            "within 2 working days. Approved refunds are made to the original payment method through Razorpay and "
            "normally reach your account within 5 to 7 working days, depending on your bank.",
            "If money was deducted but the payment failed or the page showed an error, your bank or Razorpay usually "
            "reverses it automatically within 5 to 7 working days; write to us if it does not.",
        )),
        Section("Shipping", (
            "All products are digital and delivered online. Nothing is shipped physically.",
        )),
    ),
)

DISCLAIMER_PAGE = PolicyPage(
    slug="disclaimer", nav_label="Disclaimer", title="Disclaimer",
    meta_description="Astrology is a traditional faith-based practice. Content on this site is for guidance and "
                     "reflection only and is not medical, legal or financial advice.",
    h1="Disclaimer",
    intro="Please read this before relying on anything you find on {site_name}.",
    sections=(
        Section("A faith-based practice", (
            "Jyotish (Vedic astrology) is a traditional, faith-based practice. Its statements cannot be verified "
            "scientifically. Charts, rashifal readings, reports and consultation answers on this site are offered for "
            "reflection, cultural interest and guidance only. They are not predictions of certain events and come with "
            "no guarantee of any outcome.",
        )),
        Section("Not professional advice", (
            "Nothing on this site is medical, psychological, legal, financial or investment advice. Do not start, stop or "
            "delay medical treatment, make investments, sign contracts or take legal steps because of astrological "
            "content. For such matters please consult a qualified professional.",
        )),
        Section("What we deliberately do not do", (
            ["We never predict death, lifespan, serious illness, accidents or similar events.",
             "We never tell anyone to marry or not to marry a particular person; guna milan is one traditional input.",
             "We do not sell gemstones, yantras, pujas or paid rituals, and we earn nothing from any recommendation. "
             "A detailed report names the stone the classical rule points to for that chart, as tradition's "
             "suggestion and entirely optional, with no weight, price, seller or promised result attached.",
             "Remedies we suggest are free or nearly free: mantras, charity, service, simple habits."],
        )),
        Section("Calculations and AI", (
            "Planetary positions and dates are calculated with the Swiss Ephemeris (sidereal zodiac, Lahiri ayanamsa, "
            "whole-sign houses) and depend on the birth details entered. Interpretations in paid reports, the consultation "
            "and rashifal pages are written by an AI model from those calculations and checked automatically; they can "
            "still contain errors. You remain responsible for your own decisions.",
        )),
    ),
)


# Razorpay refused international payments on 2026-09-29 for missing "Pricing of services" and a shipping /
# delivery policy. Both are their published requirements for an activated account, and neither existed: the
# prices were on the product pages but never on one page a reviewer could open, and nothing anywhere said
# what "delivery" means for a product that is never shipped. The refusal is the reason these exist.
PRICING = PolicyPage(
    updated="29 September 2026",
    slug="pricing", nav_label="Pricing", title="Pricing - all products and what each one costs",
    meta_description="What every {site_name} report and consultation costs, GST inclusive, what you get, and how "
                     "quickly it arrives. No subscriptions and no recurring charges.",
    h1="Pricing",
    intro="Every price below is in Indian rupees and INCLUDES 18% GST - the price you see is the total you pay. "
          "There are no subscriptions, no recurring charges and nothing is stored for a future payment. "
          "Last updated: {policies_updated}.",
    sections=(
        Section("What each product costs", (
            "{price_table}",
            # The trust rule (tests/test_trust_copy.py): a section that names AI names the Swiss Ephemeris in
            # the same breath. The price table names the AI consultation, so the promise belongs here too.
            "Every chart behind these products is calculated with the Swiss Ephemeris. Where a product is "
            "AI-written, the AI only explains those calculations - it never works out a position or a date.",
            "A GST tax invoice is generated for every paid order and can be downloaded from your order page.",
        )),
        Section("How quickly you get it", (
            ["The free birth chart, matching and panchang tools: immediately, on the page.",
             "Rashifal (daily, weekly, monthly, 6-month, yearly): immediately, on the page. Free.",
             "The simple Kundali report and the guides: usually 1-3 minutes after payment.",
             "The detailed Kundali book: usually 5-10 minutes after payment, because it is far longer.",
             "Consultation questions: available immediately after payment; the report included with a "
             "consultation follows on the same timing as above."],
            "Delivery is to the page you paid on and to the permanent order link we e-mail you. See the "
            "delivery policy for what that means in full.",
        )),
        Section("Refunds", (
            "If we cannot deliver what you paid for, you get a full refund. The circumstances, how to ask and "
            "how long it takes are set out in the refund and cancellation policy.",
        )),
        Section("Questions about a price", (
            "Write to {support_email} with your order reference and we will answer.",
            "The seller is {legal_entity}, {contact_details}.",
        )),
    ),
)

DELIVERY = PolicyPage(
    updated="29 September 2026",
    slug="delivery-policy", nav_label="Shipping & Delivery", title="Shipping and Delivery Policy",
    meta_description="How {site_name} delivers: everything is digital, delivered on the page and by e-mail to a "
                     "permanent order link. Nothing is physically shipped.",
    h1="Shipping and delivery policy",
    intro="{site_name} sells digital products only. NOTHING IS PHYSICALLY SHIPPED, no courier is used and no "
          "delivery address is collected. Last updated: {policies_updated}.",
    sections=(
        Section("What delivery means here", (
            "Every product is a PDF report or a set of consultation questions, generated after payment and "
            "delivered in two ways at once:",
            ["On the page you paid on, which updates by itself when the report is ready.",
             "By e-mail, as a permanent link to your order page, from which the PDF can be downloaded at any "
             "time. That link keeps working and does not require an account or a password."],
        )),
        Section("How long it takes", (
            ["The simple Kundali report and the guides: usually 1-3 minutes.",
             "The detailed Kundali book: usually 5-10 minutes, because it is much longer.",
             "Consultation questions: immediately."],
            "If a report has not arrived within 24 hours of payment, it has failed and you are entitled to a "
            "full refund - see the refund and cancellation policy.",
        )),
        Section("Delivery charges", (
            "There are none. The price shown at checkout is the whole amount, and it includes GST.",
        )),
        Section("If you do not receive it", (
            "Check the spam folder for the order e-mail first, then write to {support_email} with the e-mail "
            "address you used. The order page link works without logging in, so we can always send it again.",
            "The seller is {legal_entity}, {contact_details}.",
        )),
    ),
)

POLICY_PAGES: dict[str, PolicyPage] = {p.slug: p for p in (ABOUT, CONTACT, PRICING, DELIVERY, PRIVACY, TERMS, REFUND, DISCLAIMER_PAGE)}
