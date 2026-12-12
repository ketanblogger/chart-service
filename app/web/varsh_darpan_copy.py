"""Copy for the Varshphal 2027 sales page, in the three trees.

RENAMED BY (55)-(57), which also drew the line this file sits on: everything here is read by a
customer or by Google, so all of it moved. The book did not - its cover, headers, chapter text
and prompts still say "Varsh Darpan 2027", on purpose, so that nothing already generated has to
be thrown away. Hindi takes वर्षफल and Marathi वर्षफळ, with ळ, which (53) was explicit about.

WHAT THIS PRODUCT IS, so the copy cannot drift from it. One year, read from one birth chart, written
as a book: six chapters, the middle one cut into the windows the sky actually makes - ten to twelve of
them depending on the chart, each with its own dates. Rs 299 until 31 January 2027, Rs 799 after.
Delivered as a PDF by e-mail and on the order page.

EVERY CLAIM BELOW WAS CHECKED AGAINST A REAL GENERATED BOOK, not against what would sell well:

  * the windows come from the engine, dated, and every one of them is written - a validator counts the
    subsections against the windows and fails the report if one is missing, which is a rule that exists
    because a real generation dropped two.
  * every date in the book is checked against the computed data before it is sent. A date the engine
    did not produce forces a rewrite.
  * the mahadasha and antardasha running through 2027, the transits of Shani, Guru and Rahu-Ketu read
    from the natal Moon and lagna, the sade sati or dhaiya phase - all computed, none of it written by
    the model.
  * at least five remedies, each with what, why and how.

WHAT IT MAY NOT SAY. That it predicts events (it reads periods and says what they ask of you). That it
is 2,000 words of anything in particular - the length varies with the chart. That there is a cover
photograph, until there is one. And nothing at all for a reader with no birth time: the lagna, the
houses and every dasha date need the hour, so that reader is sent to the chart that works without one.

THE PRICE IS NEVER TYPED HERE. `{price}` and `{list_price}` are filled from the catalogue, which is
what the till charges. The holding page this replaces had two hardcoded constants and a tripwire whose
whole job was to force this on the day the catalogue learned the number.
"""
from __future__ import annotations

#: The six chapters, in the order they are printed. Read from app.ai.products at page build time
#: rather than copied, so a chapter renamed in the product cannot leave a stale list on the page.
CHAPTER_KEYS = ("the_year_in_one_look", "through_the_year", "work_and_money",
                "people_and_home", "health_and_energy", "dates_to_keep")

COPY: dict[str, dict] = {
    "en": {
        "title": "Varshphal 2027 - Detailed Yearly Report From Your Own Kundli",
        "meta": ("Your 2027 read from your birth chart, not your sun sign: {windows} dated windows, "
                 "dasha periods, Shani and Guru over your own Moon. Rs {price} PDF by e-mail."),
        "h1": "Varshphal 2027",
        "tagline": "Your 2027, window by window, from your own birth chart",
        "lede": ("Every 2027 forecast you have read was written for a twelfth of the country. This one "
                 "is cast from your birth date, your birth time and your birthplace, and it is built "
                 "around the one thing a year reading should give you and almost never does: dates."),
        "buy_heading": "Varshphal 2027",
        "buy_price": "Rs {price}",
        "buy_was": "Rs {list_price}",
        "buy_offer": "New Year price, until 31 January 2027",
        "buy_what": "A {pages}-page PDF, by e-mail and on your order page. Written once, yours to keep.",
        "buy_cta": "Cast your free chart, then add Varshphal",
        "buy_why_chart": ("The book is written FROM a chart, so the chart comes first. Casting it is "
                          "free, takes a minute, and you will see your lagna, your grahas and your "
                          "dasha dates before you decide to buy anything at all."),
        "buy_needs": "You will need your birth date, your birth time and your birthplace.",
        "no_time_heading": "If you do not know your birth time",
        "no_time": ("Then this book cannot honestly be written for you, and we would rather say so "
                    "than sell you one. The lagna, all twelve houses and every dasha date are decided "
                    "by the hour. The free chart form has a \"not sure\" option that narrows a window "
                    "from what you do know, and there is a reading that works from the date alone."),

        "inside_heading": "What is inside",
        "inside_lede": ("Six chapters. The second is the one people buy the book for, and it is the "
                        "reason this is not a twelve-month almanac."),
        "chapters": {
            "the_year_in_one_look": (
                "The year in one look",
                "Which mahadasha and antardasha run through 2027, which houses the year lights up, and "
                "the two or three stretches that matter most - named by their dates, not by \"early in "
                "the year\"."),
            "through_the_year": (
                "Through the year, window by window",
                "Not twelve months. The year is cut where the sky cuts it - a graha changing sign, a "
                "retrograde turning direct, an antardasha ending - which for most charts makes ten to "
                "twelve windows of uneven length. Each one is headed with its own dates, and each one "
                "says which graha is moving, which house it lights from your lagna and from your Moon, "
                "which antardasha is running underneath it, and what the stretch is actually good for."),
            "work_and_money": (
                "Work and money",
                "The second, sixth, tenth and eleventh houses through the year's transits: what the "
                "year supports, what it will resist however hard you push, and when each is true."),
            "people_and_home": (
                "People and home",
                "The fourth and seventh houses, Shukra and Guru through them, and the stretches that "
                "are good for a decision about a person rather than about a job."),
            "health_and_energy": (
                "Health and energy",
                "Read as routine and stamina, never as diagnosis - the sixth house, the Moon, and the "
                "weeks the year asks you to rest rather than start."),
            "dates_to_keep": (
                "Dates to keep",
                "A short table of the dates in 2027 worth writing down: the window, what happens in the "
                "sky, and what it is good for. Every date in it is computed, never chosen for effect."),
        },

        "windows_heading": "Why windows, not months",
        "windows_body": (
            "A month is a human invention and the sky does not observe it. Guru changes sign once or "
            "twice a year; Shani turns retrograde and then direct; your antardasha ends on a date that "
            "has nothing to do with the first of anything. Cut the year at those moments instead and "
            "you get uneven stretches - this chart has {windows} of them in 2027 - each of which is "
            "ACTUALLY one thing from beginning to end. That is a reading you can plan against. "
            "\"March will be good for you\" is not."),

        "made_heading": "How it is made",
        "made_points": (
            "Your chart is computed with the Swiss Ephemeris, sidereal, Lahiri ayanamsa - the same "
            "engine behind the free kundli on this site.",
            "The windows, the dasha dates, the transits, the sade sati phase and the remedies' timing "
            "are all computed. Nothing on that list is written by a language model.",
            "The prose is written by a model that is given ONLY your computed chart and is forbidden to "
            "calculate anything itself.",
            "Then every date, sign and house claim in the finished text is checked back against the "
            "computed data. A date the engine never produced forces a rewrite, and a book missing one "
            "of its windows is refused rather than sent.",
            "You get the PDF by e-mail and on your order page, usually within {ready} minutes.",
        ),

        "honest_heading": "What this is not",
        "honest_points": (
            "It is not a prediction of events. It reads the periods your chart is in and says what each "
            "asks of you, with dates.",
            "It is not a sun-sign forecast. If two people born on the same day in different towns got "
            "the same book, we would have sold you a newspaper column.",
            "It is not medical, legal or financial advice, and it does not name a death, a disease or a "
            "disaster. The generator refuses that language outright.",
            "It is not a subscription. One book, one payment, no renewal.",
        ),

        "faq_heading": "Questions people actually ask",
        "faqs": (
            ("Is this the same as the 2027 chapter in your detailed report?",
             "No. The detailed Rs 299 reading covers your whole life and gives 2027 one dated chapter "
             "inside a twenty-year timeline. This is a book about 2027 alone: the same engine, far more "
             "of the year, window by window, plus the chapters on work, people, health and the dates "
             "table. If you want the life reading, buy that one. If you want the year, buy this."),
            ("How long is it?",
             "It varies with the chart, because the number of windows does. Expect {pages} pages."),
            ("What do you need from me?",
             "Your birth date, your birth time and your birthplace - the same three things the free "
             "chart needs. No name, no phone number, and an e-mail address only so the book can reach "
             "you."),
            ("I only know roughly when I was born.",
             "Then narrow it with the \"not sure about the time\" option on the free chart form, which "
             "works out what the hour could and could not have been from what you do know. If it cannot "
             "be narrowed to one lagna, do not buy this book - the houses would be guesses."),
            ("Can I buy it for someone else?",
             "Yes. Cast their chart with their details and buy from that result. The book is about the "
             "chart, not about the card that paid for it."),
            ("Is it in Hindi and Marathi?",
             "Yes, and it is written in the language, not translated into it. You choose before paying "
             "and the whole book - headings, dates, remedies - comes in that language."),
            ("Does the price really go back to Rs {list_price}?",
             "Yes, on 1 February 2027, and the page will say so before it happens. An annual reading "
             "sold in March is most of a year late, which is why it is cheap now and not then."),
            ("What if 2027 has already started by the time I buy?",
             "The book still covers the whole calendar year, from 1 January. The windows do not move to "
             "suit the day you ordered - that would mean two buyers getting different years under the "
             "same cover."),
            ("What if the report is wrong about my chart?",
             "Then something has gone wrong and we want to know. Write to us from the support page with "
             "your order id. If the chart is wrong because the details were entered wrong, you can "
             "correct them yourself from your order page and the book is rewritten free."),
            ("Will I be asked to buy anything else?",
             "No. There is no upsell inside the book and no mailing list."),
        ),

        "dasha_heading": "The period underneath the year",
        "dasha_body": (
            "Transits are the weather; the Vimshottari dasha is the climate. A year inside a Guru "
            "mahadasha and a year inside a Shani mahadasha can carry the same transits and mean "
            "different things, which is why a forecast that ignores your dasha is reading half the "
            "chart. Varshphal names the mahadasha and the antardasha running through 2027 with "
            "their exact start and end dates, says which of them changes during the year and on what "
            "date, and reads each window against the antardasha it falls inside. Where a dasha lord "
            "also happens to be transiting your lagna or your Moon, the book says so, because that is "
            "the kind of agreement between two parts of a chart that is worth planning around."),

        "sample_heading": "What one window actually looks like",
        "sample_note": ("Taken from a real generated book for one of the charts this site is tested "
                        "against. It is not named, and it is not anybody's customer order."),
        "sample_window_heading": "3 - 31 Mar 2027",
        "sample_window_body": (
            "Budha turns direct in Makara on 3 March 2027, your 7th house and 3rd from your Moon sign, "
            "so correspondence and dealings with others begin to flow again. Mangal enters Karka on 10 "
            "March 2027, your 1st house and 9th from your Moon sign, and Surya enters Meena on 15 March "
            "2027, your 9th house and 5th from your Moon sign. Energy rises and so can impatience. Use "
            "it for practical work and for visits connected to faith or elders, and keep your temper in "
            "check in conversation."),
        "sample_reading": ("Four things are worth noticing in that paragraph. Every date is a real "
                           "transit date, not a rounded \"mid-March\". Every house is counted twice - "
                           "from the lagna and from the Moon - because the two answer different "
                           "questions and most writing silently picks one. The window is headed by what "
                           "the sky did, which is why it runs from the 3rd and not from the 1st. And it "
                           "ends by telling you what to do with the stretch, which is the only reason "
                           "any of the rest is worth printing."),

        "who_heading": "Who this is for",
        "who_for": (
            "Somebody who plans - who would move a decision by three weeks if three weeks mattered, and "
            "wants to know whether it does.",
            "Somebody who already knows their chart a little and is tired of forecasts written for a "
            "twelfth of the population.",
            "Somebody making one specific 2027 decision - a job, a house, a marriage - who wants the "
            "year's own shape before fixing a date.",
        ),
        "who_not_for": (
            "Somebody who wants to be told that 2027 will be wonderful. It will be a year, with "
            "stretches of both, and the book says which are which.",
            "Somebody without a birth time, for the reason given above.",
            "Somebody who wants a yes or no answer to one question today. That is a consultation, and "
            "it costs less.",
        ),

        "remedies_heading": "About the remedies",
        "remedies_body": (
            "There are at least five, and each one says what it is, why it is being suggested for this "
            "chart, and how to do it - including how often and for how long. None of them requires "
            "buying anything from us, because we do not sell stones, yantras or pujas, and a remedy "
            "section that happens to recommend the shop it is printed in is advertising wearing a "
            "dhoti. Where a gemstone is genuinely indicated by the chart it is named with its graha and "
            "its reason, and you can take that to any jeweller you trust."),

        "why_now_heading": "Why it is Rs {price} now and Rs {list_price} later",
        "why_now_body": (
            "An annual reading has a season. Bought in December or January it covers a year you have "
            "not spent yet; bought in June it is a report on half a year you already lived through. The "
            "New Year price runs until 31 January 2027 and then the list price applies, because after "
            "that the book is honestly worth less to the person buying it. This is not a countdown "
            "timer that resets when you reload the page - the date is fixed and it is printed above."),

        "languages_heading": "English, Hindi or Marathi",
        "languages_body": (
            "You choose before paying, and the book is WRITTEN in that language rather than translated "
            "into it - the headings, the dates, the graha names and the remedies all come in the one you "
            "picked. The Hindi and Marathi books use the Devanagari names a reader expects, and the "
            "dates are printed in a form that reads cleanly in each."),

        'shani_heading': 'Shani, sade sati and dhaiya',
        'shani_body': "This is the first thing many readers want to know and the thing most forecasts handle worst. Whether sade sati or a dhaiya is running for you in 2027 depends on where Shani is relative to YOUR Moon sign, not on your sun sign, and it comes with a phase - rising, peak, or setting - that changes what the period asks for. The book computes it: whether it applies, which phase, the dates it moves between phases inside 2027, and the stretches where Shani's transit meets a Shani antardasha and the two agree. If none of it applies to your chart, the book says that plainly in one line instead of inventing a worry to sell you a remedy for.",
        'after_heading': 'What happens after you pay',
        'after_body': 'You are shown an order page immediately, with your own link to it sent by e-mail so you can close the tab. The book is written there - usually within {ready} minutes, and the page tells you if it is busier than that - and when it is ready the PDF is on that page to download and attached to a second e-mail. The link does not expire. If anything fails on our side, the amount comes back to your RashiKundli wallet automatically, in full, and we write to tell you; you can ask for it back on your card instead and we will do that. If the details were entered wrong, you correct them on that same order page and the book is written again at no charge.',
        'print_heading': 'The book itself',
        'print_body': 'It is typeset as a small book, A5, with a contents page whose page numbers are checked against where the headings actually landed - so the contents cannot drift from the book. The Devanagari is shaped with embedded fonts rather than left to whatever your reader happens to have, and the build refuses to ship a PDF that fell back to a substitute font for a single glyph, because a missing matra is the difference between a word and a mistake. It prints cleanly on A5 or two-up on A4 if you want it on paper.',
        'buy_soon': 'On sale from 10 December 2026. Cast your chart now and it will be waiting for you.',
        'sample_captions': {'contents': 'The contents page of a real 20-page book.', 'through-the-year': 'Through the Year: every window dated, with the houses it lights.', 'dates-to-keep': "Dates to Keep: the year's moments as a table you can mark a diary from."},
        'sample_pages_note': 'Real pages from a real book, rendered for a sample chart. Your own will follow the same shape with your own dates in it.',
        "footer_cta": "Cast your free chart",
        "footer_note": ("The chart is free and so is reading it. The book is for when you want the year "
                        "written out."),
    },
    "hi": {'title': 'वर्षफल 2027 - आपकी कुंडली से बना 2027 का राशिफल',
 'meta': '2027 आपकी जन्मकुंडली से, सूर्य राशि से नहीं: {windows} दिनांकित अवधियाँ, दशा, आपके चंद्र पर '
         'शनि और गुरु का गोचर। {price} रुपये, PDF ईमेल पर।',
 'h1': 'वर्षफल 2027 - आपकी कुंडली से',
 'tagline': 'आपका 2027, अवधि दर अवधि, आपकी ही जन्मकुंडली से',
 'lede': '2027 का जो राशिफल आपने अब तक पढ़ा है, वह देश के बारहवें हिस्से के लिए लिखा गया था। यह किताब '
         'आपकी जन्मतिथि, जन्मसमय और जन्मस्थान से बनती है, और उसी एक चीज़ पर टिकी है जो वार्षिक राशिफल '
         'को देनी चाहिए और लगभग कभी नहीं देता - तारीखें।',
 'buy_heading': 'वर्षफल 2027',
 'buy_price': '{price} रुपये',
 'buy_was': '{list_price} रुपये',
 'buy_offer': 'नववर्ष मूल्य, 31 जनवरी 2027 तक',
 'buy_what': '{pages} पृष्ठ की PDF, ईमेल पर और आपके ऑर्डर पेज पर। एक बार लिखी जाती है, हमेशा आपकी।',
 'buy_cta': 'पहले मुफ़्त कुंडली बनाइए, फिर वर्षफल जोड़िए',
 'buy_why_chart': 'किताब कुंडली से लिखी जाती है, इसलिए कुंडली पहले। उसे बनाना मुफ़्त है, एक मिनट लगता '
                  'है, और कुछ भी ख़रीदने का फ़ैसला करने से पहले आप अपना लग्न, अपने ग्रह और अपनी दशा की '
                  'तारीखें देख लेंगे।',
 'buy_needs': 'आपको जन्मतिथि, जन्मसमय और जन्मस्थान चाहिए होंगे।',
 'no_time_heading': 'अगर जन्मसमय मालूम नहीं है',
 'no_time': 'तो यह किताब आपके लिए ईमानदारी से नहीं लिखी जा सकती, और हम यह कहना बेचने से बेहतर समझते '
            'हैं। लग्न, बारहों भाव और दशा की हर तारीख घंटे से तय होती है। मुफ़्त कुंडली फ़ॉर्म में '
            '“समय निश्चित नहीं” विकल्प है, जो आप जो जानते हैं उससे समय की सीमा निकाल देता है - और एक '
            'पाठ ऐसा भी है जो सिर्फ़ तारीख से बनता है।',
 'inside_heading': 'किताब में क्या है',
 'inside_lede': 'छह अध्याय। दूसरा वही है जिसके लिए लोग किताब ख़रीदते हैं, और वही कारण है कि यह बारह '
                'महीनों की पंचांग-सूची नहीं है।',
 'chapters': {'the_year_in_one_look': ('एक नज़र में पूरा साल',
                                       '2027 में कौन सी महादशा और अंतर्दशा चलती है, साल किन भावों को '
                                       'जगाता है, और वे दो-तीन अवधियाँ कौन सी हैं जो सबसे ज़्यादा '
                                       'मायने रखती हैं - तारीखों के साथ, “साल की शुरुआत में” जैसी बात '
                                       'से नहीं।'),
              'through_the_year': ('साल भर, अवधि दर अवधि',
                                   'बारह महीने नहीं। साल वहाँ कटता है जहाँ आकाश उसे काटता है - कोई '
                                   'ग्रह राशि बदलता है, कोई वक्री ग्रह मार्गी होता है, कोई अंतर्दशा '
                                   'ख़त्म होती है - और इससे अधिकांश कुंडलियों में दस से बारह असमान '
                                   'अवधियाँ बनती हैं। हर एक पर उसकी अपनी तारीखें लिखी होती हैं, और हर '
                                   'एक बताती है कि कौन सा ग्रह चल रहा है, वह आपके लग्न से और आपके '
                                   'चंद्र से कौन सा भाव जगाता है, उसके नीचे कौन सी अंतर्दशा चल रही है, '
                                   'और वह अवधि असल में किस काम के लिए अच्छी है।'),
              'work_and_money': ('काम और पैसा',
                                 'साल के गोचर में दूसरा, छठा, दसवाँ और ग्यारहवाँ भाव: साल किसका साथ '
                                 'देता है, किसमें आप कितना भी ज़ोर लगाएँ अड़चन रहेगी, और ये दोनों कब '
                                 'सच हैं।'),
              'people_and_home': ('लोग और घर',
                                  'चौथा और सातवाँ भाव, उनमें से शुक्र और गुरु का गुज़रना, और वे '
                                  'अवधियाँ जो नौकरी के बजाय किसी व्यक्ति से जुड़े फ़ैसले के लिए अच्छी '
                                  'हैं।'),
              'health_and_energy': ('सेहत और ऊर्जा',
                                    'दिनचर्या और दमख़म की तरह पढ़ा गया, निदान की तरह कभी नहीं - छठा '
                                    'भाव, चंद्र, और वे हफ़्ते जब साल कुछ शुरू करने के बजाय आराम माँगता '
                                    'है।'),
              'dates_to_keep': ('लिख लेने लायक़ तारीखें',
                                '2027 की उन कुछ तारीखों की छोटी तालिका जो लिख लेने लायक़ हैं: अवधि, '
                                'आकाश में क्या होता है, और वह किस काम के लिए अच्छी है। इसमें हर तारीख '
                                'गणना से आती है, असर के लिए चुनी नहीं जाती।')},
 'windows_heading': 'महीने क्यों नहीं, अवधियाँ क्यों',
 'windows_body': 'महीना आदमी की बनाई चीज़ है और आकाश उसे नहीं मानता। गुरु साल में एक-दो बार राशि बदलता '
                 'है; शनि वक्री होकर फिर मार्गी होता है; आपकी अंतर्दशा जिस तारीख़ को ख़त्म होती है '
                 'उसका किसी पहली तारीख़ से कोई लेना-देना नहीं। साल को उन क्षणों पर काटिए तो असमान '
                 'अवधियाँ बनती हैं - इस कुंडली में 2027 में {windows} - और उनमें से हर एक शुरू से '
                 'आख़िर तक असल में एक ही चीज़ होती है। ऐसे पाठ पर योजना बन सकती है। “मार्च आपके लिए '
                 'अच्छा रहेगा” पर नहीं।',
 'dasha_heading': 'साल के नीचे चलती अवधि',
 'dasha_body': 'गोचर मौसम है; विंशोत्तरी दशा जलवायु। गुरु की महादशा का एक साल और शनि की महादशा का एक '
               'साल वही गोचर लेकर आ सकते हैं और मतलब अलग होगा - इसीलिए जो राशिफल आपकी दशा को छोड़ देता '
               'है वह आधी कुंडली पढ़ रहा है। वर्षफल 2027 में चलने वाली महादशा और अंतर्दशा को उनकी '
               'ठीक शुरू और ख़त्म होने की तारीखों के साथ बताता है, कहता है कि इनमें से कौन सी साल के '
               'बीच बदलती है और किस तारीख़ को, और हर अवधि को उसी अंतर्दशा के साथ पढ़ता है जिसके भीतर '
               'वह पड़ती है। जहाँ दशा का स्वामी आपके लग्न या आपके चंद्र पर भी गोचर कर रहा हो, किताब यह '
               'बता देती है, क्योंकि कुंडली के दो हिस्सों का ऐसा मेल ही योजना बनाने लायक़ होता है।',
 'sample_heading': 'एक अवधि असल में कैसी दिखती है',
 'sample_note': 'यह उस असली किताब से लिया गया है जो इस साइट की जाँच के लिए इस्तेमाल होने वाली एक '
                'कुंडली पर बनी थी। नाम नहीं दिया गया है, और यह किसी ग्राहक का ऑर्डर नहीं है।',
 'sample_window_heading': '3 - 31 मार्च 2027',
 'sample_window_body': 'बुध 3 मार्च 2027 को मकर में मार्गी होता है - आपके लग्न से सातवाँ भाव और आपके '
                       'चंद्र से तीसरा - इसलिए चिट्ठी-पत्री और दूसरों से लेन-देन फिर चलने लगता है। '
                       'मंगल 10 मार्च 2027 को कर्क में आता है, आपके लग्न से पहला भाव, और सूर्य 15 '
                       'मार्च 2027 को मीन में आता है, आपके लग्न से नवाँ। ऊर्जा बढ़ती है और अधीरता भी। '
                       'इसे व्यावहारिक काम में और श्रद्धा या बड़े-बुज़ुर्गों से जुड़ी यात्रा में '
                       'लगाइए, और बातचीत में ग़ुस्से पर क़ाबू रखिए।',
 'sample_reading': 'उस पैराग्राफ़ में चार बातें ध्यान देने लायक़ हैं। हर तारीख़ असली गोचर की तारीख़ '
                   'है, “मार्च के मध्य” जैसी गोल बात नहीं। हर भाव दो बार गिना गया है - लग्न से और '
                   'चंद्र से - क्योंकि दोनों अलग सवालों का जवाब देते हैं और ज़्यादातर लेखन चुपचाप एक '
                   'चुन लेता है। अवधि का शीर्षक वही है जो आकाश ने किया, इसीलिए वह 3 तारीख़ से चलती है, '
                   'पहली से नहीं। और अंत में वह बताती है कि इस अवधि का क्या करना है - बाक़ी सब छापने '
                   'लायक़ इसीलिए है।',
 'who_heading': 'यह किताब किसके लिए है',
 'who_for': ('उस व्यक्ति के लिए जो योजना बनाता है - जो तीन हफ़्ते से फ़ैसला टाल देगा अगर तीन हफ़्ते '
             'मायने रखते हों, और जानना चाहता है कि रखते हैं या नहीं।',
             'उसके लिए जो अपनी कुंडली थोड़ी-बहुत जानता है और देश के बारहवें हिस्से के लिए लिखे राशिफल '
             'से थक चुका है।',
             'उसके लिए जो 2027 में कोई एक ख़ास फ़ैसला कर रहा है - नौकरी, घर, विवाह - और तारीख़ तय करने '
             'से पहले साल का ढाँचा देखना चाहता है।'),
 'who_not_for': ('उसके लिए नहीं जो यह सुनना चाहता है कि 2027 शानदार रहेगा। वह एक साल रहेगा, जिसमें '
                 'दोनों तरह की अवधियाँ होंगी, और किताब बताती है कौन सी कौन सी है।',
                 'जन्मसमय के बिना नहीं, ऊपर दिए कारण से।',
                 'उसके लिए नहीं जो आज किसी एक सवाल का हाँ-या-ना चाहता है। वह परामर्श है, और वह सस्ता '
                 'पड़ता है।'),
 'remedies_heading': 'उपायों के बारे में',
 'remedies_body': 'कम से कम पाँच होते हैं, और हर एक बताता है कि वह क्या है, इस कुंडली के लिए क्यों '
                  'सुझाया गया है, और कैसे करना है - कितनी बार और कितने समय तक, यह भी। इनमें से किसी '
                  'में हमसे कुछ ख़रीदना शामिल नहीं है, क्योंकि हम रत्न, यंत्र या पूजा नहीं बेचते - और '
                  'वह उपाय-अध्याय जो उसी दुकान की सिफ़ारिश करे जिसमें वह छपा है, धोती पहना विज्ञापन '
                  'है। जहाँ कुंडली से रत्न सचमुच निकलता है, वहाँ उसका ग्रह और कारण लिखा होता है, और '
                  'उसे आप किसी भी भरोसेमंद जौहरी के पास ले जा सकते हैं।',
 'why_now_heading': 'अभी {price} रुपये और बाद में {list_price} रुपये क्यों',
 'why_now_body': 'वार्षिक पाठ का अपना मौसम होता है। दिसंबर या जनवरी में ख़रीदा जाए तो वह उस साल के '
                 'बारे में है जो आपने अभी जिया नहीं; जून में ख़रीदा जाए तो वह आधे बीते साल की रिपोर्ट '
                 'है। नववर्ष मूल्य 31 जनवरी 2027 तक है, उसके बाद सूची मूल्य लागू होता है, क्योंकि उसके '
                 'बाद किताब ख़रीदने वाले के लिए सचमुच कम क़ीमत की रह जाती है। यह वह घड़ी नहीं है जो '
                 'पेज दोबारा खोलने पर रीसेट हो जाए - तारीख़ तय है और ऊपर लिखी है।',
 'languages_heading': 'हिंदी, मराठी या अंग्रेज़ी',
 'languages_body': 'आप भुगतान से पहले चुनते हैं, और किताब उसी भाषा में लिखी जाती है - अनुवाद नहीं की '
                   'जाती। शीर्षक, तारीखें, ग्रहों के नाम और उपाय, सब उसी भाषा में आते हैं जो आपने '
                   'चुनी। हिंदी और मराठी किताबें वही देवनागरी नाम इस्तेमाल करती हैं जिनकी पाठक उम्मीद '
                   'करता है।',
 'made_heading': 'यह कैसे बनती है',
 'made_points': ('आपकी कुंडली स्विस एफ़ेमेरिस से बनती है, निरयण, लाहिड़ी अयनांश - वही इंजन जो इस साइट '
                 'की मुफ़्त कुंडली के पीछे है।',
                 'अवधियाँ, दशा की तारीखें, गोचर, साढ़ेसाती का चरण और उपायों का समय, सब गणना से आते '
                 'हैं। इस सूची में कुछ भी भाषा-मॉडल नहीं लिखता।',
                 'गद्य एक मॉडल लिखता है जिसे सिर्फ़ आपकी गणना की हुई कुंडली दी जाती है और जिसे ख़ुद '
                 'कुछ भी गणना करने की मनाही है।',
                 'फिर तैयार पाठ में हर तारीख़, राशि और भाव का दावा गणना के आँकड़ों से मिलाकर जाँचा '
                 'जाता है। जो तारीख़ इंजन ने नहीं बनाई, उस पर किताब दोबारा लिखी जाती है, और जिस किताब '
                 'में एक अवधि छूट गई हो उसे भेजने के बजाय रोक दिया जाता है।',
                 'PDF आपको ईमेल पर और आपके ऑर्डर पेज पर मिलती है, आम तौर पर {ready} मिनट में।'),
 'honest_heading': 'यह क्या नहीं है',
 'honest_points': ('यह घटनाओं की भविष्यवाणी नहीं है। यह उन अवधियों को पढ़ती है जिनमें आपकी कुंडली है '
                   'और तारीखों के साथ बताती है कि हर अवधि आपसे क्या माँगती है।',
                   'यह सूर्य-राशि का राशिफल नहीं है। अगर एक ही दिन अलग शहरों में जन्मे दो लोगों को वही '
                   'किताब मिलती, तो हमने आपको अख़बार का कॉलम बेचा होता।',
                   'यह चिकित्सा, क़ानूनी या वित्तीय सलाह नहीं है, और यह मृत्यु, बीमारी या किसी आपदा का '
                   'नाम नहीं लेती। बनाने वाला तंत्र ऐसी भाषा को सिरे से मना कर देता है।',
                   'यह सदस्यता नहीं है। एक किताब, एक भुगतान, कोई नवीनीकरण नहीं।'),
 'faq_heading': 'जो सवाल लोग असल में पूछते हैं',
 'faqs': (('क्या यह आपकी विस्तृत रिपोर्ट के 2027 वाले अध्याय जैसा ही है?',
           'नहीं। 299 रुपये की विस्तृत रिपोर्ट आपके पूरे जीवन को लेती है और बीस साल की समयरेखा के भीतर '
           '2027 को एक दिनांकित अध्याय देती है। यह किताब सिर्फ़ 2027 की है: वही इंजन, साल का कई गुना '
           'ज़्यादा हिस्सा, अवधि दर अवधि, और साथ में काम, लोग, सेहत तथा तारीखों की तालिका के अध्याय। '
           'जीवन का पाठ चाहिए तो वह लीजिए; साल चाहिए तो यह।'),
          ('यह कितनी लंबी है?',
           'कुंडली के हिसाब से बदलती है, क्योंकि अवधियों की संख्या बदलती है। {pages} पृष्ठ मान लीजिए।'),
          ('आपको मुझसे क्या चाहिए?',
           'जन्मतिथि, जन्मसमय और जन्मस्थान - वही तीन चीज़ें जो मुफ़्त कुंडली को चाहिए। नाम नहीं, फ़ोन '
           'नंबर नहीं, और ईमेल सिर्फ़ इसलिए कि किताब आप तक पहुँच सके।'),
          ('मुझे जन्मसमय लगभग ही मालूम है।',
           'तो मुफ़्त कुंडली फ़ॉर्म के “समय निश्चित नहीं” विकल्प से उसे सीमित कीजिए - वह आप जो जानते '
           'हैं उससे निकालता है कि घंटा क्या हो सकता था और क्या नहीं। अगर वह एक ही लग्न तक सीमित न हो, '
           'तो यह किताब मत ख़रीदिए: भाव अनुमान बन जाएँगे।'),
          ('क्या मैं यह किसी और के लिए ख़रीद सकता हूँ?',
           'हाँ। उनकी जानकारी से उनकी कुंडली बनाइए और उसी परिणाम से ख़रीदिए। किताब कुंडली के बारे में '
           'है, उस कार्ड के बारे में नहीं जिससे भुगतान हुआ।'),
          ('क्या यह हिंदी और मराठी में है?',
           'हाँ, और यह उस भाषा में लिखी जाती है, उसमें अनुवाद नहीं की जाती। आप भुगतान से पहले चुनते '
           'हैं और पूरी किताब - शीर्षक, तारीखें, उपाय - उसी भाषा में आती है।'),
          ('क्या दाम सचमुच {list_price} रुपये पर लौट जाएगा?',
           'हाँ, 1 फ़रवरी 2027 को, और पेज उससे पहले यह बता देगा। मार्च में बिका वार्षिक पाठ साल का '
           'बड़ा हिस्सा देर से आता है - इसीलिए अभी सस्ता है और तब नहीं।'),
          ('अगर ख़रीदते-ख़रीदते 2027 शुरू हो गया तो?',
           'किताब फिर भी 1 जनवरी से पूरे कैलेंडर साल को लेती है। अवधियाँ ऑर्डर की तारीख़ के हिसाब से '
           'नहीं खिसकतीं - वरना एक ही कवर के नीचे दो ख़रीदारों को अलग-अलग साल मिलते।'),
          ('अगर रिपोर्ट मेरी कुंडली के बारे में ग़लत हो तो?',
           'तो कुछ ग़लत हुआ है और हम जानना चाहते हैं। सहायता पेज से अपने ऑर्डर आईडी के साथ लिखिए। अगर '
           'कुंडली इसलिए ग़लत है कि जानकारी ग़लत भरी गई थी, तो आप उसे अपने ऑर्डर पेज से ख़ुद सुधार '
           'सकते हैं और किताब मुफ़्त में दोबारा लिखी जाती है।'),
          ('मुझसे कुछ और ख़रीदने को कहा जाएगा?',
           'नहीं। किताब के भीतर कोई और सामान नहीं बेचा जाता और कोई मेलिंग लिस्ट नहीं है।')),
         'shani_heading': 'शनि, साढ़ेसाती और ढैया',
        'shani_body': 'यह पहली बात है जो बहुत से पाठक जानना चाहते हैं और वही है जिसे ज़्यादातर राशिफल सबसे ख़राब ढंग से निपटाते हैं। 2027 में आपके लिए साढ़ेसाती या ढैया चल रही है या नहीं, यह इस पर निर्भर है कि शनि आपकी चंद्र राशि के सापेक्ष कहाँ है - सूर्य राशि से नहीं - और उसका एक चरण होता है, चढ़ाव, शिखर या उतार, जिससे बदल जाता है कि वह अवधि क्या माँगती है। किताब इसकी गणना करती है: लागू है या नहीं, कौन सा चरण, 2027 के भीतर चरण बदलने की तारीखें, और वे अवधियाँ जब शनि का गोचर और शनि की अंतर्दशा दोनों एक ही बात कह रहे हों। अगर आपकी कुंडली पर इनमें से कुछ भी लागू नहीं होता, तो किताब एक पंक्ति में साफ़ यह कह देती है - उपाय बेचने के लिए चिंता गढ़ने के बजाय।',
        'after_heading': 'भुगतान के बाद क्या होता है',
        'after_body': 'आपको तुरंत एक ऑर्डर पेज दिखता है, और उसका अपना लिंक ईमेल पर भी आता है, ताकि आप टैब बंद कर सकें। किताब वहीं लिखी जाती है - आम तौर पर {ready} मिनट में, और पेज बता देता है अगर उससे ज़्यादा भीड़ है - और तैयार होने पर PDF उसी पेज पर डाउनलोड के लिए रहती है और दूसरे ईमेल के साथ भी आती है। लिंक कभी समाप्त नहीं होता। अगर हमारी तरफ़ कुछ गड़बड़ होती है, तो पूरी रक़म आपके RashiKundli वॉलेट में अपने आप लौट आती है और हम आपको लिखकर बताते हैं; आप उसे कार्ड पर वापस मँगा सकते हैं और हम कर देंगे। अगर जानकारी ग़लत भरी गई थी, तो आप उसी ऑर्डर पेज से सुधार देते हैं और किताब बिना शुल्क दोबारा लिखी जाती है।',
        'print_heading': 'किताब ख़ुद',
        'print_body': 'यह एक छोटी किताब की तरह सजाई जाती है, A5, और उसकी विषय-सूची के पृष्ठ क्रमांक इस बात से मिलाकर जाँचे जाते हैं कि शीर्षक असल में किस पृष्ठ पर आया - इसलिए विषय-सूची किताब से अलग नहीं हो सकती। देवनागरी एम्बेडेड फ़ॉन्ट से बनती है, आपके रीडर के पास जो फ़ॉन्ट हो उस पर नहीं छोड़ी जाती, और अगर एक भी अक्षर के लिए कोई बदली हुई फ़ॉन्ट लग गई तो PDF भेजने से रोक दी जाती है - क्योंकि छूटी हुई मात्रा शब्द और ग़लती के बीच का फ़र्क़ है। काग़ज़ पर चाहिए तो यह A5 पर या A4 पर दो-दो पृष्ठ में साफ़ छपती है।',
        'buy_soon': '10 दिसंबर 2026 से बिक्री पर। अभी कुंडली बना लीजिए, किताब उसी के लिए तैयार मिलेगी।',
        'sample_captions': {'contents': 'एक असली 20-पेज की किताब का विषय-सूची पृष्ठ।', 'through-the-year': 'साल भर: हर खंड की तारीख़ें, और वे कौन-से भाव जगाते हैं।', 'dates-to-keep': 'रखने लायक़ तारीख़ें: साल के मोड़ एक तालिका में, डायरी में लिख लेने के लिए।'},
        'sample_pages_note': 'असली किताब के असली पृष्ठ, एक नमूना कुंडली के लिए बने। आपकी किताब इसी ढाँचे की होगी, आपकी अपनी तारीख़ों के साथ।',
'footer_cta': 'मुफ़्त कुंडली बनाइए',
 'footer_note': 'कुंडली मुफ़्त है और उसे पढ़ना भी। किताब तब के लिए है जब आप पूरा साल लिखा हुआ चाहते '
                'हैं।'},
    "mr": {'title': 'वर्षफळ 2027 - तुमच्या कुंडलीवरून 2027 चे भविष्य',
 'meta': '2027 तुमच्या जन्मकुंडलीवरून, सूर्यराशीवरून नाही: {windows} दिनांकित कालखंड, दशा, तुमच्या '
         'चंद्रावरून शनी आणि गुरूचे गोचर. {price} रुपये, PDF ईमेलवर.',
 'h1': 'वर्षफळ 2027 - तुमच्या कुंडलीवरून',
 'tagline': 'तुमचे 2027, कालखंडानुसार, तुमच्याच जन्मकुंडलीवरून',
 'lede': '2027 चे जे भविष्य तुम्ही आतापर्यंत वाचले, ते देशाच्या बाराव्या भागासाठी लिहिलेले होते. हे '
         'पुस्तक तुमची जन्मतारीख, जन्मवेळ आणि जन्मस्थानावरून तयार होते, आणि ज्या एका गोष्टीवर उभे आहे '
         'ती वार्षिक भविष्याने द्यायला हवी पण जवळजवळ कधीच देत नाही - तारखा.',
 'buy_heading': 'वर्षफळ 2027',
 'buy_price': '{price} रुपये',
 'buy_was': '{list_price} रुपये',
 'buy_offer': 'नववर्ष किंमत, 31 जानेवारी 2027 पर्यंत',
 'buy_what': '{pages} पानांची PDF, ईमेलवर आणि तुमच्या ऑर्डर पानावर. एकदा लिहिली जाते, कायम तुमची.',
 'buy_cta': 'आधी मोफत कुंडली काढा, मग वर्षफळ घ्या',
 'buy_why_chart': 'पुस्तक कुंडलीवरून लिहिले जाते, म्हणून कुंडली आधी. ती काढणे मोफत आहे, एक मिनिट '
                  'लागतो, आणि काहीही घ्यायचा निर्णय घेण्यापूर्वी तुम्ही तुमचे लग्न, तुमचे ग्रह आणि '
                  'तुमच्या दशेच्या तारखा पाहू शकता.',
 'buy_needs': 'तुम्हाला जन्मतारीख, जन्मवेळ आणि जन्मस्थान लागेल.',
 'no_time_heading': 'जन्मवेळ माहीत नसेल तर',
 'no_time': 'तर हे पुस्तक तुमच्यासाठी प्रामाणिकपणे लिहिले जाऊ शकत नाही, आणि ते सांगणे विकण्यापेक्षा '
            'बरे वाटते. लग्न, बारा स्थाने आणि दशेची प्रत्येक तारीख तासावरून ठरते. मोफत कुंडली '
            'फॉर्ममध्ये “वेळ नक्की नाही” हा पर्याय आहे, जो तुम्हाला जे माहीत आहे त्यावरून वेळेची '
            'मर्यादा काढतो - आणि एक वाचन आहे जे केवळ तारखेवरून तयार होते.',
 'inside_heading': 'पुस्तकात काय आहे',
 'inside_lede': 'सहा प्रकरणे. दुसरे तेच आहे ज्यासाठी लोक पुस्तक घेतात, आणि तेच कारण आहे की हे बारा '
                'महिन्यांची पंचांग-यादी नाही.',
 'chapters': {'the_year_in_one_look': ('एका दृष्टिक्षेपात संपूर्ण वर्ष',
                                       '2027 मध्ये कोणती महादशा आणि अंतर्दशा चालते, वर्ष कोणती स्थाने '
                                       'जागवते, आणि ते दोन-तीन कालखंड कोणते जे सर्वांत महत्त्वाचे - '
                                       'तारखांसह, “वर्षाच्या सुरुवातीला” अशा बोलण्याने नाही.'),
              'through_the_year': ('वर्षभर, कालखंडानुसार',
                                   'बारा महिने नाही. वर्ष तिथे कापले जाते जिथे आकाश ते कापते - कोणता '
                                   'ग्रह राशी बदलतो, वक्री ग्रह मार्गी होतो, अंतर्दशा संपते - आणि '
                                   'त्यामुळे बहुतेक कुंडल्यांमध्ये दहा ते बारा असमान कालखंड तयार '
                                   'होतात. प्रत्येकावर त्याच्या स्वतःच्या तारखा लिहिलेल्या असतात, आणि '
                                   'प्रत्येक सांगतो की कोणता ग्रह चालला आहे, तो तुमच्या लग्नापासून आणि '
                                   'तुमच्या चंद्रापासून कोणते स्थान जागवतो, त्याखाली कोणती अंतर्दशा '
                                   'चालू आहे, आणि तो कालखंड प्रत्यक्षात कोणत्या कामासाठी चांगला आहे.'),
              'work_and_money': ('काम आणि पैसा',
                                 'वर्षाच्या गोचरातील दुसरे, सहावे, दहावे आणि अकरावे स्थान: वर्ष कशाला '
                                 'साथ देते, कशात तुम्ही कितीही जोर लावला तरी अडथळा राहील, आणि हे '
                                 'दोन्ही कधी खरे आहेत.'),
              'people_and_home': ('माणसे आणि घर',
                                  'चौथे आणि सातवे स्थान, त्यांतून शुक्र आणि गुरूचे जाणे, आणि ते कालखंड '
                                  'जे नोकरीपेक्षा एखाद्या माणसाशी जोडलेल्या निर्णयासाठी चांगले आहेत.'),
              'health_and_energy': ('आरोग्य आणि ऊर्जा',
                                    'दिनचर्या आणि ताकद म्हणून वाचलेले, निदान म्हणून कधीच नाही - सहावे '
                                    'स्थान, चंद्र, आणि ते आठवडे जेव्हा वर्ष काही सुरू करण्यापेक्षा '
                                    'विश्रांती मागते.'),
              'dates_to_keep': ('लिहून ठेवण्यासारख्या तारखा',
                                '2027 मधील त्या काही तारखांचा छोटा तक्ता ज्या लिहून ठेवाव्यात: कालखंड, '
                                'आकाशात काय घडते, आणि ती कोणत्या कामासाठी चांगली. यात प्रत्येक तारीख '
                                'गणनेतून येते, परिणामासाठी निवडलेली नसते.')},
 'windows_heading': 'महिने का नाही, कालखंड का',
 'windows_body': 'महिना ही माणसाने केलेली रचना आहे आणि आकाश ती मानत नाही. गुरू वर्षात एक-दोन वेळा राशी '
                 'बदलतो; शनी वक्री होऊन पुन्हा मार्गी होतो; तुमची अंतर्दशा ज्या तारखेला संपते तिचा '
                 'कोणत्याही एक तारखेशी संबंध नसतो. वर्ष त्या क्षणांवर कापले तर असमान कालखंड तयार होतात '
                 '- या कुंडलीत 2027 मध्ये {windows} - आणि त्यांतील प्रत्येक सुरुवातीपासून शेवटपर्यंत '
                 'प्रत्यक्षात एकच गोष्ट असतो. अशा वाचनावर योजना आखता येते. “मार्च तुमच्यासाठी चांगला '
                 'राहील” यावर नाही.',
 'dasha_heading': 'वर्षाखाली चालणारा कालखंड',
 'dasha_body': 'गोचर हे हवामान; विंशोत्तरी दशा हे वातावरण. गुरूच्या महादशेतील एक वर्ष आणि शनीच्या '
               'महादशेतील एक वर्ष तेच गोचर घेऊन येऊ शकतात आणि अर्थ वेगळा असेल - म्हणूनच जे भविष्य '
               'तुमची दशा वगळते ते अर्धी कुंडली वाचते. वर्षफळ 2027 मध्ये चालणारी महादशा आणि '
               'अंतर्दशा त्यांच्या नेमक्या सुरू आणि संपण्याच्या तारखांसह सांगते, त्यांतील कोणती '
               'वर्षाच्या मध्ये बदलते आणि कोणत्या तारखेला हे सांगते, आणि प्रत्येक कालखंड ज्या '
               'अंतर्दशेत येतो त्याच अंतर्दशेसह वाचते. जिथे दशेचा स्वामी तुमच्या लग्नावर किंवा तुमच्या '
               'चंद्रावर गोचर करत असेल, तिथे पुस्तक ते सांगते, कारण कुंडलीच्या दोन भागांचे असे जुळणेच '
               'योजना आखण्यासारखे असते.',
 'sample_heading': 'एक कालखंड प्रत्यक्षात कसा दिसतो',
 'sample_note': 'हे त्या खऱ्या पुस्तकातून घेतले आहे जे या साइटच्या तपासणीसाठी वापरल्या जाणाऱ्या एका '
                'कुंडलीवर तयार झाले होते. नाव दिलेले नाही, आणि हा कोणत्याही ग्राहकाचा ऑर्डर नाही.',
 'sample_window_heading': '3 - 31 मार्च 2027',
 'sample_window_body': 'बुध 3 मार्च 2027 रोजी मकरेत मार्गी होतो - तुमच्या लग्नापासून सातवे स्थान आणि '
                       'तुमच्या चंद्रापासून तिसरे - त्यामुळे पत्रव्यवहार आणि दुसऱ्यांशी व्यवहार पुन्हा '
                       'चालू होतात. मंगळ 10 मार्च 2027 रोजी कर्केत येतो, तुमच्या लग्नापासून पहिले '
                       'स्थान, आणि सूर्य 15 मार्च 2027 रोजी मीनेत येतो, तुमच्या लग्नापासून नववे. ऊर्जा '
                       'वाढते आणि अधीरताही. ती व्यावहारिक कामात आणि श्रद्धा किंवा वडीलधाऱ्यांशी '
                       'जोडलेल्या प्रवासात वापरा, आणि बोलताना रागावर ताबा ठेवा.',
 'sample_reading': 'त्या परिच्छेदात चार गोष्टी लक्षात घेण्यासारख्या आहेत. प्रत्येक तारीख खऱ्या गोचराची '
                   'तारीख आहे, “मार्चच्या मध्यात” असे गोलमाल नाही. प्रत्येक स्थान दोन वेळा मोजले आहे - '
                   'लग्नापासून आणि चंद्रापासून - कारण दोन्ही वेगळ्या प्रश्नांची उत्तरे देतात आणि '
                   'बहुतेक लेखन गुपचूप एक निवडते. कालखंडाचे शीर्षक आकाशाने जे केले तेच आहे, म्हणूनच तो '
                   '3 तारखेपासून चालतो, एक तारखेपासून नाही. आणि शेवटी तो सांगतो की या कालखंडाचे काय '
                   'करायचे - बाकी सगळे छापण्यासारखे त्यामुळेच आहे.',
 'who_heading': 'हे पुस्तक कोणासाठी आहे',
 'who_for': ('जो योजना आखतो त्यासाठी - जो तीन आठवडे निर्णय पुढे ढकलेल जर तीन आठवडे महत्त्वाचे असतील, '
             'आणि त्याला हे जाणून घ्यायचे आहे की ते आहेत की नाही.',
             'ज्याला आपली कुंडली थोडी माहीत आहे आणि देशाच्या बाराव्या भागासाठी लिहिलेल्या भविष्याला '
             'कंटाळला आहे.',
             'जो 2027 मध्ये एखादा विशिष्ट निर्णय घेत आहे - नोकरी, घर, विवाह - आणि तारीख ठरवण्यापूर्वी '
             'वर्षाची रचना पाहू इच्छितो.'),
 'who_not_for': ('ज्याला हे ऐकायचे आहे की 2027 अप्रतिम जाईल त्यासाठी नाही. ते एक वर्ष असेल, ज्यात '
                 'दोन्ही प्रकारचे कालखंड असतील, आणि पुस्तक सांगते कोणता कोणता.',
                 'जन्मवेळेशिवाय नाही, वर दिलेल्या कारणासाठी.',
                 'ज्याला आज एका प्रश्नाचे होय-किंवा-नाही उत्तर हवे आहे त्यासाठी नाही. ते सल्लामसलत '
                 'आहे, आणि ती स्वस्त पडते.'),
 'remedies_heading': 'उपायांबद्दल',
 'remedies_body': 'कमीत कमी पाच असतात, आणि प्रत्येक सांगतो तो काय आहे, या कुंडलीसाठी का सुचवला आहे, '
                  'आणि कसा करायचा - किती वेळा आणि किती काळ हेही. यांपैकी कशातही आमच्याकडून काही विकत '
                  'घेणे समाविष्ट नाही, कारण आम्ही रत्ने, यंत्रे किंवा पूजा विकत नाही - आणि जे '
                  'उपाय-प्रकरण ज्या दुकानात छापले आहे त्याच दुकानाची शिफारस करते ते धोतर नेसलेली '
                  'जाहिरात असते. जिथे कुंडलीवरून रत्न खरोखर निघते, तिथे त्याचा ग्रह आणि कारण लिहिलेले '
                  'असते, आणि ते तुम्ही कोणत्याही विश्वासातल्या सोनाराकडे नेऊ शकता. उपायांना वेळही दिलेली असते, कारण तीच गोष्ट चुकीच्या कालखंडात केली तर ती केवळ सवय उरते: कोणता उपाय वर्षाच्या कोणत्या भागात सुरू करायचा हे पुस्तक सांगते, आणि तो किती काळ चालवायचा हेसुद्धा, जेणेकरून तो एखाद्या याद्यांतील ओळ न राहता प्रत्यक्ष करण्यासारखी गोष्ट ठरेल.',
 'why_now_heading': 'आता {price} रुपये आणि नंतर {list_price} रुपये का',
 'why_now_body': 'वार्षिक वाचनाला त्याचा हंगाम असतो. डिसेंबर किंवा जानेवारीत घेतले तर ते अशा '
                 'वर्षाबद्दल असते जे तुम्ही अजून जगलेले नाही; जूनमध्ये घेतले तर ते अर्धे सरलेल्या '
                 'वर्षाचा अहवाल असते. नववर्ष किंमत 31 जानेवारी 2027 पर्यंत आहे, त्यानंतर यादी किंमत '
                 'लागू होते, कारण त्यानंतर पुस्तक घेणाऱ्यासाठी खरोखरच कमी किंमतीचे उरते. हे ते घड्याळ '
                 'नाही जे पान पुन्हा उघडल्यावर सुरुवातीपासून सुरू होते - तारीख ठरलेली आहे आणि वर '
                 'लिहिलेली आहे.',
 'languages_heading': 'मराठी, हिंदी किंवा इंग्रजी',
 'languages_body': 'तुम्ही पैसे भरण्यापूर्वी निवडता, आणि पुस्तक त्याच भाषेत लिहिले जाते - भाषांतर केले '
                   'जात नाही. शीर्षके, तारखा, ग्रहांची नावे आणि उपाय, सगळे तुम्ही निवडलेल्या भाषेत '
                   'येतात. मराठी आणि हिंदी पुस्तके तीच देवनागरी नावे वापरतात जी वाचकाला अपेक्षित '
                   'असतात.',
 'made_heading': 'हे कसे तयार होते',
 'made_points': ('तुमची कुंडली स्विस एफेमेरिसवरून तयार होते, निरयन, लाहिरी अयनांश - तेच इंजिन जे या '
                 'साइटच्या मोफत कुंडलीमागे आहे.',
                 'कालखंड, दशेच्या तारखा, गोचर, साडेसातीचा टप्पा आणि उपायांची वेळ, सगळे गणनेतून येतात. '
                 'या यादीतले काहीही भाषा-मॉडेल लिहीत नाही.',
                 'गद्य एक मॉडेल लिहिते, ज्याला केवळ तुमची गणना केलेली कुंडली दिली जाते आणि ज्याला '
                 'स्वतः काहीही गणना करण्यास बंदी आहे.',
                 'मग तयार मजकुरातील प्रत्येक तारीख, राशी आणि स्थानाचा दावा गणनेच्या आकड्यांशी ताडून '
                 'पाहिला जातो. जी तारीख इंजिनाने तयार केली नाही, तिच्यावर पुस्तक पुन्हा लिहिले जाते, '
                 'आणि ज्या पुस्तकात एक कालखंड राहिला असेल ते पाठवण्याऐवजी थांबवले जाते.',
                 'PDF तुम्हाला ईमेलवर आणि तुमच्या ऑर्डर पानावर मिळते, सामान्यतः {ready} मिनिटांत.'),
 'honest_heading': 'हे काय नाही',
 'honest_points': ('हे घटनांचे भविष्य नाही. हे तुमची कुंडली ज्या कालखंडात आहे ते वाचते आणि तारखांसह '
                   'सांगते की प्रत्येक कालखंड तुमच्याकडून काय मागतो.',
                   'हे सूर्यराशीचे भविष्य नाही. एकाच दिवशी वेगळ्या गावांत जन्मलेल्या दोघांना तेच '
                   'पुस्तक मिळाले असते, तर आम्ही तुम्हाला वर्तमानपत्रातला स्तंभ विकला असता.',
                   'हा वैद्यकीय, कायदेशीर किंवा आर्थिक सल्ला नाही, आणि हे मृत्यू, आजार किंवा संकटाचे '
                   'नाव घेत नाही. तयार करणारी यंत्रणा अशी भाषा सुरुवातीलाच नाकारते.',
                   'ही वर्गणी नाही. एक पुस्तक, एक पेमेंट, नूतनीकरण नाही.'),
 'faq_heading': 'लोक प्रत्यक्षात विचारतात ते प्रश्न',
 'faqs': (('हे तुमच्या सविस्तर अहवालातल्या 2027 च्या प्रकरणासारखेच आहे का?',
           'नाही. 299 रुपयांचा सविस्तर अहवाल तुमचे संपूर्ण आयुष्य घेतो आणि वीस वर्षांच्या कालरेषेत '
           '2027 ला एक दिनांकित प्रकरण देतो. हे पुस्तक केवळ 2027 चे आहे: तेच इंजिन, वर्षाचा कितीतरी '
           'अधिक भाग, कालखंडानुसार, आणि त्यासोबत काम, माणसे, आरोग्य आणि तारखांच्या तक्त्याची प्रकरणे. '
           'आयुष्याचे वाचन हवे असेल तर ते घ्या; वर्ष हवे असेल तर हे.'),
          ('हे किती मोठे आहे?',
           'कुंडलीनुसार बदलते, कारण कालखंडांची संख्या बदलते. {pages} पाने गृहीत धरा.'),
          ('तुम्हाला माझ्याकडून काय लागते?',
           'जन्मतारीख, जन्मवेळ आणि जन्मस्थान - त्याच तीन गोष्टी जे मोफत कुंडलीला लागतात. नाव नाही, फोन '
           'नंबर नाही, आणि ईमेल केवळ यासाठी की पुस्तक तुमच्यापर्यंत पोहोचावे.'),
          ('मला जन्मवेळ अंदाजेच माहीत आहे.',
           'तर मोफत कुंडली फॉर्मच्या “वेळ नक्की नाही” पर्यायाने ती मर्यादित करा - तो तुम्हाला जे माहीत '
           'आहे त्यावरून काढतो की तास काय असू शकला आणि काय नाही. जर तो एकाच लग्नापर्यंत मर्यादित होत '
           'नसेल, तर हे पुस्तक घेऊ नका: स्थाने अंदाज ठरतील.'),
          ('मी हे दुसऱ्या कोणासाठी घेऊ शकतो का?',
           'होय. त्यांच्या माहितीवरून त्यांची कुंडली काढा आणि त्याच निकालावरून घ्या. पुस्तक '
           'कुंडलीबद्दल आहे, पैसे भरलेल्या कार्डाबद्दल नाही.'),
          ('हे मराठी आणि हिंदीत आहे का?',
           'होय, आणि ते त्याच भाषेत लिहिले जाते, त्यात भाषांतरित केले जात नाही. तुम्ही पैसे '
           'भरण्यापूर्वी निवडता आणि संपूर्ण पुस्तक - शीर्षके, तारखा, उपाय - त्याच भाषेत येते.'),
          ('किंमत खरोखर {list_price} रुपयांवर परत जाईल का?',
           'होय, 1 फेब्रुवारी 2027 रोजी, आणि पान त्यापूर्वी हे सांगेल. मार्चमध्ये विकले गेलेले वार्षिक '
           'वाचन वर्षाचा मोठा भाग उशिरा येते - म्हणूनच आता स्वस्त आहे आणि तेव्हा नाही.'),
          ('घेईपर्यंत 2027 सुरू झाले तर?',
           'पुस्तक तरीही 1 जानेवारीपासून संपूर्ण कॅलेंडर वर्ष घेते. कालखंड ऑर्डरच्या तारखेनुसार सरकत '
           'नाहीत - नाहीतर एकाच मुखपृष्ठाखाली दोन खरेदीदारांना वेगवेगळी वर्षे मिळाली असती.'),
          ('अहवाल माझ्या कुंडलीबद्दल चुकीचा असेल तर?',
           'तर काहीतरी चुकले आहे आणि आम्हाला ते कळायला हवे. मदत पानावरून तुमचा ऑर्डर आयडी देऊन लिहा. '
           'जर कुंडली यासाठी चुकीची आहे की माहिती चुकीची भरली गेली, तर तुम्ही ती तुमच्या ऑर्डर '
           'पानावरून स्वतः दुरुस्त करू शकता आणि पुस्तक मोफत पुन्हा लिहिले जाते.'),
          ('मला आणखी काही घेण्यास सांगितले जाईल का?',
           'नाही. पुस्तकाच्या आत दुसरे काही विकले जात नाही आणि कोणतीही मेलिंग लिस्ट नाही.')),
         'shani_heading': 'शनी, साडेसाती आणि धैया',
        'shani_body': 'ही पहिली गोष्ट आहे जी बरेच वाचक जाणून घ्यायची इच्छा करतात आणि तीच आहे जी बहुतेक भविष्ये सर्वांत वाईट पद्धतीने हाताळतात. 2027 मध्ये तुमच्यासाठी साडेसाती किंवा धैया चालू आहे की नाही हे शनी तुमच्या चंद्रराशीच्या तुलनेत कुठे आहे यावर ठरते - सूर्यराशीवरून नाही - आणि त्याला एक टप्पा असतो, चढता, शिखर किंवा उतरता, ज्यामुळे तो कालखंड काय मागतो ते बदलते. पुस्तक याची गणना करते: लागू आहे की नाही, कोणता टप्पा, 2027 च्या आत टप्पा बदलण्याच्या तारखा, आणि ते कालखंड जेव्हा शनीचे गोचर आणि शनीची अंतर्दशा दोन्ही एकच गोष्ट सांगत असतात. तुमच्या कुंडलीवर यांतले काहीही लागू होत नसेल, तर पुस्तक एका ओळीत स्पष्ट तसे सांगते - उपाय विकण्यासाठी काळजी तयार करण्याऐवजी. आणि जिथे ते लागू होते, तिथे ते भीती म्हणून नाही तर कामाचा काळ म्हणून वाचले जाते: शनी शिस्त मागतो, आणि ती दिल्यास हळूहळू परत करतो.',
        'after_heading': 'पैसे भरल्यानंतर काय होते',
        'after_body': 'तुम्हाला लगेच एक ऑर्डर पान दिसते, आणि त्याची स्वतःची लिंक ईमेलवरही येते, जेणेकरून तुम्ही टॅब बंद करू शकता. पुस्तक तिथेच लिहिले जाते - सामान्यतः {ready} मिनिटांत, आणि त्याहून जास्त गर्दी असेल तर पान तसे सांगते - आणि तयार झाल्यावर PDF त्याच पानावर डाउनलोडसाठी असते आणि दुसऱ्या ईमेलसोबतही येते. लिंक कधीही संपत नाही. आमच्या बाजूने काही बिघडले, तर पूर्ण रक्कम तुमच्या RashiKundli वॉलेटमध्ये आपोआप परत येते आणि आम्ही तुम्हाला लिहून सांगतो; तुम्ही ती कार्डावर परत मागू शकता आणि आम्ही ती देतो. माहिती चुकीची भरली गेली असेल, तर तुम्ही त्याच ऑर्डर पानावरून ती दुरुस्त करता आणि पुस्तक कोणतेही शुल्क न घेता पुन्हा लिहिले जाते.',
        'print_heading': 'पुस्तक स्वतः',
        'print_body': 'ते एका छोट्या पुस्तकासारखे मांडले जाते, A5, आणि त्याच्या अनुक्रमणिकेतील पृष्ठक्रमांक शीर्षक प्रत्यक्षात कोणत्या पानावर आले याच्याशी ताडून तपासले जातात - म्हणून अनुक्रमणिका पुस्तकापासून वेगळी होऊ शकत नाही. देवनागरी एम्बेडेड फॉन्टने घडवली जाते, तुमच्या रीडरकडे जो फॉन्ट असेल त्यावर सोडली जात नाही, आणि एखाद्या एका अक्षरासाठीही बदली फॉन्ट वापरली गेली तर PDF पाठवण्यापासून थांबवली जाते - कारण सुटलेली मात्रा हा शब्द आणि चूक यांतला फरक असतो. कागदावर हवे असेल तर ते A5 वर किंवा A4 वर दोन-दोन पाने अशा स्वरूपात स्वच्छ छापता येते.',
        'buy_soon': '10 डिसेंबर 2026 पासून विक्रीसाठी. आताच कुंडली काढा, पुस्तक त्यासाठीच तयार असेल.',
        'sample_captions': {'contents': 'खऱ्या 20 पानी पुस्तकाचे अनुक्रमणिका पान.', 'through-the-year': 'वर्षभर: प्रत्येक टप्प्याच्या तारखा, आणि ते कोणती स्थाने उजळतात.', 'dates-to-keep': 'लक्षात ठेवण्याच्या तारखा: वर्षाचे क्षण एका तक्त्यात, डायरीत लिहिण्यासाठी.'},
        'sample_pages_note': 'खऱ्या पुस्तकाची खरी पाने, एका नमुना कुंडलीसाठी तयार केलेली. तुमचे पुस्तक याच रचनेचे असेल, तुमच्या स्वतःच्या तारखांसह.',
'footer_cta': 'मोफत कुंडली काढा',
 'footer_note': 'कुंडली मोफत आहे आणि ती वाचणेही. पुस्तक तेव्हासाठी आहे जेव्हा तुम्हाला संपूर्ण वर्ष '
                'लिहिलेले हवे असते.'},
}
