"""Copy for the 2027 offer page, in the three trees.

WHAT THIS PAGE IS AND IS NOT. It is a seasonal entry point for a product that already exists - the
Rs 299 detailed report and the Rs 59 concise one - framed on the year, because December and January
are the peak for 2027 searches. It is NOT a new product, and it must not read like one: there is no
separate "2027 report", and promising one would mean a buyer opening the PDF and finding a chapter
heading that says something else.

EVERY PROMISE HERE WAS CHECKED AGAINST THE PRODUCT, not against what would sell well:

  * the timeline's most detailed chapter covers 2026-12-01 to 2028-01-01 and its printed heading now
    names that span - "Dec 2026 - Dec 2027" - because the engine supplies the label. Thirteen windows
    inside it, 90 to 150 words each.
  * every window carries its own dated range from the engine, not from the model.
  * mahadasha and antardasha dates, Saturn/Jupiter/Rahu-Ketu transits read from the natal Moon and
    lagna, the sade sati or dhaiya window and its phase, the gemstone - all computed.

WHAT IT MAY NOT SAY: that the report is "about 2027" as though the rest were padding (it runs twenty
years), that there is a 2027 chapter by that name (there is a dated span, which is better and is what
the copy says), or anything at all for a reader with no birth time - the ascendant, the houses and
every dasha date need the hour, so that reader is sent to the chart that works without one.
"""

from __future__ import annotations

COPY: dict[str, dict] = {
    "en": {
        "title": "Your 2027 From Your Own Kundli - Dated, Not a Sun Sign",
        "meta": ("Your 2027 read from your own birth chart: dasha periods with exact dates, Saturn "
                 "and Jupiter over your Moon, sade sati windows. Rs {price}, PDF by e-mail."),
        "h1": "Your 2027, From Your Own Kundli",
        "lede": ("Every 2027 forecast you have read was written for a twelfth of the country. This "
                 "one is read from your birth chart: your dasha periods with their real dates, the "
                 "transits that touch your own Moon and ascendant, and the months they fall in."),
        "what_heading": "What you get for 2027",
        "what_points": (
            "The year ahead window by window - the report's most detailed chapter, headed with the "
            "span it covers, {windows} windows inside it, each one dated and each one 90 to 150 words.",
            "Your Vimshottari mahadasha and antardasha with exact start and end dates, so you can "
            "see which period 2027 actually sits in rather than being told it is 'a good year'.",
            "Saturn, Jupiter and Rahu-Ketu read from YOUR Moon sign and ascendant, with dates - "
            "which is what makes a transit mean something different for you than for your neighbour.",
            "Your sade sati or dhaiya window if one is running, which phase it is in, and when it "
            "ends - with the dates, not a warning.",
            "The whole twenty-year timeline as well, because 2027 is one page of your chart and not "
            "the whole of it.",
        ),
        "honest_heading": "What this is not",
        "honest_body": ("It is not a 2027 booklet. It is the full kundli report, and the year ahead "
                        "is its longest chapter - which is why it costs what a report costs rather "
                        "than what a seasonal PDF costs, and why it is still worth opening in 2028. "
                        "Nothing in it is a prediction we invented: every date comes from the Swiss "
                        "Ephemeris, and the reading interprets those dates."),
        "no_time_heading": "If you do not know your birth time",
        "no_time_body": ("Then this report is not for you yet, and we would rather say so than sell "
                         "it to you. The ascendant, the houses and every dasha date depend on the "
                         "hour you were born. On the chart page you can give a RANGE of hours "
                         "instead - a birth-time window - and read what a range can honestly "
                         "support: your Moon sign, your nakshatra and Jupiter's transit from the "
                         "Moon. Come back for the report if you find your time on a birth "
                         "certificate or a horoscope made when you were a child."),
        "no_time_cta": "Use a birth-time window instead",
        "how_heading": "How to get it",
        "how_body": ("Cast your kundli - free, a minute - and the report is built from that exact "
                     "chart. Rs {price} for the detailed book, or Rs {price_simple} for the concise "
                     "one, paid once, delivered as a PDF by e-mail and kept on your orders page."),
        "cta": "Cast your free kundli",
        "report_cta": "What is in the detailed report",
        "year_heading": "Or read the free 2027 forecast for your sign",
        "year_body": ("The sign pages are free and always will be. They are written for your Moon "
                      "sign, which is a twelfth of the population - useful, and not the same thing "
                      "as your chart."),
        "faqs": (
            ("Is this a separate 2027 report?",
             "No. It is the full kundli report, whose longest chapter is the year ahead - headed "
             "with the span it covers and running to December 2027. You are not buying a seasonal "
             "PDF that expires."),
            ("How is this different from the free 2027 rashifal?",
             "The free pages are written for a Moon sign: one reading for everybody born under it. "
             "This is read from your own chart - your houses, your dasha periods, your transits - "
             "so it says different things to two people of the same sign."),
            ("What exactly is dated in it?",
             "Every mahadasha and antardasha start and end, every window in the year-ahead chapter, "
             "the transit dates of Saturn, Jupiter and Rahu-Ketu over your natal positions, and the "
             "sade sati phases if one is running. The dates are computed, never written by hand."),
            ("Do I need my exact birth time?",
             "For this, yes. The ascendant, the houses and all the dasha dates depend on the hour. "
             "Without it, give a birth-time window on the chart page rather than buying a report "
             "built on a guessed hour."),
            ("When will I get it?",
             "It is generated after payment and e-mailed as a PDF, usually within a few minutes, and "
             "it stays on your orders page to download again."),
            ("Can I get one for someone else?",
             "Yes - enter their date, time and place of birth instead of your own."),
            ("Does it predict bad events?",
             "No. It does not predict death, serious illness or accidents, and it will not sell you "
             "a stone to prevent anything. Where the chart asks for care it says so plainly and "
             "names what helps."),
            ("Is the price higher because of the New Year?",
             "No. It is the same Rs {price} the report has always cost. This page exists because "
             "people look for their year in December, not because the price moves."),
        ),
    },
    "hi": {
        "title": "2027 आपकी अपनी कुंडली से - तारीखों के साथ, राशि से नहीं",
        "meta": ("आपका 2027 आपकी अपनी जन्म कुंडली से: दशा की सटीक तारीखें, आपके चंद्र पर शनि और गुरु, "
                 "साढ़ेसाती के समय। ₹{price}, PDF ई-मेल पर।"),
        "h1": "आपका 2027, आपकी अपनी कुंडली से",
        "lede": ("2027 का जो भी राशिफल आपने पढ़ा है, वह देश के बारहवें हिस्से के लिए लिखा गया था। यह "
                 "आपकी जन्म कुंडली से पढ़ा जाता है: आपकी दशाएँ उनकी असली तारीखों के साथ, वे गोचर जो "
                 "आपके ही चंद्र और लग्न को छूते हैं, और वे महीने जिनमें वे पड़ते हैं।"),
        "what_heading": "2027 के लिए आपको क्या मिलता है",
        "what_points": (
            "आने वाला साल खंड-दर-खंड - रिपोर्ट का सबसे विस्तृत अध्याय, जिसके शीर्षक में उसका समय-विस्तार "
            "लिखा होता है, उसमें {windows} खंड, हर एक तारीखों के साथ और हर एक 90 से 150 शब्दों का।",
            "आपकी विंशोत्तरी महादशा और अंतर्दशा असली आरंभ-अंत तारीखों के साथ, ताकि आप देख सकें कि 2027 "
            "असल में किस अवधि में पड़ता है - 'अच्छा साल है' सुनने के बजाय।",
            "शनि, गुरु और राहु-केतु आपकी ही चंद्र राशि और लग्न से पढ़े गए, तारीखों के साथ - यही वह बात है "
            "जो एक गोचर को आपके लिए और पड़ोसी के लिए अलग अर्थ देती है।",
            "साढ़ेसाती या ढैया चल रही हो तो उसका समय, कौन सा चरण, और कब समाप्त होगी - तारीखों के साथ, "
            "चेतावनी के रूप में नहीं।",
            "पूरी बीस साल की समयरेखा भी, क्योंकि 2027 आपकी कुंडली का एक पन्ना है, पूरी कुंडली नहीं।",
        ),
        "honest_heading": "यह क्या नहीं है",
        "honest_body": ("यह 2027 की पुस्तिका नहीं है। यह पूरी कुंडली रिपोर्ट है, और आने वाला साल उसका "
                        "सबसे लंबा अध्याय है - इसीलिए इसकी कीमत एक रिपोर्ट की है, किसी मौसमी PDF की "
                        "नहीं, और इसीलिए 2028 में भी इसे खोलना काम का रहेगा। इसमें कुछ भी हमारी गढ़ी "
                        "भविष्यवाणी नहीं है: हर तारीख स्विस एफेमेरिस से आती है, और विवेचन उन्हीं "
                        "तारीखों का है।"),
        "no_time_heading": "अगर आपको जन्म समय नहीं पता",
        "no_time_body": ("तो यह रिपोर्ट अभी आपके लिए नहीं है, और हम आपको बेचने के बजाय यही कहना "
                         "पसंद करेंगे। लग्न, भाव और हर दशा तारीख जन्म के घंटे पर निर्भर हैं। बिना समय "
                         "चलने वाली कुंडली इस्तेमाल कीजिए - वह आपकी चंद्र राशि, नक्षत्र और चंद्र से "
                         "गुरु का गोचर पढ़ती है, जो घंटे के बिना भी सही हैं। कुंडली पृष्ठ पर आप घंटों की "
                         "एक सीमा दे सकते हैं - जन्म समय की विंडो - और जन्म प्रमाणपत्र या "
                         "बचपन की बनी कुंडली से समय मिल जाए तो रिपोर्ट के लिए लौट आइए।"),
        "no_time_cta": "समय की सीमा देकर कुंडली देखिए",
        "how_heading": "कैसे मिलेगी",
        "how_body": ("अपनी कुंडली बनाइए - मुफ़्त, एक मिनट - और रिपोर्ट उसी कुंडली से बनती है। विस्तृत "
                     "पुस्तक ₹{price}, या संक्षिप्त रिपोर्ट ₹{price_simple}, एक बार का भुगतान, PDF "
                     "ई-मेल पर और आपके ऑर्डर पेज पर सुरक्षित।"),
        "cta": "अपनी मुफ़्त कुंडली बनाइए",
        "report_cta": "विस्तृत रिपोर्ट में क्या है",
        "year_heading": "या अपनी राशि का मुफ़्त 2027 राशिफल पढ़िए",
        "year_body": ("राशि पृष्ठ मुफ़्त हैं और रहेंगे। वे आपकी चंद्र राशि के लिए लिखे जाते हैं, जो "
                      "आबादी का बारहवाँ हिस्सा है - काम के, पर आपकी कुंडली जैसी बात नहीं।"),
        "faqs": (
            ("क्या यह अलग 2027 रिपोर्ट है?",
             "नहीं। यह पूरी कुंडली रिपोर्ट है, जिसका सबसे लंबा अध्याय आने वाला साल है - शीर्षक में "
             "उसका समय-विस्तार लिखा होता है और वह दिसंबर 2027 तक जाता है। आप कोई मौसमी PDF नहीं "
             "खरीद रहे जो बीत जाए।"),
            ("यह मुफ़्त 2027 राशिफल से कैसे अलग है?",
             "मुफ़्त पृष्ठ चंद्र राशि के लिए लिखे जाते हैं: उस राशि में जन्मे सबके लिए एक ही पाठ। यह "
             "आपकी अपनी कुंडली से पढ़ा जाता है - आपके भाव, आपकी दशाएँ, आपके गोचर - इसलिए एक ही राशि "
             "के दो लोगों से यह अलग बात कहता है।"),
            ("इसमें किन चीज़ों की तारीखें होती हैं?",
             "हर महादशा और अंतर्दशा का आरंभ-अंत, साल वाले अध्याय का हर खंड, आपकी जन्म स्थितियों पर "
             "शनि, गुरु और राहु-केतु के गोचर की तारीखें, और साढ़ेसाती चल रही हो तो उसके चरण। तारीखें "
             "गणित की जाती हैं, हाथ से लिखी नहीं जातीं।"),
            ("सही जन्म समय ज़रूरी है?",
             "इसके लिए हाँ। लग्न, भाव और सारी दशा तारीखें घंटे पर निर्भर हैं। समय न हो तो अनुमान पर "
             "बनी रिपोर्ट खरीदने के बजाय बिना समय चलने वाली कुंडली इस्तेमाल कीजिए।"),
            ("कितनी देर में मिलेगी?",
             "भुगतान के बाद बनती है और PDF के रूप में ई-मेल होती है, आम तौर पर कुछ मिनटों में, और "
             "आपके ऑर्डर पेज पर रहती है।"),
            ("किसी और के लिए बनवा सकते हैं?",
             "हाँ - अपने बजाय उनकी जन्म तारीख, समय और स्थान भरिए।"),
            ("क्या यह बुरी घटनाओं का भविष्य बताती है?",
             "नहीं। यह मृत्यु, गंभीर बीमारी या दुर्घटना का भविष्य नहीं बताती, और किसी चीज़ को रोकने "
             "के लिए रत्न नहीं बेचती। जहाँ कुंडली सावधानी मांगती है वहाँ साफ़ कहती है और बताती है कि "
             "क्या मदद करता है।"),
            ("नए साल की वजह से कीमत बढ़ी है?",
             "नहीं। यह वही ₹{price} है जो रिपोर्ट की हमेशा रही है। यह पृष्ठ इसलिए है कि लोग दिसंबर "
             "में अपना साल खोजते हैं, इसलिए नहीं कि कीमत बदली है।"),
        ),
    },
    "mr": {
        "title": "2027 तुमच्या स्वतःच्या कुंडलीवरून - तारखांसह, राशीवरून नाही",
        "meta": ("तुमचे 2027 तुमच्या स्वतःच्या जन्मकुंडलीवरून: दशांच्या नेमक्या तारखा, तुमच्या "
                 "चंद्रावर शनी व गुरू, साडेसातीचा काळ. ₹{price}, PDF ई-मेलवर."),
        "h1": "तुमचे 2027, तुमच्या स्वतःच्या कुंडलीवरून",
        "lede": ("2027 चे जे राशिभविष्य तुम्ही वाचले ते देशाच्या बाराव्या हिश्शासाठी लिहिलेले होते. हे "
                 "तुमच्या जन्मकुंडलीवरून वाचले जाते: तुमच्या दशा त्यांच्या खऱ्या तारखांसह, तुमच्याच "
                 "चंद्राला आणि लग्नाला स्पर्श करणारी भ्रमणे, आणि ती ज्या महिन्यांत येतात ते."),
        "what_heading": "2027 साठी तुम्हाला काय मिळते",
        "what_points": (
            "येणारे वर्ष टप्प्या-टप्प्याने - अहवालाचे सर्वात सविस्तर प्रकरण, ज्याच्या शीर्षकात त्याचा "
            "कालखंड लिहिलेला असतो, त्यात {windows} टप्पे, प्रत्येक तारखांसह आणि प्रत्येक 90 ते 150 शब्दांचा.",
            "तुमची विंशोत्तरी महादशा आणि अंतर्दशा खऱ्या सुरुवात-शेवट तारखांसह, म्हणजे 2027 प्रत्यक्षात "
            "कोणत्या कालावधीत येते ते दिसते - 'चांगले वर्ष आहे' ऐकण्याऐवजी.",
            "शनी, गुरू आणि राहू-केतू तुमच्याच चंद्रराशीवरून व लग्नावरून वाचलेले, तारखांसह - यामुळेच एक "
            "भ्रमण तुमच्यासाठी आणि शेजाऱ्यासाठी वेगळा अर्थ घेते.",
            "साडेसाती किंवा ढय्या चालू असेल तर तिचा काळ, कोणता टप्पा, आणि कधी संपेल - तारखांसह, "
            "इशारा म्हणून नाही.",
            "संपूर्ण वीस वर्षांची कालरेखाही, कारण 2027 हे तुमच्या कुंडलीचे एक पान आहे, संपूर्ण कुंडली नाही.",
        ),
        "honest_heading": "हे काय नाही",
        "honest_body": ("ही 2027 ची पुस्तिका नाही. हा संपूर्ण कुंडली अहवाल आहे, आणि येणारे वर्ष हे "
                        "त्याचे सर्वात मोठे प्रकरण आहे - म्हणूनच त्याची किंमत अहवालाची आहे, कोणत्या "
                        "हंगामी PDF ची नाही, आणि म्हणूनच 2028 मध्येही तो उघडणे उपयोगी राहील. यात "
                        "काहीही आम्ही रचलेले भाकीत नाही: प्रत्येक तारीख स्विस एफेमेरिसमधून येते, आणि "
                        "विवेचन त्याच तारखांचे आहे."),
        "no_time_heading": "जन्मवेळ माहीत नसेल तर",
        "no_time_body": ("तर हा अहवाल तुमच्यासाठी आत्ता नाही, आणि तुम्हाला विकण्यापेक्षा हेच सांगणे "
                         "आम्हाला योग्य वाटते. लग्न, भाव आणि प्रत्येक दशा तारीख जन्माच्या तासावर "
                         "अवलंबून आहे. वेळेशिवाय चालणारी कुंडली वापरा - ती तुमची चंद्रराशी, नक्षत्र "
                         "आणि चंद्रापासून गुरूचे भ्रमण वाचते, जे तासाशिवायही प्रामाणिक आहेत. कुंडली पानावर "
                         "तुम्ही तासांची मर्यादा देऊ शकता - जन्मवेळेची विंडो - आणि "
                         "जन्मदाखल्यावरून किंवा लहानपणी केलेल्या पत्रिकेतून वेळ मिळाली तर परत या."),
        "no_time_cta": "वेळेची मर्यादा देऊन कुंडली पाहा",
        "how_heading": "कसा मिळेल",
        "how_body": ("तुमची कुंडली तयार करा - मोफत, एक मिनिट - आणि अहवाल त्याच कुंडलीवरून बनतो. "
                     "सविस्तर पुस्तक ₹{price}, किंवा संक्षिप्त अहवाल ₹{price_simple}, एकदाच पेमेंट, "
                     "PDF ई-मेलवर आणि तुमच्या ऑर्डर पानावर जपून."),
        "cta": "तुमची मोफत कुंडली तयार करा",
        "report_cta": "सविस्तर अहवालात काय आहे",
        "year_heading": "किंवा तुमच्या राशीचे मोफत 2027 राशिभविष्य वाचा",
        "year_body": ("राशीची पाने मोफत आहेत आणि राहतील. ती तुमच्या चंद्रराशीसाठी लिहिली जातात, जी "
                      "लोकसंख्येचा बारावा हिस्सा आहे - उपयोगी, पण तुमच्या कुंडलीसारखी गोष्ट नाही."),
        "faqs": (
            ("हा वेगळा 2027 अहवाल आहे का?",
             "नाही. हा संपूर्ण कुंडली अहवाल आहे, ज्याचे सर्वात मोठे प्रकरण येणारे वर्ष आहे - "
             "शीर्षकात त्याचा कालखंड लिहिलेला असतो आणि तो डिसेंबर 2027 पर्यंत जातो. तुम्ही संपणारी "
             "हंगामी PDF घेत नाही."),
            ("हे मोफत 2027 राशिभविष्यापेक्षा वेगळे कसे?",
             "मोफत पाने चंद्रराशीसाठी लिहिली जातात: त्या राशीत जन्मलेल्या सर्वांसाठी एकच मजकूर. हे "
             "तुमच्या स्वतःच्या कुंडलीवरून वाचले जाते - तुमचे भाव, तुमच्या दशा, तुमची भ्रमणे - "
             "म्हणून एकाच राशीच्या दोन माणसांना ते वेगळे सांगते."),
            ("यात कशाच्या तारखा असतात?",
             "प्रत्येक महादशा-अंतर्दशेची सुरुवात व शेवट, वर्षाच्या प्रकरणातील प्रत्येक टप्पा, तुमच्या "
             "जन्मस्थितींवर शनी, गुरू आणि राहू-केतूच्या भ्रमणाच्या तारखा, आणि साडेसाती चालू असल्यास "
             "तिचे टप्पे. तारखा गणित केल्या जातात, हाताने लिहिल्या जात नाहीत."),
            ("नेमकी जन्मवेळ लागते का?",
             "यासाठी हो. लग्न, भाव आणि सर्व दशा तारखा तासावर अवलंबून आहेत. वेळ नसेल तर अंदाजावर "
             "बनलेला अहवाल घेण्यापेक्षा वेळेशिवाय चालणारी कुंडली वापरा."),
            ("किती वेळात मिळेल?",
             "पेमेंटनंतर तयार होतो आणि PDF म्हणून ई-मेल होतो, सामान्यतः काही मिनिटांत, आणि तुमच्या "
             "ऑर्डर पानावर राहतो."),
            ("दुसऱ्यासाठी घेता येईल का?",
             "हो - तुमच्याऐवजी त्यांची जन्मतारीख, वेळ आणि ठिकाण भरा."),
            ("वाईट घटनांचे भाकीत करतो का?",
             "नाही. तो मृत्यू, गंभीर आजार किंवा अपघाताचे भाकीत करत नाही, आणि काही टाळण्यासाठी रत्न "
             "विकत नाही. जिथे कुंडली काळजी मागते तिथे स्पष्ट सांगतो आणि काय मदत करते ते नमूद करतो."),
            ("नवीन वर्षामुळे किंमत वाढली आहे का?",
             "नाही. अहवालाची किंमत नेहमीच राहिलेली तीच ₹{price} आहे. हे पान आहे कारण लोक डिसेंबरमध्ये "
             "त्यांचे वर्ष शोधतात, किंमत बदलली म्हणून नाही."),
        ),
    },
}
