"""The "shaadi kab hogi" page: what the chart favours, as periods, never as a date.

THE PROMISE THIS PAGE MAKES IS A NEGATIVE ONE, and it is the whole design. "meri shadi kab hogi" is
asked 50,000 times a month by people who want a date, and a chart cannot give one. What classical
practice times is a supportive PERIOD - a dasha of a lord connected to the seventh house, a Jupiter
transit over it - and periods are what this returns, in the reader's own language, with the reason
beside each one.

Every string that could read as a promise is absent by construction rather than by review: the copy has
no future-tense claim about the reader's life in it, and a test asserts that the words for "will happen",
"guaranteed" and a bare year never appear as a prediction.
"""
from __future__ import annotations

import datetime as dt

from fastapi import Request
from fastapi.responses import HTMLResponse

from app.rashifal.i18n import format_date
from app.web import i18n

COPY = {
    "en": {
        "time_optional_hint": "Do not know the time? Leave it blank and you will get what the date alone settles - your Moon sign, and Jupiter's transits read from it.",
        # THE WEAKER ANSWER. Not a quieter version of the same reading - a different and smaller
        # one, and the page says which parts are missing rather than leaving the reader to assume
        # they were included.
        "wt_heading": "Without a birth time, this is what can be said",
        "wt_missing": "Your birth time decides the lagna, and the lagna decides which house is the "
                      "seventh. So there is no seventh house here, no lord of it, and no dasha "
                      "dates - the Moon moves about thirteen degrees a day, so the dasha balance at "
                      "birth could be out by a year or more. Anything claiming otherwise from a date "
                      "alone is guessing.",
        "wt_moon": "What is settled by the date is your Moon sign: {moon}.",
        "wt_openings": "Jupiter's transits over your Moon sign and the seventh from it",
        "wt_none": "Jupiter does not reach your Moon sign or the seventh from it in the next three "
                   "years.",
        "wt_offer": "A time to within about forty minutes is usually enough to settle the lagna. If "
                    "you know roughly when - \"some time that morning\" - enter the window and the "
                    "full reading follows.",
        "wt_unsafe": "The Moon changed sign on that date, so even the Moon sign depends on the hour. "
                     "Two readings are possible and picking one would be a coin toss, so this page "
                     "will not pick. A birth time, even an approximate window, settles it.",
        "over_house": "the seventh house itself",
        "over_lagna": "your lagna",
        "over_moon": "your Moon sign",
        "over_seventh_from_moon": "the seventh from your Moon sign",
        "faq_heading": "Questions people ask about marriage timing",
        "link_mangal": "Check mangal dosha on your chart",
        "link_matching": "Compare two charts with kundli matching",
        # EIGHT QUESTIONS, and the first one is the page's own premise. This page was 713 words
        # against 1,878 to 3,893 on the four tool pages, which is thin for a query this contested -
        # and every one of these is asked, so the depth is not padding.
        "faqs": (
            ("Can a birth chart give the exact date of marriage?",
             "No, and nothing in this page will. A chart holds the seventh house, its lord, Venus "
             "and Jupiter, and the periods in which tradition reads the matter as more likely to "
             "move. A page that names a day is guessing and dressing the guess as a calculation."),
            ("Why is the seventh house the one that matters?",
             "Counted from the lagna, the seventh is the house of the partner and of any binding "
             "agreement between two people. Its sign, its lord and where that lord sits are what "
             "classical practice reads for marriage - which is why this page needs a birth time, "
             "since the lagna is what the hour decides."),
            ("Which dasha period indicates marriage?",
             "A mahadasha or antardasha of a graha connected to the seventh - its lord, or a lord "
             "of the second or eleventh, or Venus and Jupiter as the significators. When two of "
             "those hold at once the period is read as strongly supportive, which is what the "
             "\"strong\" label above means."),
            ("Does Jupiter's transit bring marriage?",
             "Jupiter takes about a year to cross a sign, so its entry into the seventh house or "
             "over the lagna is an opening of about that length, not a moment. It is listed here "
             "with the date it begins, and it is one indication among several rather than a cause."),
            ("Can marriage be predicted from the date of birth alone?",
             "Then the lagna is unknown, and with it the seventh house and the dasha dates - the "
             "Moon moves about thirteen degrees a day, so the dasha balance at birth could be out "
             "by a year or more. A time to within about forty minutes is usually enough to settle "
             "the lagna; without any time this page cannot honestly do the reading."),
            ("Does mangal dosha delay marriage?",
             "It is read as a difficulty in the seventh rather than a delay in itself, and whether "
             "it applies at all depends on classical cancellations that most pages ignore. The "
             "mangal dosha calculator checks those against the chart instead of ticking a box."),
            ("What is read as late marriage in a chart?",
             "Saturn's involvement with the seventh house or its lord is the usual indication, and "
             "the tradition reads it as slow rather than denied. Late in a chart means later than "
             "the person expected, which is not a number of years."),
            ("Should I check kundli matching before fixing a date?",
             "Yes, and in that order: the match is about two charts together and a muhurat is "
             "about the day. The periods on this page say when the matter is supported; neither "
             "that nor a muhurat is a substitute for comparing the two charts."),
            ("Should the chart decide between a love marriage and an arranged one?",
             "It does not decide, and a page that says your chart \"shows\" a love marriage is selling certainty about the one thing nobody has it about. What the seventh house and its lord describe is the KIND of agreement that suits you - whether you do better with something you arrived at slowly or something you recognised quickly - and that reads the same whether the introduction came from your family or from a friend. Venus well placed is not a prophecy about how you will meet."),
            ("Are there remedies, and do they work?",
             "The traditional ones for a difficult seventh house are the Guru or Venus worship on their own days, the relevant stotra, a gemstone only if the rest of the chart supports it, and in some traditions a kumbh vivah where mangal dosha is heavy. None of them is a guarantee and this site will not say otherwise. What the tradition asks for alongside them is unglamorous and within your control: not marrying in a hurry against advice, meeting the family properly, and settling money and living arrangements before the wedding rather than after it."),
        ),
        "meta": "Marriage prediction by date of birth, honestly: the seventh house, its lord, Venus and Jupiter, and the periods tradition reads as supportive. Not a date.",
        "upsell_heading": "Have the whole chart read, not only the seventh house",
        "upsell_text": "The periods above come from your dasha and from Jupiter. The full reading is 35-45 pages on the whole chart: every year of the next twenty dated, with career, marriage, money and health taken separately, and the seventh house read against the rest of it.",
        "upsell_button": "Get the full reading - Rs {price}",
        "title": "Marriage Prediction by Date of Birth - When Will I Marry?",
        "h1": "When will I get married? Marriage prediction from your birth chart",
        # Doubles as the meta description, which is capped at 230 characters.
        "intro": "A birth chart does not hold a wedding date. It holds the seventh house, its lord, "
                 "Venus and Jupiter, and the periods tradition reads as supportive. This page shows "
                 "those periods and why each is on the list.",
        "honest": "No chart can name the day, and anyone who gives you one is guessing. What follows "
                  "are tendencies and windows.",
        "what_chart_says": "What your chart says about marriage",
        "seventh": "Seventh house", "lord": "Its lord", "karaka": "Significators",
        "in_house": "in house", "occupants": "Planets in the seventh",
        "windows": "Supportive periods in the next three years",
        "strong": "Strongly supportive", "supportive": "Supportive",
        "because": "because", "none": "No strongly supportive dasha period falls in the next three "
                                      "years. That is a statement about timing, not about whether it "
                                      "happens.",
        "transits": "Jupiter's movement",
        "transit_line": "Jupiter enters {sign} on {date}, moving over {over}. It stays about a year, and "
                        "can step back over it once while retrograde.",
        "no_transit": "Jupiter does not reach your seventh house or your lagna in the next three years.",
        "ask": "Ask the AI astrologer about your own chart",
        "form_heading": "Your birth details",
        "mahadasha": "Mahadasha", "antardasha": "Antardasha",
        "mahadasha": "महादशा", "antardasha": "अंतर्दशा",
        "mahadasha": "महादशा", "antardasha": "अंतर्दशा",
        "caveat": "Astrology is a traditional, faith-based practice. Use this alongside your own "
                  "judgement, never instead of it.",
    },
    "hi": {
        "time_optional_hint": "समय नहीं पता? खाली छोड़ दीजिए और जो केवल तारीख़ से तय है वह मिलेगा - आपकी चंद्र राशि, और उससे पढ़ा गया गुरु का गोचर।",
        "wt_heading": "जन्म समय के बिना इतना कहा जा सकता है",
        "wt_missing": "जन्म समय से लग्न तय होता है, और लग्न से यह तय होता है कि सातवाँ भाव कौन-सा "
                      "है। इसलिए यहाँ सातवाँ भाव नहीं है, उसका स्वामी नहीं है, और दशा की तारीख़ें "
                      "भी नहीं - चंद्रमा दिन में लगभग तेरह अंश चलते हैं, इसलिए जन्म के समय की दशा "
                      "एक साल या उससे अधिक आगे-पीछे हो सकती है। केवल तारीख़ से इससे ज़्यादा बताने "
                      "वाला अनुमान लगा रहा है।",
        "wt_moon": "तारीख़ से जो तय है वह आपकी चंद्र राशि है: {moon}।",
        "wt_openings": "आपकी चंद्र राशि और उससे सातवें भाव पर गुरु का गोचर",
        "wt_none": "अगले तीन वर्षों में गुरु आपकी चंद्र राशि या उससे सातवें भाव में नहीं पहुँचते।",
        "wt_offer": "लगभग चालीस मिनट के भीतर का समय आमतौर पर लग्न तय कर देता है। अगर मोटे तौर पर "
                    "पता है - \"सुबह कभी\" - तो वह अवधि डालिए और पूरी पढ़ाई मिल जाएगी।",
        "wt_unsafe": "उस तारीख़ को चंद्रमा ने राशि बदली थी, इसलिए चंद्र राशि भी समय पर निर्भर है। "
                     "दो पढ़ाइयाँ संभव हैं और किसी एक को चुनना सिक्का उछालना होगा, तो यह पृष्ठ "
                     "चुनेगा नहीं। जन्म समय, अनुमानित अवधि भी, इसे तय कर देता है।",
        "over_house": "सातवें भाव पर से",
        "over_lagna": "आपके लग्न पर से",
        "over_moon": "आपकी चंद्र राशि पर से",
        "over_seventh_from_moon": "आपकी चंद्र राशि से सातवें भाव पर से",
        "faq_heading": "विवाह के समय पर पूछे जाने वाले प्रश्न",
        "link_mangal": "अपनी कुंडली में मंगल दोष जाँचिए",
        "link_matching": "कुंडली मिलान से दो कुंडलियों की तुलना कीजिए",
        "faqs": (
            ("क्या जन्म कुंडली विवाह की ठीक तारीख़ बता सकती है?",
             "नहीं, और इस पृष्ठ पर कुछ भी ऐसा नहीं करेगा। कुंडली में सातवाँ भाव, उसका स्वामी, शुक्र "
             "और गुरु होते हैं, और वे अवधियाँ जिनमें परंपरा इस बात को आगे बढ़ने के लिए अधिक अनुकूल "
             "मानती है। जो पृष्ठ दिन बताता है वह अनुमान लगा रहा है और उसे गणना का रूप दे रहा है।"),
            ("सातवाँ भाव ही क्यों अहम है?",
             "लग्न से गिनने पर सातवाँ भाव जीवनसाथी का और दो लोगों के बीच किसी बंधन का भाव है। उसकी "
             "राशि, उसका स्वामी और वह स्वामी कहाँ बैठा है - शास्त्रीय परंपरा विवाह के लिए यही "
             "पढ़ती है। इसी कारण इस पृष्ठ को जन्म समय चाहिए, क्योंकि लग्न समय से ही तय होता है।"),
            ("कौन-सी दशा विवाह का संकेत देती है?",
             "सातवें भाव से जुड़े ग्रह की महादशा या अंतरदशा - उसका स्वामी, या दूसरे-ग्यारहवें का "
             "स्वामी, या कारक के रूप में शुक्र और गुरु। जब इनमें दो एक साथ हों तो उस अवधि को "
             "विशेष अनुकूल माना जाता है, और ऊपर \"प्रबल\" का यही अर्थ है।"),
            ("क्या गुरु का गोचर विवाह कराता है?",
             "गुरु एक राशि पार करने में लगभग एक साल लेते हैं, इसलिए उनका सातवें भाव में या लग्न पर "
             "आना उतनी ही लंबी खिड़की है, कोई क्षण नहीं। यहाँ वह आरंभ की तारीख़ के साथ दी गई है, "
             "और वह कई संकेतों में से एक है, कारण नहीं।"),
            ("क्या केवल जन्म तिथि से विवाह का समय बताया जा सकता है?",
             "तब लग्न अज्ञात रहता है, और उसके साथ सातवाँ भाव और दशा की तारीख़ें भी - चंद्रमा दिन "
             "में लगभग तेरह अंश चलते हैं, इसलिए जन्म के समय की दशा एक साल या उससे अधिक आगे-पीछे "
             "हो सकती है। लगभग चालीस मिनट के भीतर का समय आमतौर पर लग्न तय कर देता है; बिना किसी "
             "समय के यह पृष्ठ ईमानदारी से यह पढ़ाई नहीं कर सकता।"),
            ("क्या मंगल दोष विवाह में देरी कराता है?",
             "उसे देरी के रूप में नहीं, सातवें भाव की एक कठिनाई के रूप में पढ़ा जाता है, और वह "
             "लागू होता है या नहीं यह शास्त्रीय परिहारों पर निर्भर करता है जिन्हें अधिकतर पृष्ठ "
             "छोड़ देते हैं। मंगल दोष कैलकुलेटर उन्हें कुंडली पर जाँचता है, खाना नहीं भरता।"),
            ("कुंडली में देर से विवाह किससे पढ़ा जाता है?",
             "सातवें भाव या उसके स्वामी के साथ शनि का संबंध सामान्य संकेत है, और परंपरा उसे मना "
             "नहीं, धीमा मानती है। कुंडली में 'देर' का अर्थ व्यक्ति की अपेक्षा से देर है, कोई "
             "वर्षों की संख्या नहीं।"),
            ("तारीख़ तय करने से पहले कुंडली मिलान देखना चाहिए?",
             "हाँ, और इसी क्रम में: मिलान दो कुंडलियों के बारे में है और मुहूर्त दिन के बारे में। "
             "इस पृष्ठ की अवधियाँ बताती हैं कि बात कब अनुकूल है; न वह और न मुहूर्त दोनों "
             "कुंडलियों की तुलना की जगह ले सकता है।"),
            ("प्रेम विवाह या अरेंज्ड - यह कुंडली तय करती है?",
             "तय नहीं करती, और जो पृष्ठ कहता है कि आपकी कुंडली प्रेम विवाह \"दिखाती\" है वह उसी एक बात पर निश्चितता बेच रहा है जिस पर किसी को नहीं है। सातवाँ भाव और उसका स्वामी यह बताते हैं कि आपको किस तरह का बंधन सूट करता है - धीरे-धीरे बनी बात या पहली पहचान में बनी बात - और यह उतना ही सच रहता है चाहे परिचय परिवार से हुआ हो या दोस्त से। शुक्र का अच्छा होना इस बात की भविष्यवाणी नहीं है कि मुलाक़ात कैसे होगी।"),
            ("उपाय हैं, और क्या वे काम करते हैं?",
             "कठिन सातवें भाव के परंपरागत उपाय हैं - अपने दिनों पर गुरु या शुक्र की उपासना, संबंधित स्तोत्र, रत्न केवल तब जब शेष कुंडली उसका समर्थन करे, और जहाँ मंगल दोष भारी हो वहाँ कुछ परंपराओं में कुंभ विवाह। यह साइट इनमें किसी को गारंटी नहीं कहेगी, क्योंकि कोई गारंटी नहीं है। परंपरा इनके साथ जो माँगती है वह सीधा है और आपके हाथ में है: सलाह के विरुद्ध जल्दबाज़ी में विवाह न करना, परिवार से ठीक से मिलना, और पैसे तथा रहने की व्यवस्था विवाह के बाद नहीं, पहले तय कर लेना।"),
        ),
        "meta": "जन्म तिथि से विवाह का समय: सातवाँ भाव, उसका स्वामी, शुक्र और गुरु, और परंपरा जिन अवधियों को अनुकूल मानती है। अवधियाँ, कोई तारीख़ नहीं।",
        "upsell_heading": "पूरी कुंडली पढ़वाइए, केवल सातवाँ भाव नहीं",
        "upsell_text": "ऊपर दी अवधियाँ आपकी दशा और गुरु से निकली हैं। पूरी रिपोर्ट 35-45 पन्नों की है और पूरी कुंडली पर है: अगले बीस साल का साल-दर-साल हिसाब, करियर, विवाह, धन तथा स्वास्थ्य अलग-अलग, और सातवाँ भाव बाक़ी कुंडली के सामने रखकर।",
        "upsell_button": "पूरी रिपोर्ट लें - रु {price}",
        "title": "जन्म तिथि से विवाह का समय - मेरी शादी कब होगी?",
        "h1": "मेरी शादी कब होगी? जन्म तिथि से विवाह का समय",
        "intro": "कुंडली में शादी की तारीख़ नहीं लिखी होती। उसमें सातवाँ भाव, उसका स्वामी, शुक्र और गुरु "
                 "होते हैं, और वे समय होते हैं जिनमें परंपरा इन्हें बल में मानती है। यह पन्ना वही समय "
                 "दिखाता है, और हर एक के साथ कारण भी।",
        "honest": "कोई कुंडली दिन नहीं बता सकती, और जो बता दे वह अनुमान लगा रहा है। आगे जो है वह "
                  "प्रवृत्तियाँ और समय-खिड़कियाँ हैं।",
        "what_chart_says": "आपकी कुंडली विवाह के बारे में क्या कहती है",
        "seventh": "सातवाँ भाव", "lord": "भावेश", "karaka": "कारक",
        "in_house": "भाव में", "occupants": "सातवें भाव में ग्रह",
        "windows": "अगले तीन साल के अनुकूल समय",
        "strong": "विशेष अनुकूल", "supportive": "अनुकूल",
        "because": "क्योंकि", "none": "अगले तीन साल में कोई विशेष अनुकूल दशा नहीं पड़ती। यह समय के बारे "
                                      "में कथन है, इस बारे में नहीं कि विवाह होगा या नहीं।",
        "transits": "गुरु का गोचर",
        "transit_line": "गुरु {date} को {sign} में आते हैं, {over} होकर। वे लगभग एक वर्ष रहते हैं, "
                        "और वक्री होकर एक बार लौट भी सकते हैं।",
        "no_transit": "अगले तीन साल में गुरु आपके सातवें भाव या लग्न तक नहीं पहुँचते।",
        "ask": "अपनी कुंडली के बारे में AI ज्योतिषी से पूछिए",
        "form_heading": "आपका जन्म विवरण",
        "caveat": "ज्योतिष एक पारंपरिक, आस्था-आधारित विद्या है। इसे अपने विवेक के साथ देखिए, उसकी जगह नहीं।",
        "mahadasha": "महादशा", "antardasha": "अंतर्दशा",
    },
    "mr": {
        "time_optional_hint": "वेळ माहीत नाही? रिकामे ठेवा आणि केवळ तारखेवरून निश्चित असलेले मिळेल - तुमची चंद्ररास, आणि तिपासून वाचलेले गुरूचे भ्रमण.",
        "wt_heading": "जन्मवेळेशिवाय इतके सांगता येते",
        "wt_missing": "जन्मवेळेवरून लग्न ठरते, आणि लग्नावरून कोणते स्थान सातवे आहे ते ठरते. म्हणून "
                      "येथे सातवे स्थान नाही, त्याचा स्वामी नाही, आणि दशेच्या तारखाही नाहीत - चंद्र "
                      "दिवसाला सुमारे तेरा अंश चालतो, म्हणून जन्मावेळची दशा वर्ष किंवा अधिक "
                      "मागे-पुढे असू शकते. केवळ तारखेवरून यापेक्षा जास्त सांगणारा अंदाज बांधत आहे.",
        "wt_moon": "तारखेवरून निश्चित असलेली गोष्ट म्हणजे तुमची चंद्ररास: {moon}.",
        "wt_openings": "तुमच्या चंद्रराशीवर आणि तिपासून सातव्या स्थानावर गुरूचे भ्रमण",
        "wt_none": "पुढील तीन वर्षांत गुरू तुमच्या चंद्रराशीत किंवा तिपासून सातव्या स्थानात येत नाही.",
        "wt_offer": "सुमारे चाळीस मिनिटांच्या आतली वेळ सामान्यतः लग्न ठरवते. ढोबळमानाने माहीत असेल "
                    "तर - \"सकाळी कधीतरी\" - तो कालावधी टाका आणि संपूर्ण वाचन मिळेल.",
        "wt_unsafe": "त्या तारखेला चंद्राने रास बदलली होती, म्हणून चंद्ररासही वेळेवर अवलंबून आहे. "
                     "दोन वाचने शक्य आहेत आणि एक निवडणे म्हणजे नाणेफेक, म्हणून हे पान निवडणार नाही. "
                     "जन्मवेळ, अंदाजे कालावधी असली तरी, ते ठरवते.",
        "over_house": "सातव्या स्थानावरून",
        "over_lagna": "तुमच्या लग्नावरून",
        "over_moon": "तुमच्या चंद्रराशीवरून",
        "over_seventh_from_moon": "तुमच्या चंद्रराशीपासून सातव्या स्थानावरून",
        "faq_heading": "विवाहाच्या वेळेबद्दल विचारले जाणारे प्रश्न",
        "link_mangal": "तुमच्या पत्रिकेत मंगळ दोष तपासा",
        "link_matching": "पत्रिका जुळवणीने दोन पत्रिकांची तुलना करा",
        "faqs": (
            ("जन्मपत्रिका विवाहाची नेमकी तारीख सांगू शकते का?",
             "नाही, आणि या पानावर तसे काहीही होणार नाही. पत्रिकेत सातवे स्थान, त्याचा स्वामी, "
             "शुक्र आणि गुरू असतात, आणि परंपरा जी कालखंड या गोष्टीला अधिक अनुकूल मानते ते. ज्या "
             "पानावर दिवस सांगितला जातो ते अंदाज बांधून त्याला गणिताचे रूप देत असते."),
            ("सातवे स्थान का महत्त्वाचे?",
             "लग्नापासून मोजले तर सातवे स्थान जोडीदाराचे आणि दोन माणसांमधील कोणत्याही बंधनाचे "
             "स्थान आहे. त्याची रास, त्याचा स्वामी आणि तो स्वामी कुठे आहे - शास्त्रीय परंपरा "
             "विवाहासाठी हेच वाचते. म्हणूनच या पानाला जन्मवेळ लागते, कारण लग्न वेळेवरूनच ठरते."),
            ("कोणती दशा विवाहाचे संकेत देते?",
             "सातव्या स्थानाशी संबंधित ग्रहाची महादशा किंवा अंतर्दशा - त्याचा स्वामी, किंवा "
             "दुसऱ्या-अकराव्याचा स्वामी, किंवा कारक म्हणून शुक्र आणि गुरू. यांपैकी दोन एकाच वेळी "
             "असतील तर तो कालखंड विशेष अनुकूल मानला जातो, आणि वरील \"प्रबल\" याचाच अर्थ आहे."),
            ("गुरूचे भ्रमण विवाह घडवते का?",
             "गुरूला एक रास ओलांडायला सुमारे वर्ष लागते, म्हणून त्यांचे सातव्या स्थानात किंवा "
             "लग्नावर येणे तितक्याच लांबीची खिडकी आहे, क्षण नाही. ती येथे सुरुवातीच्या तारखेसह "
             "दिली आहे, आणि ती अनेक संकेतांपैकी एक आहे, कारण नाही."),
            ("केवळ जन्मतारखेवरून विवाहाची वेळ सांगता येते का?",
             "तर लग्न अज्ञात राहते, आणि त्यासोबत सातवे स्थान आणि दशेच्या तारखाही - चंद्र दिवसाला "
             "सुमारे तेरा अंश चालतो, म्हणून जन्मावेळची दशा वर्ष किंवा अधिक मागे-पुढे असू शकते. "
             "सुमारे चाळीस मिनिटांच्या आतली वेळ सामान्यतः लग्न ठरवते; वेळेशिवाय हे पान प्रामाणिकपणे "
             "हे वाचन करू शकत नाही."),
            ("मंगळ दोष विवाहाला उशीर करतो का?",
             "त्याला उशीर म्हणून नाही, सातव्या स्थानातील अडचण म्हणून वाचले जाते, आणि तो लागू होतो "
             "की नाही हे शास्त्रीय परिहारांवर अवलंबून असते, जे बहुतेक पाने सोडून देतात. मंगळ दोष "
             "कॅल्क्युलेटर ते पत्रिकेवर तपासतो, चौकट भरत नाही."),
            ("पत्रिकेत उशिरा विवाह कशावरून वाचला जातो?",
             "सातव्या स्थानाशी किंवा त्याच्या स्वामीशी शनीचा संबंध हे सामान्य संकेत आहे, आणि "
             "परंपरा त्याला नकार नाही, संथ मानते. पत्रिकेत 'उशीर' म्हणजे त्या व्यक्तीच्या "
             "अपेक्षेपेक्षा उशीर, वर्षांची संख्या नाही."),
            ("तारीख ठरवण्यापूर्वी पत्रिका जुळवणी पाहावी का?",
             "हो, आणि याच क्रमाने: जुळवणी दोन पत्रिकांबद्दल आहे आणि मुहूर्त दिवसाबद्दल. या "
             "पानावरील कालखंड सांगतात की गोष्ट कधी अनुकूल आहे; ते किंवा मुहूर्त दोन्ही "
             "पत्रिकांच्या तुलनेची जागा घेऊ शकत नाहीत."),
            ("प्रेमविवाह की ठरवून केलेला - हे पत्रिका ठरवते का?",
             "ठरवत नाही, आणि तुमची पत्रिका प्रेमविवाह \"दाखवते\" असे सांगणारे पान नेमक्या त्या एका गोष्टीबद्दल खात्री विकत असते जिच्याबद्दल कोणालाच खात्री नसते. सातवे स्थान आणि त्याचा स्वामी हे सांगतात की तुम्हाला कोणत्या प्रकारचे बंधन शोभते - हळूहळू जुळलेले की पहिल्या ओळखीत जुळलेले - आणि ओळख कुटुंबातून झाली की मित्रामार्फत, हे तेवढेच खरे राहते. शुक्र बलवान असणे ही भेट कशी होईल याची भविष्यवाणी नाही."),
            ("उपाय आहेत का, आणि ते चालतात का?",
             "कठीण सातव्या स्थानासाठी पारंपरिक उपाय म्हणजे त्यांच्या दिवशी गुरू किंवा शुक्राची उपासना, संबंधित स्तोत्र, रत्न केवळ उरलेल्या पत्रिकेने पाठिंबा दिला तरच, आणि मंगळ दोष जड असेल तिथे काही परंपरांमध्ये कुंभ विवाह. हे संकेतस्थळ यांपैकी कशालाही हमी म्हणणार नाही, कारण कोणतीही हमी नाही. परंपरा यांसोबत जे मागते ते साधे आहे आणि तुमच्या हातात आहे: सल्ल्याविरुद्ध घाईने विवाह न करणे, कुटुंबाला व्यवस्थित भेटणे, आणि पैसा व राहण्याची व्यवस्था विवाहानंतर नव्हे, आधी ठरवणे."),
        ),
        "meta": "जन्मतारखेवरून विवाहाची वेळ: सातवे स्थान, त्याचा स्वामी, शुक्र आणि गुरू, आणि परंपरा अनुकूल मानणारे कालखंड. कालखंड, तारीख नाही.",
        "upsell_heading": "संपूर्ण पत्रिका वाचून घ्या, केवळ सातवे स्थान नाही",
        "upsell_text": "वरील कालखंड तुमच्या दशेवरून आणि गुरूवरून आले आहेत. संपूर्ण अहवाल 35-45 पानांचा असून संपूर्ण पत्रिकेवर आहे: पुढील वीस वर्षांचा वर्षनिहाय तक्ता, करिअर, विवाह, पैसा व आरोग्य स्वतंत्रपणे, आणि सातवे स्थान उरलेल्या पत्रिकेच्या संदर्भात.",
        "upsell_button": "संपूर्ण अहवाल घ्या - रु {price}",
        "title": "जन्मतारखेवरून विवाहाची वेळ - माझे लग्न कधी होईल?",
        "h1": "माझे लग्न कधी होईल? जन्मतारखेवरून विवाहाची वेळ",
        "intro": "पत्रिकेत लग्नाची तारीख लिहिलेली नसते. तिच्यात सातवे स्थान, त्याचा स्वामी, शुक्र आणि "
                 "गुरू असतात, आणि ते काळ असतात ज्यांत परंपरा त्यांना बलवान मानते. हे पान तेच काळ "
                 "दाखवते, प्रत्येकामागचे कारण देऊन.",
        "honest": "कोणतीही पत्रिका दिवस सांगू शकत नाही, आणि जो सांगतो तो अंदाज लावतो आहे. पुढे "
                  "प्रवृत्ती आणि अनुकूल काळ आहेत.",
        "what_chart_says": "तुमची पत्रिका विवाहाबद्दल काय सांगते",
        "seventh": "सातवे स्थान", "lord": "स्थानाधिपती", "karaka": "कारक",
        "in_house": "स्थानात", "occupants": "सातव्या स्थानातील ग्रह",
        "windows": "पुढील तीन वर्षांतील अनुकूल काळ",
        "strong": "विशेष अनुकूल", "supportive": "अनुकूल",
        "because": "कारण", "none": "पुढील तीन वर्षांत विशेष अनुकूल दशा येत नाही. हे काळाबद्दलचे विधान "
                                   "आहे, विवाह होईल की नाही याबद्दल नाही.",
        "transits": "गुरूचे गोचर",
        "transit_line": "गुरू {date} रोजी {sign} राशीत येतो, {over} जात. तो सुमारे वर्षभर राहतो, "
                        "आणि वक्री होऊन एकदा परत येऊ शकतो.",
        "no_transit": "पुढील तीन वर्षांत गुरू तुमच्या सातव्या स्थानात किंवा लग्नात पोहोचत नाही.",
        "ask": "तुमच्या पत्रिकेबद्दल AI ज्योतिषाला विचारा",
        "form_heading": "तुमचा जन्मतपशील",
        "caveat": "ज्योतिष ही पारंपरिक, श्रद्धेवर आधारित विद्या आहे. ती तुमच्या विवेकासोबत पाहा, "
                  "त्याच्या जागी नाही.",
        "mahadasha": "महादशा", "antardasha": "अंतर्दशा",
    },
}


def _graha(key: str, lang: str) -> str:
    """A graha in the page's own language. The engine speaks in keys ("Mars"); a Hindi page must not."""
    from app.engine.constants import graha_name

    if not key:
        return ""
    names = graha_name(key)
    if lang in ("hi", "mr"):
        return names.get("devanagari") or names.get("name") or key
    return f'{names.get("name", key)} ({key})' if names.get("name") != key else key


def _sign(sign: dict | None, lang: str) -> str:
    if not sign:
        return ""
    return (sign.get("devanagari") if lang in ("hi", "mr") else sign.get("name")) or sign.get("name", "")


def view(chart: dict, lang: str, today: dt.date | None = None) -> dict:
    """The page's view model from a computed chart. Pure: no request, no network, easy to test."""
    from app.engine.timing import indications, transit_openings, windows

    words = COPY[lang]
    today = today or dt.date.today()
    facts = indications(chart, "marriage")
    found = windows(chart, "marriage", today=today)
    # ONE OPENING PER SIGN. Jupiter can enter a sign, retrograde out and come back, which produced three
    # "openings" for one arrival and reads as three separate chances. The first entry is the opening; the
    # line says it stays about a year and can step back, which is the truth without the triplication.
    openings, seen = [], set()
    for entry in transit_openings(chart, "marriage", today=today):
        if entry["sign"] in seen:
            continue
        seen.add(entry["sign"])
        # LOCALISED, WHICH IT WAS NOT. The Hindi page read "गुरु 26 Jun 2027 को Simha में आते हैं,
        # your lagna पर से होकर" - an English date, a Latin sign name and a raw English phrase
        # straight out of the engine, in one sentence on an indexed page. _sign() was sitting in
        # this module unused for this case, format_date had to be imported, and the engine's `over`
        # had no translation anywhere - three separate omissions in one printed sentence.
        openings.append({"text": words["transit_line"].format(
            sign=_sign(entry.get("sign_obj"), lang) or entry["sign"],
            date=format_date(entry["from"], lang),
            over=words["over_house"] if entry["over"] == "the house itself" else words["over_lagna"])})
    # THE REASONS ARE REBUILT IN THE PAGE'S LANGUAGE. The engine returns them as "mahadasha of Mars",
    # which is the right thing for an engine to return and the wrong thing to print on a Hindi page.
    def why(window) -> str:
        parts = []
        for reason in window.reasons:
            level, _, key = reason.partition(" of ")
            label = words["mahadasha"] if level == "mahadasha" else words["antardasha"]
            parts.append(f"{label}: {_graha(key, lang)}")
        return " · ".join(parts)

    return {
        "seventh": _sign(facts["sign"], lang),
        "lord": _graha(facts["lord"], lang), "lord_house": facts["lord_house"],
        "occupants": [_graha(g, lang) for g in facts["occupants"]],
        "karakas": [{"graha": _graha(k["graha"], lang), "house": k["house"]} for k in facts["karakas"]],
        "windows": [{"from": w.start.strftime("%b %Y"), "to": w.end.strftime("%b %Y"),
                     "strength": words[w.strength], "why": why(w)} for w in found],
        "openings": openings,
    }


def add_routes(router, page_context, respond, _json_ld) -> None:
    for lang in i18n.PAGES["marriage-timing"]:
        _add(router, page_context, respond, _json_ld, lang)


def _chart_from(form, lang: str):
    """A chart from the submitted birth details, or (None, error-key) if they are not usable."""
    import datetime as _dt

    from app.engine.cities import find_city

    try:
        birth_date = _dt.date.fromisoformat((form.get("date") or "").strip())
        clock = (form.get("time") or "").strip()
    except ValueError:
        return None, "date"

    # A BLANK TIME USED TO BECOME NOON, which is the one thing this page must not do. The seventh
    # house needs a lagna and a lagna needs the hour, so a noon assumption produced a full reading -
    # seventh house, its lord, dasha windows - presented as if the birth time were known. Somebody
    # who left the field empty got a confident answer about a house nobody had computed.
    if not clock:
        return None, "no-time"
    try:
        birth_time = _dt.time.fromisoformat(clock)
    except ValueError:
        return None, "date"
    city = find_city((form.get("city") or "").strip())
    if not city:
        return None, "city"
    from app.engine.chart import compute_chart

    return compute_chart(birth_date, birth_time, city["lat"], city["lon"], city["tz"]), None


def _without_time(form, lang: str) -> dict | None:
    """What can honestly be said from a date and a city, with no birth time.

    Returns None when the date or city will not parse at all. Returns a dict with `moon_unsafe` set
    when the Moon changed sign that day: then even the Moon sign is a coin toss, and the right answer
    is to ask for the time rather than pick one of the two.
    """
    import datetime as _dt

    from app.engine.cities import find_city
    from app.engine.timing import openings_from_moon
    from app.engine.without_time import moon_sign_is_safe, what_is_known

    try:
        birth_date = _dt.date.fromisoformat((form.get("date") or "").strip())
    except ValueError:
        return None
    city = find_city((form.get("city") or "").strip())
    if not city:
        return None

    tz = city.get("tz") or "Asia/Kolkata"
    words = COPY[lang]
    if not moon_sign_is_safe(birth_date, tz):
        return {"moon_unsafe": True, "openings": [], "moon": None}

    known = what_is_known(birth_date, tz)
    moon = next((entry for entry in known["settled"] if entry["graha"] == "Moon"), None)
    if not moon:
        return {"moon_unsafe": True, "openings": [], "moon": None}

    # ONE OPENING PER SIGN, the same as view() does. Jupiter enters a sign, retrogrades out and
    # comes back, which printed one arrival as three separate chances - and the line already says it
    # stays about a year and can step back.
    openings, seen = [], set()
    for opening in openings_from_moon(moon["sign"]["index"]):
        if opening["sign"] in seen:
            continue
        seen.add(opening["sign"])
        over = (words["over_moon"] if opening["over"] == "your Moon sign"
                else words["over_seventh_from_moon"])
        openings.append({"text": words["transit_line"]
                         .replace("{date}", format_date(opening["from"], lang))
                         .replace("{sign}", _sign(opening.get("sign_obj"), lang) or opening["sign"])
                         .replace("{over}", over)})
    return {"moon_unsafe": False, "moon": _sign(moon["sign"], lang), "openings": openings}


def _offer(lang: str) -> dict | None:
    """The full chart reading, offered at the result, or None when the flag is off.

    A LINK AND NOT A BUY BUTTON, deliberately. The tool pages carry their purchase in JavaScript,
    which holds the birth details the order needs; this page posts them to the server and renders
    HTML, so a buy button here would open a checkout with nothing to build a report from. Sending
    the reader to the chart page, whose purchase path is already tested, is the version that cannot
    strand somebody who has paid. Carrying the details across so it becomes one click is worth
    doing and is not this change.
    """
    from app.web import pages

    options = pages.purchase_options("marriage-timing")
    if not options:
        return None
    option = options[-1]
    words = COPY[lang]
    return {"heading": words["upsell_heading"],
            "text": words["upsell_text"].replace("{price}", str(option["price_inr"])),
            "button": words["upsell_button"].replace("{price}", str(option["price_inr"])),
            "path": i18n.url_for("kundali", lang)}


def _add(router, page_context, respond, _json_ld, lang: str) -> None:
    async def marriage_submit(request: Request):
        """POST, NOT GET, AND THAT IS THE POINT. A birth date, a time and a city in a query string end up
        in the server log, in the browser history and in the Referer header of every link the reader
        clicks next. The panchang picker is a GET form because a city and a date are not a person; this
        one is a POST because together they are."""
        # PARSED FROM THE RAW BODY, not via request.form(). Starlette's form() pulls in python-multipart,
        # and a plain HTML form without enctype posts application/x-www-form-urlencoded - which the
        # standard library has parsed since forever. A new runtime dependency for one form, which then
        # has to be installed on the VPS before this page works, is a worse trade than four lines.
        from urllib.parse import parse_qs

        raw = (await request.body()).decode("utf-8", "replace")
        form = {key: values[0] for key, values in parse_qs(raw, keep_blank_values=True).items()}
        chart, problem = _chart_from(form, lang)
        context = _base_context(page_context, _json_ld, lang)
        if problem == "no-time":
            # THE WEAKER ANSWER, AND LABELLED AS ONE. No lagna, so no seventh house, no lord and no
            # dasha; what is left is the Moon sign, when the Moon did not change sign that day, and
            # Jupiter's transit read from it - which is gochar, the same reading the sade sati tool
            # does. The form for a birth-time WINDOW is offered beside it, because forty minutes is
            # usually enough to settle the lagna and get the real reading.
            context["without_time"] = _without_time(form, lang)
            if context["without_time"] is None:
                context["problem"] = "date"
        elif chart is None:
            context["problem"] = problem
        else:
            context["result"] = view(chart, lang)
            # THE OFFER BELONGS HERE AND NOT ON THE EMPTY PAGE. A reader who has just been shown
            # their supportive periods is the one for whom a full chart reading is the obvious next
            # thing; a reader who has not filled the form yet is being sold to before being helped.
            # Empty unless site.RESULT_UPSELL is on, and the price comes from the catalogue.
            context["offer"] = _offer(lang)
        return respond(request, "marriage_timing.html", context)

    def marriage_page(request: Request):
        return respond(request, "marriage_timing.html", _base_context(page_context, _json_ld, lang))

    router.add_api_route(i18n.url_for("marriage-timing", lang), marriage_page, methods=["GET"],
                         response_class=HTMLResponse, name=f"marriage-timing-{lang}")
    router.add_api_route(i18n.url_for("marriage-timing", lang), marriage_submit, methods=["POST"],
                         response_class=HTMLResponse, name=f"marriage-timing-post-{lang}")


def _base_context(page_context, _json_ld, lang: str) -> dict:
    from app.web import pages as _pages
    from app.web import seo as _seo

    words = COPY[lang]
    context = page_context("marriage-timing", lang)
    path = i18n.url_for("marriage-timing", lang)
    context.update(
        words=words, copy=_pages.get("kundali", lang), result=None, problem=None,
        json_ld=[_json_ld(_seo.web_application(words["h1"], path, words["intro"],
                                               i18n.HTML_LANG[lang])),
                 _json_ld(_seo.breadcrumbs([(context["ui"]["home"], i18n.url_for("home", lang)),
                                            (words["h1"], path)])),
                 # The questions as schema, the same as every other page with an FAQ.
                 _json_ld(_seo.faq_page(words["faqs"]))])
    return context
