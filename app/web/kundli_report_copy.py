"""Copy for the detailed kundli report's landing page, in the three trees.

WHY THIS PAGE EXISTS AND WHAT IT IS AIMED AT. Measured Keyword Planner volumes for India, read on
1 December 2026: "kundli report" 880 a month, "kundali report" 880, "detailed kundli" 720, "detailed
kundali" 720, "kundali in detail" 720, "free kundli report" 590, "free ai kundli" 260. "lifetime
kundli" and "complete life kundali" are both under 30, which is why the word lifetime appears here
only where it reads naturally and never in a title, a heading or a URL.

EVERY CLAIM BELOW IS ONE THE ENGINE CAN BACK, and the numbers are not typed twice: the part and
chapter counts come from app.ai.book at render time, so a book that gains or loses a chapter changes
this page in the same commit. The one number written by hand is the page range, which is a printed
artefact rather than a computed one - tests/test_kundli_report_page.py pins the rest against the
builders.

WHAT IT MUST NOT DO is show pages of the free PDF as though they were pages of the paid book. The
only sample images checked in are from the free chart PDF (app/static/img/sample/{lang}-free-N.webp),
so they are labelled as exactly that: a look at the typesetting and the language, not a preview of
the thing being sold. A misleading preview is the one thing that would make this page worse than no
page.
"""

from __future__ import annotations

#: What the reader gets, part by part. The LABELS mirror app/ai/book.py's parts A-H; the text here is
#: what a buyer needs to decide, not the brief the model is given.
PARTS: dict[str, tuple[tuple[str, str], ...]] = {
    "en": (
        ("At a glance",
         "One page you take in within a minute: your ascendant, Moon sign and nakshatra, the dasha "
         "running right now, and the three things this chart is most clearly about."),
        ("What your chart is",
         "The reference section - every planet with its sign, house, nakshatra and dignity, plus the "
         "Navamsa (D9) that traditional reading uses for marriage and for the deeper promise of the "
         "chart."),
        ("Who this reads as",
         "Three chapters on nature and mind, drive and relating, and work, money and health - read "
         "from the placements rather than from your sun sign."),
        ("Your years, in real dates",
         "Every Vimshottari period over the next twenty years with actual calendar dates: the year "
         "you are in now, then year by year, then in five-year blocks to the 2040s. What each period "
         "asks of you, and what it tends to bring."),
        ("One reading per pillar",
         "Career, money, marriage, health, education, and family and property - a focused chapter "
         "each, with the houses and periods that each one rests on."),
        ("Doshas, remedies and your stone",
         "Mangal dosha and sade sati answered plainly for your chart - present or not, which phase, "
         "and the dates - plus the other classical doshas and the gemstone this chart indicates."),
        ("The year-by-year table",
         "The whole timeline as one scannable table, so you can find a year without reading the "
         "chapter it sits in."),
        ("An honest closing",
         "This chart's real strength, the habits that would most repay you, and no promises."),
    ),
    "hi": (
        ("एक नज़र में",
         "एक पन्ना जो मिनट भर में समझ आ जाए: आपका लग्न, चंद्र राशि और नक्षत्र, अभी चल रही दशा, और यह "
         "कुंडली सबसे स्पष्ट रूप से जिन तीन बातों की है वे।"),
        ("आपकी कुंडली क्या है",
         "संदर्भ खंड - हर ग्रह अपनी राशि, भाव, नक्षत्र और बल के साथ, और नवमांश (D9) भी, जिसे परंपरा "
         "विवाह और कुंडली के गहरे वचन के लिए देखती है।"),
        ("यह कुंडली किसे दर्शाती है",
         "तीन अध्याय - स्वभाव और मन, प्रेरणा और संबंध, तथा कार्य, धन और स्वास्थ्य - सूर्य राशि से नहीं, "
         "ग्रहस्थिति से पढ़े गए।"),
        ("आपके वर्ष, असली तारीखों में",
         "आने वाले बीस वर्षों की हर विंशोत्तरी अवधि असली कैलेंडर तारीखों के साथ: पहले यह वर्ष, फिर "
         "वर्ष-दर-वर्ष, फिर 2040 के दशक तक पाँच-वर्षीय खंडों में। हर अवधि क्या मांगती है और क्या लाती है।"),
        ("जीवन के हर क्षेत्र पर एक अध्याय",
         "करियर, धन, विवाह, स्वास्थ्य, शिक्षा, और परिवार व संपत्ति - हर एक पर अलग अध्याय, उन भावों और "
         "अवधियों के साथ जिन पर वह आधारित है।"),
        ("दोष, उपाय और आपका रत्न",
         "मंगल दोष और शनि की साढ़े साती आपकी कुंडली के लिए साफ़ शब्दों में - है या नहीं, कौन सा चरण, और "
         "तारीखें - साथ ही अन्य शास्त्रीय दोष और इस कुंडली के लिए संकेतित रत्न।"),
        ("वर्ष-दर-वर्ष तालिका",
         "पूरी समयरेखा एक तालिका में, ताकि कोई वर्ष पूरा अध्याय पढ़े बिना मिल जाए।"),
        ("एक ईमानदार समापन",
         "इस कुंडली की असली शक्ति, वे आदतें जो सबसे अधिक फल देंगी, और कोई वादा नहीं।"),
    ),
    "mr": (
        ("एका नजरेत",
         "मिनिटात समजणारे एक पान: तुमचे लग्न, चंद्रराशी आणि नक्षत्र, आत्ता चालू असलेली दशा, आणि ही "
         "कुंडली सर्वात स्पष्टपणे ज्या तीन गोष्टींची आहे त्या."),
        ("तुमची कुंडली काय आहे",
         "संदर्भ विभाग - प्रत्येक ग्रह त्याची राशी, भाव, नक्षत्र आणि बल यांसह, आणि नवमांश (D9) देखील, "
         "जो परंपरा विवाहासाठी आणि कुंडलीच्या खोल वचनासाठी पाहते."),
        ("ही कुंडली कोणाची वाटते",
         "तीन प्रकरणे - स्वभाव आणि मन, प्रेरणा आणि नातेसंबंध, आणि काम, पैसा व आरोग्य - सूर्यराशीवरून "
         "नाही, ग्रहस्थितीवरून वाचलेली."),
        ("तुमची वर्षे, खऱ्या तारखांसह",
         "पुढील वीस वर्षांतील प्रत्येक विंशोत्तरी कालावधी खऱ्या कॅलेंडर तारखांसह: आधी हे वर्ष, मग "
         "वर्षानुवर्ष, मग 2040 च्या दशकापर्यंत पाच-वर्षांच्या टप्प्यांत. प्रत्येक कालावधी काय मागतो आणि "
         "काय आणतो."),
        ("आयुष्याच्या प्रत्येक अंगावर एक प्रकरण",
         "करिअर, पैसा, विवाह, आरोग्य, शिक्षण, आणि कुटुंब व मालमत्ता - प्रत्येकावर स्वतंत्र प्रकरण, ते "
         "ज्या भावांवर आणि कालावधींवर आधारित आहे त्यांसह."),
        ("दोष, उपाय आणि तुमचा रत्न",
         "मंगळ दोष आणि शनीची साडेसाती तुमच्या कुंडलीसाठी स्पष्ट शब्दांत - आहे की नाही, कोणता टप्पा, "
         "आणि तारखा - तसेच इतर शास्त्रीय दोष आणि या कुंडलीसाठी सूचित रत्न."),
        ("वर्षनिहाय तक्ता",
         "संपूर्ण कालरेखा एका तक्त्यात, म्हणजे एखादे वर्ष अख्खे प्रकरण न वाचता सापडते."),
        ("एक प्रामाणिक समारोप",
         "या कुंडलीची खरी ताकद, सर्वाधिक फळ देणाऱ्या सवयी, आणि कोणतेही वचन नाही."),
    ),
}

COPY: dict[str, dict] = {
    "en": {
        "title": "Detailed Kundli Report - Rs {price} Full Kundali Report PDF",
        "meta": ("Detailed kundli report from your real Swiss Ephemeris chart: {chapters} chapters, "
                 "your dasha years in real dates, doshas and remedies. Rs {price}, PDF by e-mail."),

        # THE BUY BOX, above the fold. The proprietor's audit of 5 December: this page was a wall of
        # text whose only button was "cast your free kundli", with the price and the offer somewhere
        # below. These lines are the box - what it costs, what the offer is called and when it ends,
        # how soon the PDF arrives, and what happens if it goes wrong.
        #
        # THE DELIVERY NUMBER IS MEASURED, not written here: {ready_minutes} comes from the ninetieth
        # percentile of real paid orders (app/payments/ready_time.py). Competitors promise 3 to 72
        # hours, so this is the strongest true thing on the page - which is exactly why it must not be
        # a number somebody typed once and left.
        "buy_heading": "The detailed report",
        "buy_ready": "PDF ready in about {ready_minutes} minutes, by e-mail and download.",
        # THE SAME LINE WHILE REPORTS ARE BEING WRITTEN. Decision: say "usually about Y, right now
        # about X" rather than one number that is quietly the wrong one. Both figures come from the
        # same quote - `per_report_minutes` is the measured time for one report, `minutes` is what
        # this one would take with the work already in hand - so they cannot disagree.
        #
        # NO QUEUE POSITION, deliberately: "right now about X" is a time, and a reader cannot turn it
        # into "you are Nth in line". The order page may name how many OTHER reports are being written
        # because that is company rather than rank; before paying, a bare time is the honest minimum.
        "buy_ready_busy": "Usually about {usual_minutes} minutes; right now about {ready_minutes}, by e-mail and download.",
        # A refund promise is only worth printing if it is the one actually honoured, so it names the
        # three cases the proprietor decided: our error, a failed report, an empty report.
        "buy_refund": "Our error, a failed report or an empty report: full refund.",
        "buy_how": "How this is calculated",
        # WHY THE BUTTON GOES TO THE FREE FORM AND NOT TO CHECKOUT. The report is written from one
        # specific birth chart, so until a chart exists there is nothing to generate and nothing to
        # charge for: a Buy button here would open a payment that could not complete. The box shows
        # the price and the offer, and the button takes the reader to the one path that finishes.
        "buy_cta": "Enter your birth details",
        "buy_cta_note": "Free chart first - the report is offered on your own chart, and you pay then.",
        "h1": "Detailed Kundli Report",
        "lede": ("A complete kundali report written from your own birth chart - not a sun-sign "
                 "booklet. {parts} parts, {chapters} chapters, and every planetary position and "
                 "dasha date computed with the Swiss Ephemeris before a word is written."),
        "inside_heading": "What is inside the report",
        "timeline_heading": "Your dasha years, in real calendar dates",
        "timeline_body": ("This is the part people keep. Every Vimshottari mahadasha and antardasha "
                          "over the next twenty years is printed with its real start and end dates - "
                          "the year you are in now in detail, the following years one by one, and "
                          "then five-year blocks into the 2040s. A lifetime kundli is only useful if "
                          "you can find the year you are worried about, so there is a year-by-year "
                          "table as well."),
        "sample_heading": "See the typesetting first",
        "sample_body": ("These are pages from our FREE kundli PDF, not from the paid report - we "
                        "would rather show you something real than a mock-up of what you are "
                        "buying. They tell you how we typeset, how we write, and what the language "
                        "reads like."),
        "how_heading": "How to get yours",
        "how_body": ("Cast your kundli first - it is free and takes a minute. The report is built "
                     "from that exact chart, so the button appears once your birth details are in. "
                     "You pay Rs {price} once; the PDF is e-mailed to you and stays on your orders "
                     "page to download again."),
        "cta": "Cast your free kundli",
        "price_heading": "Rs {price}, once",
        "price_body": ("One payment, no subscription. The price includes GST. If the report cannot "
                       "be produced from the details you give, you are not charged for it."),
        "faqs": (
            ("What exactly is a detailed kundli report?",
             "It is a {chapters}-chapter PDF written from your own birth chart: your planets by sign, "
             "house and nakshatra, your Navamsa, readings on career, money, marriage, health, "
             "education and family, your doshas and their remedies, and your Vimshottari dasha "
             "periods for the next twenty years with real calendar dates."),
            ("How is this different from the free kundli?",
             "The free kundli gives you the chart itself - positions, dasha dates, mangal dosha and "
             "sade sati - and a short PDF. The detailed report is the reading: {parts} parts and "
             "{chapters} chapters that interpret those same numbers, including a chapter for each "
             "pillar of life and a year-by-year timeline."),
            ("Is the kundali report accurate?",
             "Every position and date in it is computed with the Swiss Ephemeris and the Lahiri "
             "ayanamsa - the standard professional software uses - so the astronomy is exact. The "
             "interpretation is traditional Vedic reading of those numbers, which is a matter of "
             "śāstra and judgement rather than arithmetic."),
            ("Do I need my exact birth time?",
             "For this report, yes. The ascendant, the houses and all the dasha dates depend on the "
             "clock time, and a wrong hour moves them. If you do not know your time, use the free "
             "tools that work without it rather than buying a report built on a guess."),
            ("What if I do not know my birth time?",
             "Our chart without a birth time reads your Moon sign, your nakshatra and Jupiter's "
             "transit from the Moon, which do not need an hour. It is free. We would rather you "
             "used that than paid for houses we had to invent."),
            ("How long is the report, and what language?",
             "Roughly 35 to 45 printed pages, in English, Hindi or Marathi - whichever you order it "
             "in. The whole report is written in that language, not translated afterwards."),
            ("How soon do I get it?",
             "It is generated after payment and e-mailed as a PDF, usually within a few minutes. It "
             "also stays on your orders page, so you can download it again whenever you like."),
            ("Can I get a complete life kundali for someone else?",
             "Yes - enter their birth details instead of yours. You need their date, time and place "
             "of birth. The report never carries anything but what you enter."),
            ("Is my birth data kept private?",
             "Your details are used to compute the chart and write the report, and nothing else. "
             "Your name is never sent to the AI that writes the interpretation."),
            ("What does the report NOT do?",
             "It does not predict death, serious illness or accidents, and it does not prescribe "
             "expensive rituals or stones you must buy from us. For health, legal or financial "
             "decisions it tells you to see a qualified professional."),
        ),
    },
    "hi": {
        "title": "विस्तृत कुंडली रिपोर्ट - ₹{price} में पूरी कुंडली रिपोर्ट PDF",
        "meta": ("आपकी असली स्विस एफेमेरिस कुंडली से बनी विस्तृत कुंडली रिपोर्ट: {chapters} अध्याय, "
                 "असली तारीखों में दशा वर्ष, दोष और उपाय। ₹{price}, PDF ई-मेल पर।"),

        "buy_heading": "विस्तृत रिपोर्ट",
        "buy_ready": "पीडीएफ़ लगभग {ready_minutes} मिनट में - ई-मेल पर और डाउनलोड से।",
        "buy_ready_busy": "आम तौर पर लगभग {usual_minutes} मिनट; अभी लगभग {ready_minutes} मिनट - ई-मेल पर और डाउनलोड से।",
        "buy_refund": "हमारी ग़लती, रिपोर्ट बनने में चूक या ख़ाली रिपोर्ट: पूरा पैसा वापस।",
        "buy_how": "गणना कैसे होती है",
        "buy_cta": "जन्म विवरण भरें",
        "buy_cta_note": "पहले मुफ़्त कुंडली - रिपोर्ट आपकी ही कुंडली पर दी जाती है, पैसा उसके बाद।",
        "h1": "विस्तृत कुंडली रिपोर्ट",
        "lede": ("आपकी अपनी जन्म कुंडली से लिखी गई पूरी कुंडली रिपोर्ट - सूर्य राशि की पुस्तिका नहीं। "
                 "{parts} भाग, {chapters} अध्याय, और एक शब्द लिखने से पहले हर ग्रहस्थिति और दशा तारीख "
                 "स्विस एफेमेरिस से गणित की जाती है।"),
        "inside_heading": "रिपोर्ट में क्या है",
        "timeline_heading": "आपके दशा वर्ष, असली कैलेंडर तारीखों में",
        "timeline_body": ("यही हिस्सा लोग सहेज कर रखते हैं। आने वाले बीस वर्षों की हर विंशोत्तरी महादशा और "
                          "अंतर्दशा असली आरंभ और अंत तारीखों के साथ छपी होती है - पहले यह वर्ष विस्तार से, "
                          "फिर आगे के वर्ष एक-एक, और फिर 2040 के दशक तक पाँच-वर्षीय खंडों में। लाइफटाइम "
                          "कुंडली तभी काम की है जब जिस वर्ष की चिंता हो वह मिल जाए, इसलिए एक वर्ष-दर-वर्ष "
                          "तालिका भी है।"),
        "sample_heading": "पहले छपाई देख लीजिए",
        "sample_body": ("ये हमारे मुफ़्त कुंडली PDF के पन्ने हैं, सशुल्क रिपोर्ट के नहीं - हम आपको जो "
                        "बेच रहे हैं उसका नक़ली नमूना दिखाने से बेहतर है कुछ असली दिखाना। इनसे पता चलता है "
                        "कि हम कैसे छापते हैं, कैसे लिखते हैं और भाषा कैसी है।"),
        "how_heading": "कैसे मिलेगी",
        "how_body": ("पहले अपनी कुंडली बनाइए - यह मुफ़्त है और एक मिनट लेती है। रिपोर्ट उसी कुंडली से बनती "
                     "है, इसलिए बटन तब दिखता है जब आपका जन्म विवरण भर जाता है। ₹{price} एक बार देते हैं; "
                     "PDF ई-मेल पर आती है और आपके ऑर्डर पेज पर रहती है।"),
        "cta": "अपनी मुफ़्त कुंडली बनाइए",
        "price_heading": "₹{price}, एक बार",
        "price_body": ("एक ही भुगतान, कोई सदस्यता नहीं। कीमत में GST शामिल है। यदि आपके दिए विवरण से "
                       "रिपोर्ट नहीं बन पाती, तो उसका शुल्क नहीं लिया जाता।"),
        "faqs": (
            ("विस्तृत कुंडली रिपोर्ट में क्या होता है?",
             "यह {chapters} अध्यायों की PDF है जो आपकी अपनी जन्म कुंडली से लिखी जाती है: राशि, भाव और "
             "नक्षत्र के साथ आपके ग्रह, आपका नवमांश, करियर, धन, विवाह, स्वास्थ्य, शिक्षा और परिवार पर "
             "विवेचन, आपके दोष और उपाय, और आने वाले बीस वर्षों की विंशोत्तरी दशाएँ असली तारीखों के साथ।"),
            ("यह मुफ़्त कुंडली से कैसे अलग है?",
             "मुफ़्त कुंडली आपको कुंडली स्वयं देती है - ग्रहस्थिति, दशा तारीखें, मंगल दोष और साढ़े साती - "
             "और एक छोटी PDF। विस्तृत रिपोर्ट उसका विवेचन है: {parts} भाग और {chapters} अध्याय, जिनमें "
             "जीवन के हर क्षेत्र पर एक अध्याय और वर्ष-दर-वर्ष समयरेखा शामिल है।"),
            ("कुंडली रिपोर्ट कितनी सही होती है?",
             "इसमें हर स्थिति और तारीख स्विस एफेमेरिस और लाहिरी अयनांश से गणित होती है - वही मानक जो "
             "पेशेवर सॉफ़्टवेयर इस्तेमाल करते हैं - इसलिए खगोलीय गणना सटीक है। विवेचन उन्हीं अंकों का "
             "पारंपरिक वैदिक पाठ है, जो गणित नहीं, शास्त्र और विवेक का विषय है।"),
            ("क्या सही जन्म समय ज़रूरी है?",
             "इस रिपोर्ट के लिए हाँ। लग्न, भाव और सारी दशा तारीखें घड़ी के समय पर निर्भर करती हैं, और "
             "ग़लत घंटा उन्हें हिला देता है। समय पता न हो तो अनुमान पर बनी रिपोर्ट खरीदने के बजाय वे "
             "मुफ़्त साधन इस्तेमाल कीजिए जो बिना समय काम करते हैं।"),
            ("जन्म समय पता न हो तो?",
             "बिना समय वाली हमारी कुंडली आपकी चंद्र राशि, नक्षत्र और चंद्र से गुरु का गोचर पढ़ती है, "
             "जिनके लिए घंटे की ज़रूरत नहीं। यह मुफ़्त है। हमें अच्छा लगेगा कि आप वही इस्तेमाल करें, "
             "बजाय उन भावों के पैसे देने के जो हमें गढ़ने पड़ते।"),
            ("रिपोर्ट कितनी लंबी होती है, किस भाषा में?",
             "लगभग 35 से 45 छपे पन्ने, हिन्दी, English या मराठी में - जिसमें आप मंगवाएँ। पूरी रिपोर्ट "
             "उसी भाषा में लिखी जाती है, बाद में अनुवाद नहीं की जाती।"),
            ("कितनी देर में मिलती है?",
             "भुगतान के बाद बनती है और PDF के रूप में ई-मेल होती है, आम तौर पर कुछ मिनटों में। यह आपके "
             "ऑर्डर पेज पर भी रहती है, इसलिए जब चाहें फिर डाउनलोड कर सकते हैं।"),
            ("किसी और की कुंडली रिपोर्ट बनवा सकते हैं?",
             "हाँ - अपने बजाय उनका जन्म विवरण भरिए। उनकी तारीख, समय और जन्म स्थान चाहिए। रिपोर्ट में "
             "आपके भरे विवरण के अलावा कुछ नहीं जाता।"),
            ("मेरा जन्म विवरण सुरक्षित रहता है?",
             "आपका विवरण कुंडली गणित करने और रिपोर्ट लिखने के लिए इस्तेमाल होता है, और किसी काम में "
             "नहीं। विवेचन लिखने वाले AI को आपका नाम कभी नहीं भेजा जाता।"),
            ("रिपोर्ट क्या नहीं करती?",
             "यह मृत्यु, गंभीर बीमारी या दुर्घटना का भविष्य नहीं बताती, और न ही महंगे अनुष्ठान या हमसे "
             "ख़रीदने वाले रत्न बताती है। स्वास्थ्य, कानूनी या आर्थिक निर्णयों के लिए यह योग्य व्यक्ति "
             "से मिलने को कहती है।"),
        ),
    },
    "mr": {
        "title": "सविस्तर कुंडली अहवाल - ₹{price} मध्ये संपूर्ण कुंडली अहवाल PDF",
        "meta": ("तुमच्या खऱ्या स्विस एफेमेरिस कुंडलीवरून सविस्तर कुंडली अहवाल: {chapters} प्रकरणे, "
                 "खऱ्या तारखांसह दशा वर्षे, दोष आणि उपाय. ₹{price}, PDF ई-मेलवर."),

        "buy_heading": "सविस्तर अहवाल",
        "buy_ready": "पीडीएफ सुमारे {ready_minutes} मिनिटांत - ई-मेलवर आणि डाउनलोडने.",
        "buy_ready_busy": "सामान्यपणे सुमारे {usual_minutes} मिनिटे; सध्या सुमारे {ready_minutes} मिनिटे - ई-मेलवर आणि डाउनलोडने.",
        "buy_refund": "आमची चूक, अहवाल तयार न होणे किंवा रिकामा अहवाल: पूर्ण पैसे परत.",
        "buy_how": "गणना कशी होते",
        "buy_cta": "जन्म तपशील भरा",
        "buy_cta_note": "आधी मोफत कुंडली - अहवाल तुमच्याच कुंडलीवर दिला जातो, पैसे त्यानंतर.",
        "h1": "सविस्तर कुंडली अहवाल",
        "lede": ("तुमच्या स्वतःच्या जन्मकुंडलीवरून लिहिलेला संपूर्ण कुंडली अहवाल - सूर्यराशीची पुस्तिका "
                 "नाही. {parts} भाग, {chapters} प्रकरणे, आणि एक शब्द लिहिण्यापूर्वी प्रत्येक ग्रहस्थिती "
                 "व दशा तारीख स्विस एफेमेरिसने गणित केली जाते."),
        "inside_heading": "अहवालात काय आहे",
        "timeline_heading": "तुमची दशा वर्षे, खऱ्या कॅलेंडर तारखांसह",
        "timeline_body": ("हाच भाग लोक जपून ठेवतात. पुढील वीस वर्षांतील प्रत्येक विंशोत्तरी महादशा आणि "
                          "अंतर्दशा खऱ्या सुरुवात-शेवट तारखांसह छापलेली असते - आधी हे वर्ष सविस्तर, मग "
                          "पुढील वर्षे एक-एक, आणि मग 2040 च्या दशकापर्यंत पाच-वर्षांच्या टप्प्यांत. "
                          "लाइफटाइम कुंडली तेव्हाच उपयोगी, जेव्हा काळजी वाटणारे वर्ष सापडते - म्हणून "
                          "वर्षनिहाय तक्ताही आहे."),
        "sample_heading": "आधी छपाई पाहा",
        "sample_body": ("ही आमच्या मोफत कुंडली PDF ची पाने आहेत, सशुल्क अहवालाची नाहीत - तुम्ही जे विकत "
                        "घेत आहात त्याचा खोटा नमुना दाखवण्यापेक्षा काहीतरी खरे दाखवणे आम्हाला योग्य "
                        "वाटते. यावरून आम्ही कसे छापतो, कसे लिहितो आणि भाषा कशी आहे ते कळते."),
        "how_heading": "कसा मिळेल",
        "how_body": ("आधी तुमची कुंडली तयार करा - ती मोफत आहे आणि एक मिनिट घेते. अहवाल त्याच कुंडलीवरून "
                     "बनतो, म्हणून तुमचे जन्मतपशील भरल्यावर बटण दिसते. ₹{price} एकदाच; PDF ई-मेलवर येते "
                     "आणि तुमच्या ऑर्डर पानावर राहते."),
        "cta": "तुमची मोफत कुंडली तयार करा",
        "price_heading": "₹{price}, एकदाच",
        "price_body": ("एकच पेमेंट, वर्गणी नाही. किंमतीत GST समाविष्ट आहे. तुम्ही दिलेल्या तपशिलांवरून "
                       "अहवाल तयार होऊ शकला नाही, तर त्याचे पैसे घेतले जात नाहीत."),
        "faqs": (
            ("सविस्तर कुंडली अहवालात काय असते?",
             "ही {chapters} प्रकरणांची PDF तुमच्या स्वतःच्या जन्मकुंडलीवरून लिहिली जाते: राशी, भाव आणि "
             "नक्षत्रासह तुमचे ग्रह, तुमचा नवमांश, करिअर, पैसा, विवाह, आरोग्य, शिक्षण व कुटुंब यांचे "
             "विवेचन, तुमचे दोष आणि उपाय, आणि पुढील वीस वर्षांच्या विंशोत्तरी दशा खऱ्या तारखांसह."),
            ("हे मोफत कुंडलीपेक्षा वेगळे कसे?",
             "मोफत कुंडली तुम्हाला कुंडली स्वतः देते - ग्रहस्थिती, दशा तारखा, मंगळ दोष आणि साडेसाती - "
             "आणि एक छोटी PDF. सविस्तर अहवाल हे त्याचे विवेचन आहे: {parts} भाग आणि {chapters} प्रकरणे, "
             "ज्यात आयुष्याच्या प्रत्येक अंगावर एक प्रकरण आणि वर्षनिहाय कालरेखा आहे."),
            ("कुंडली अहवाल किती अचूक असतो?",
             "यातील प्रत्येक स्थिती आणि तारीख स्विस एफेमेरिस व लाहिरी अयनांशाने गणित होते - व्यावसायिक "
             "सॉफ्टवेअर वापरते तेच मानक - म्हणून खगोलीय गणित अचूक आहे. विवेचन हे त्याच आकड्यांचे "
             "पारंपरिक वैदिक वाचन आहे, जे गणित नसून शास्त्र व विवेकाचा विषय आहे."),
            ("नेमकी जन्मवेळ लागते का?",
             "या अहवालासाठी हो. लग्न, भाव आणि सर्व दशा तारखा घड्याळाच्या वेळेवर अवलंबून असतात, आणि चुकीचा "
             "तास त्या हलवतो. वेळ माहीत नसेल तर अंदाजावर बनलेला अहवाल विकत घेण्यापेक्षा वेळेशिवाय चालणारी "
             "मोफत साधने वापरा."),
            ("जन्मवेळ माहीत नसेल तर?",
             "वेळेशिवायची आमची कुंडली तुमची चंद्रराशी, नक्षत्र आणि चंद्रापासून गुरूचे भ्रमण वाचते, "
             "ज्यांना तासाची गरज नाही. ती मोफत आहे. आम्हाला आवडेल की तुम्ही तीच वापरावी, आम्हाला "
             "कल्पून काढावे लागणाऱ्या भावांचे पैसे देण्यापेक्षा."),
            ("अहवाल किती मोठा असतो, कोणत्या भाषेत?",
             "सुमारे 35 ते 45 छापील पाने, मराठी, हिंदी किंवा इंग्रजीत - तुम्ही जी मागवाल त्यात. संपूर्ण "
             "अहवाल त्याच भाषेत लिहिला जातो, नंतर भाषांतरित केला जात नाही."),
            ("किती वेळात मिळतो?",
             "पेमेंटनंतर तयार होतो आणि PDF म्हणून ई-मेल केला जातो, सामान्यतः काही मिनिटांत. तो तुमच्या "
             "ऑर्डर पानावरही राहतो, म्हणून हवे तेव्हा पुन्हा डाउनलोड करता येतो."),
            ("दुसऱ्याचा कुंडली अहवाल काढता येतो का?",
             "हो - तुमच्याऐवजी त्यांचे जन्मतपशील भरा. त्यांची तारीख, वेळ आणि जन्मस्थान लागते. अहवालात "
             "तुम्ही भरलेल्या तपशिलांशिवाय काहीही जात नाही."),
            ("माझी जन्मविषयक माहिती सुरक्षित राहते का?",
             "तुमचे तपशील कुंडली गणित करण्यासाठी आणि अहवाल लिहिण्यासाठी वापरले जातात, दुसऱ्या कशासाठी "
             "नाही. विवेचन लिहिणाऱ्या AI कडे तुमचे नाव कधीच पाठवले जात नाही."),
            ("अहवाल काय करत नाही?",
             "तो मृत्यू, गंभीर आजार किंवा अपघाताचे भाकीत करत नाही, आणि महागडे विधी किंवा आमच्याकडून "
             "घ्यायचे रत्न सांगत नाही. आरोग्य, कायदेशीर किंवा आर्थिक निर्णयांसाठी तो पात्र व्यक्तीकडे "
             "जाण्यास सांगतो."),
        ),
    },
}
