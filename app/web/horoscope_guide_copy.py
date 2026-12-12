"""The guide that sits BELOW the rashifal hub at /horoscope, /hi/rashifal, /mr/rashi-bhavishya.

WHY IT IS ON THE HUB'S OWN URL rather than at /horoscope/guide, which is the question the proprietor
asked on 5 December. Two pages both answering "horoscope" would compete with each other for the same
query, and the hub is the page we want ranking; one URL accumulates the authority instead of
splitting it. The hub's live content - today's reading, the twelve signs, the periods - stays first
and unchanged, and the guide sits under it where a reader who wants the explanation will scroll and
a reader who wants today's reading never has to.

THE HONEST PART, which is most of why this page is worth writing at all. A sign-based reading covers
a twelfth of everybody alive, and no amount of good writing changes that. The guide says so plainly,
explains what a rashifal CAN honestly be - the sky's current position read against one of twelve
starting points - and points the reader at their own chart when they want something that is about
them. A horoscope hub that pretended otherwise would be the thing this site exists not to be.

MOON SIGN, NOT SUN SIGN, is the single most useful thing on this page for an Indian reader. Our
rashifal is by chandra rashi, which is what a panchang and an Indian astrologer mean by "your rashi",
and it is usually NOT the sign a Western app shows. People assume a mistake; this explains it.
"""

from __future__ import annotations

#: Each language: the section list, then the FAQ. Sections are (anchor, heading, paragraphs) so the
#: template loops rather than branching, and a missing translation is a missing entry rather than an
#: English paragraph on a Devanagari page.
EN = {
    "heading": "Understanding the horoscope",
    "more_link": "Read the full guide to astrology and its systems",
    "intro": "What a horoscope is, how these readings are made, and what one of twelve readings can "
             "and cannot honestly tell you.",
    "sections": (
        ("what", "What a horoscope actually is", (
            "A horoscope is a reading of where the planets are NOW, interpreted against one of the "
            "twelve rashis. It is not a prediction drawn from your own birth chart; it is the "
            "current sky, read from a starting point you share with everybody born under the same "
            "sign.",
            "That is a real thing to read and a limited one. Saturn really is transiting a "
            "particular sign today, and the tradition really does have something to say about what "
            "that transit means for someone whose Moon sits where yours does. What it cannot do is "
            "know anything else about you.",
        )),
        ("moon-sign", "Your rashi is your Moon sign, not your Sun sign", (
            "This is the thing most people get wrong, and it is usually not their fault. In Indian "
            "astrology your rashi is the sign the MOON occupied when you were born - the chandra "
            "rashi. That is what a panchang means by your sign, what a family astrologer asks for, "
            "and what the readings on this site are computed for.",
            "The sign a Western app or a newspaper column gives you is your SUN sign, in the "
            "tropical zodiac. Two differences stack up: a different body, and a different zodiac "
            "that is now about 24 degrees away from the Indian one. So the same person is routinely "
            "a Leo in one system and Karka in the other, and neither is a mistake.",
            "If you do not know your Moon sign, you need a birth date, time and place to compute it "
            "- the Moon changes sign about every two and a quarter days, so a date alone sometimes "
            "is not enough.",
        )),
        ("how-made", "How these readings are made", (
            "Every reading on this site starts from computed positions: where each graha is today, "
            "which of them are changing sign, and what that means read from each rashi in turn. The "
            "positions come from the Swiss Ephemeris with the Lahiri ayanamsa, the same way the "
            "charts are cast.",
            "The language of the reading is written against those positions, which is why the "
            "readings for the twelve signs differ from each other in substance rather than in "
            "phrasing, and why a quiet week is allowed to say so rather than being filled.",
        )),
        ("periods", "Daily, weekly, monthly, yearly - what each can honestly say", (
            "A DAILY reading is the fastest-moving part of the sky: the Moon, which changes sign "
            "every two and a bit days, and the tithi. It is a mood and a tempo, not an event.",
            "A WEEKLY reading can take in the Sun and the inner planets, so it has more to work "
            "with: a week is long enough for a transit to begin or finish.",
            "A MONTHLY reading is where the slower bodies start to matter, and where dated windows "
            "become possible - a planet changing sign has a date.",
            "A YEARLY reading is about the slow movers: Jupiter and Saturn, whose sign changes "
            "shape a whole year, and Rahu and Ketu. This is the one where a sign-based reading has "
            "the most to say, because the transits it describes really do last that long.",
        )),
        ("twelve", "The twelve rashis, and what each is traditionally read as", (
            "Each rashi has a ruling graha, an element and a quality, and those three facts are "
            "most of what a traditional reading leans on. Mesha, Simha and Dhanu are the fire "
            "signs; Vrishabha, Kanya and Makara the earth signs; Mithuna, Tula and Kumbha the air "
            "signs; Karka, Vrishchika and Meena the water signs.",
            "The ruler matters more than the element in practice, because a transit's meaning for "
            "your sign usually runs through its lord. If Saturn is doing something difficult to "
            "Makara and Kumbha at once, it is because Saturn rules both - not a coincidence of the "
            "calendar.",
            "The quality - movable, fixed or dual - is the third axis: Mesha, Karka, Tula and "
            "Makara are movable; Vrishabha, Simha, Vrishchika and Kumbha fixed; Mithuna, Kanya, "
            "Dhanu and Meena dual. Traditional readings use it for how a period tends to arrive: "
            "suddenly, slowly, or in two halves.",
        )),
        ("nakshatra", "Below the rashi: the nakshatra", (
            "Indian astrology divides the same circle a second time, into twenty-seven nakshatras "
            "of 13 degrees 20 minutes each. Your janma nakshatra is the one the Moon occupied at "
            "birth, and it is finer than your rashi - there are a little over two nakshatras to a "
            "sign.",
            "Most daily readings do not go to that level, and a reading that did would be "
            "twenty-seven readings rather than twelve. Where the nakshatra matters most is the "
            "dasha system, which begins from it, and muhurta - choosing a time to begin something.",
        )),
        ("history", "Where the daily horoscope column came from", (
            "Sign-based readings for a mass audience are much younger than astrology itself. The "
            "newspaper column is usually traced to 1930, when a British paper ran a piece on the "
            "newborn Princess Margaret's chart and the feature proved popular enough to become "
            "regular. Twelve short readings fitted a newspaper page; a chart for each reader did "
            "not.",
            "Indian horoscope in print and on radio followed a similar logic. This is worth knowing "
            "because the FORMAT - twelve readings, one per sign - is a publishing constraint rather "
            "than a doctrine, and classical texts do not work that way. They read a chart.",
        )),
        ("using", "How to actually use one", (
            "Read it for the transit it describes rather than the outcome it suggests. If the "
            "reading says Saturn is moving through a demanding part of your year, the useful part "
            "is the period, not the adjective.",
            "Read the same sign consistently. Switching between your Moon sign on one site and your "
            "Sun sign on another, and keeping whichever sounds better that day, is the one habit "
            "guaranteed to tell you nothing.",
            "And treat a frightening reading as a reason to leave, not to pay. Any reading that "
            "names a disaster and then offers to sell you the remedy is using a sales technique "
            "that the tradition itself does not endorse.",
        )),
        ("limits", "What one of twelve readings cannot be", (
            "About a hundred and twenty crore people share your rashi. Any reading written for all "
            "of them is a statement about a transit, not about your life, and anyone presenting it "
            "as personal prediction is overselling it.",
            "Use it the way the tradition's own careful practitioners do: as a note on what the sky "
            "is doing, worth knowing, and not a substitute for reading your own chart. Nothing in "
            "any horoscope here predicts illness, accident, death or loss, and nothing in it should "
            "stand in for medical, legal or financial advice.",
            "If you want something that is genuinely about you, the chart is where to go - your own "
            "dasha, your own transits, your own lagna. That is free to cast here.",
        )),
    ),
    "faqs": (
        ("Should I read my Moon sign or my Sun sign?",
         "For an Indian horoscope, your Moon sign - that is what rashi means here and what these "
         "readings are computed for. If you are used to Western horoscopes, reading your Sun sign "
         "there and your Moon sign here is consistent rather than contradictory: they are different "
         "systems answering in their own terms."),
        ("Why does my sign differ from what another site says?",
         "Almost always one of two reasons. Either the other site is giving your Sun sign in the "
         "tropical zodiac while this one uses your Moon sign in the sidereal zodiac, or it is using "
         "a different ayanamsa. We use Lahiri, which is what Indian government panchangs follow."),
        ("Do I need my birth time for a horoscope?",
         "Not for the reading itself, once you know your rashi. You need it to work out your Moon "
         "sign in the first place if you do not already know it, because the Moon changes sign "
         "every two and a quarter days or so."),
        ("Is a daily horoscope accurate?",
         "It is accurate about the sky - the positions it is built on are computed, not invented. "
         "Whether a transit read from a sign tells you anything about your day is the same open "
         "question that applies to astrology generally, and we answer it plainly on our astrology "
         "page: the calculations are astronomy, the predictive claims are not scientifically "
         "established."),
        ("Why do two astrologers give different readings for the same sign?",
         "Because interpretation is judgement, and traditions differ about which transits matter "
         "most. The positions themselves do not differ - anybody can check those."),
        ("Is horoscope the same as horoscope?",
         "In everyday use, yes: both mean a reading for your sign. Strictly, 'horoscope' also means "
         "the birth chart itself, which is a different and much larger thing - that is what the "
         "kundli on this site is."),
        ("How often should I read my horoscope?",
         "As often as you find it useful, and no more. The honest answer is that nothing in a daily "
         "reading compounds: reading it three times does not make it more informative, and the "
         "slower transits a monthly or yearly reading describes are the ones with the most in "
         "them."),
        ("Does my horoscope change if I do not know my exact birth time?",
         "Your rashi might. The Moon changes sign roughly every two and a quarter days, so for most "
         "birthdays a date alone settles it - but if you were born on a day the Moon changed sign, "
         "the time decides which one, and without it there are two candidates."),
        ("What is the difference between this and a personalised report?",
         "Scale. A horoscope reads today's sky from one of twelve starting points. A report reads "
         "YOUR chart: your lagna, the house each graha sits in, the dasha you are running, the "
         "transits crossing your own sensitive degrees. The first is about the sky; the second is "
         "about your chart."),
        ("Why does the same site give a different reading for the same sign on another day?",
         "Because the sky moved. That is the whole mechanism: the Moon has changed sign or tithi, "
         "and the reading follows it. A site whose daily readings did NOT change would be the one "
         "worth doubting."),
    ),
}


HI = {
    "heading": "राशिफल को समझना",
    "more_link": "ज्योतिष और उसकी पद्धतियों की पूरी जानकारी पढ़ें",
    "intro": "राशिफल क्या है, ये पाठ कैसे बनते हैं, और बारह में से एक पाठ आपको ईमानदारी से क्या बता सकता है और "
             "क्या नहीं।",
    "sections": (
        ("what", "राशिफल असल में है क्या", (
            "राशिफल इस बात का पाठ है कि ग्रह अभी कहाँ हैं, और उसे बारह राशियों में से एक के दृष्टिकोण से "
            "पढ़ा जाता है। यह आपकी अपनी जन्मकुंडली से निकाला गया भविष्यकथन नहीं है; यह आज का आकाश है, जिसे "
            "उस बिंदु से पढ़ा गया है जो आप उसी राशि के हर व्यक्ति के साथ साझा करते हैं।",
            "यह पढ़ने योग्य वास्तविक चीज़ है और सीमित भी। शनि सचमुच आज किसी राशि से गुज़र रहा है, और परंपरा "
            "के पास सचमुच इस बारे में कहने को कुछ है कि उस गोचर का अर्थ उस व्यक्ति के लिए क्या है जिसका चंद्र "
            "वहाँ बैठा है जहाँ आपका है। जो यह नहीं कर सकता, वह है आपके बारे में और कुछ जानना।",
        )),
        ("moon-sign", "आपकी राशि चंद्र राशि है, सूर्य राशि नहीं", (
            "यही वह बात है जिसमें अधिकतर लोग भ्रमित होते हैं, और प्रायः इसमें उनका दोष नहीं। भारतीय ज्योतिष "
            "में आपकी राशि वह है जिसमें जन्म के समय चंद्रमा था - चंद्र राशि। पंचांग इसी को आपकी राशि कहता है, "
            "परिवार का ज्योतिषी यही पूछता है, और इस साइट के पाठ इसी के लिए बनते हैं।",
            "पश्चिमी ऐप या अख़बार का स्तंभ जो राशि देता है वह आपकी सूर्य राशि है, वह भी सायन राशिचक्र में। "
            "दो अंतर एक साथ जुड़ते हैं: अलग ग्रह, और अलग राशिचक्र जो भारतीय से लगभग 24 अंश दूर है। इसीलिए एक "
            "ही व्यक्ति एक पद्धति में सिंह और दूसरी में कर्क निकलता है, और दोनों में कोई ग़लत नहीं।",
            "यदि आपको अपनी चंद्र राशि नहीं पता, तो उसे निकालने के लिए जन्म तिथि, समय और स्थान चाहिए - चंद्रमा "
            "लगभग सवा दो दिन में राशि बदलता है, इसलिए कभी-कभी केवल तिथि से काम नहीं चलता।",
        )),
        ("how-made", "ये पाठ कैसे बनते हैं", (
            "इस साइट का हर पाठ गणना की गई स्थितियों से शुरू होता है: आज कौन-सा ग्रह कहाँ है, कौन राशि बदल "
            "रहा है, और हर राशि से पढ़ने पर उसका क्या अर्थ निकलता है। स्थितियाँ स्विस एफ़ेमेरिस से आती हैं, "
            "लाहिड़ी अयनांश के साथ - ठीक वैसे ही जैसे कुंडलियाँ बनती हैं।",
            "पाठ की भाषा उन्हीं स्थितियों के आधार पर लिखी जाती है, इसीलिए बारह राशियों के पाठ शब्दों में नहीं "
            "बल्कि विषय में एक-दूसरे से भिन्न होते हैं, और शांत सप्ताह को भरने के बजाय शांत कहने की छूट रहती है।",
        )),
        ("periods", "दैनिक, साप्ताहिक, मासिक, वार्षिक - कौन क्या ईमानदारी से कह सकता है", (
            "दैनिक पाठ आकाश के सबसे तेज़ चलने वाले हिस्से का है: चंद्रमा, जो सवा दो दिन में राशि बदलता है, और "
            "तिथि। यह मन:स्थिति और गति है, कोई घटना नहीं।",
            "साप्ताहिक पाठ में सूर्य और भीतरी ग्रह भी आ जाते हैं, इसलिए उसके पास अधिक सामग्री होती है: एक "
            "सप्ताह इतना लंबा है कि उसमें कोई गोचर शुरू या समाप्त हो सके।",
            "मासिक पाठ में धीमे ग्रह मायने रखने लगते हैं, और तिथियों वाली खिड़कियाँ संभव हो जाती हैं - ग्रह "
            "का राशि बदलना एक तारीख़ रखता है।",
            "वार्षिक पाठ धीमे चलने वालों का है: गुरु और शनि, जिनका राशि परिवर्तन पूरे वर्ष को आकार देता है, "
            "और राहु-केतु। राशि आधारित पाठ के पास यहीं सबसे अधिक कहने को होता है, क्योंकि जिन गोचरों की वह "
            "बात करता है वे सचमुच उतने लंबे चलते हैं।",
        )),
        ("twelve", "बारह राशियाँ और उनका पारंपरिक पाठ", (
            "हर राशि का एक स्वामी ग्रह, एक तत्व और एक स्वभाव होता है, और पारंपरिक पाठ अधिकतर इन्हीं तीन पर "
            "टिकता है। मेष, सिंह और धनु अग्नि राशियाँ हैं; वृषभ, कन्या और मकर पृथ्वी; मिथुन, तुला और कुंभ "
            "वायु; कर्क, वृश्चिक और मीन जल।",
            "व्यवहार में स्वामी तत्व से अधिक मायने रखता है, क्योंकि किसी गोचर का अर्थ प्रायः राशि के स्वामी "
            "से होकर आता है। यदि शनि मकर और कुंभ दोनों के लिए एक साथ कठिन कर रहा है, तो इसलिए कि शनि दोनों "
            "का स्वामी है।",
            "तीसरा आयाम स्वभाव है - चर, स्थिर या द्विस्वभाव। मेष, कर्क, तुला और मकर चर हैं; वृषभ, सिंह, "
            "वृश्चिक और कुंभ स्थिर; मिथुन, कन्या, धनु और मीन द्विस्वभाव। पारंपरिक पाठ इसका प्रयोग यह बताने "
            "के लिए करता है कि कोई दौर कैसे आता है: अचानक, धीरे-धीरे, या दो हिस्सों में।",
        )),
        ("nakshatra", "राशि के नीचे: नक्षत्र", (
            "भारतीय ज्योतिष उसी वृत्त को दूसरी बार भी बाँटता है - सत्ताईस नक्षत्रों में, हर एक 13 अंश 20 कला "
            "का। आपका जन्म नक्षत्र वह है जिसमें जन्म के समय चंद्रमा था, और वह राशि से अधिक सूक्ष्म है - एक "
            "राशि में कुछ अधिक दो नक्षत्र आते हैं।",
            "अधिकतर दैनिक पाठ इस स्तर तक नहीं जाते, और जो जाता वह बारह नहीं सत्ताईस पाठ होता। नक्षत्र का "
            "सबसे अधिक महत्व दशा पद्धति में है, जो उसी से आरंभ होती है, और मुहूर्त में - कोई काम शुरू करने का "
            "समय चुनने में।",
        )),
        ("history", "दैनिक राशिफल स्तंभ कहाँ से आया", (
            "बड़े पाठक वर्ग के लिए राशि आधारित पाठ ज्योतिष से कहीं नया है। अख़बारी स्तंभ की शुरुआत आमतौर पर "
            "1930 से मानी जाती है, जब एक ब्रिटिश अख़बार ने नवजात राजकुमारी मार्गरेट की कुंडली पर लेख छापा और "
            "वह इतना लोकप्रिय हुआ कि नियमित हो गया। बारह छोटे पाठ अख़बार के पन्ने में समा जाते थे; हर पाठक "
            "की कुंडली नहीं समाती।",
            "भारत में छपे और रेडियो पर पढ़े जाने वाले राशिफल ने भी यही तर्क अपनाया। यह जानना इसलिए ज़रूरी है "
            "कि यह प्रारूप - बारह पाठ, हर राशि के लिए एक - छपाई की मजबूरी है, कोई शास्त्रीय सिद्धांत नहीं। "
            "शास्त्र कुंडली पढ़ते हैं।",
        )),
        ("using", "इसका उपयोग कैसे करें", (
            "जो गोचर बताया गया है उसके लिए पढ़िए, जो परिणाम सुझाया गया है उसके लिए नहीं। यदि पाठ कहता है कि "
            "शनि आपके वर्ष के किसी माँग भरे हिस्से से गुज़र रहा है, तो काम की बात अवधि है, विशेषण नहीं।",
            "एक ही राशि लगातार पढ़िए। एक साइट पर चंद्र राशि और दूसरी पर सूर्य राशि देखकर जो उस दिन बेहतर लगे "
            "वही मान लेना - यही एक आदत है जो निश्चित रूप से कुछ नहीं बताएगी।",
            "और डराने वाले पाठ को वहाँ से हटने का कारण मानिए, पैसे देने का नहीं। जो पाठ पहले कोई विपत्ति "
            "बताए और फिर उसका उपाय बेचे, वह बिक्री की तरकीब है, जिसका समर्थन परंपरा स्वयं नहीं करती।",
        )),
        ("limits", "बारह में से एक पाठ क्या नहीं हो सकता", (
            "आपकी राशि लगभग सवा सौ करोड़ लोगों के साथ साझा है। उन सबके लिए लिखा गया कोई भी पाठ किसी गोचर के "
            "बारे में कथन है, आपके जीवन के बारे में नहीं, और जो इसे व्यक्तिगत भविष्यकथन बताकर पेश करे वह "
            "बढ़ा-चढ़ाकर कह रहा है।",
            "इसे वैसे ही लीजिए जैसे परंपरा के सावधान ज्योतिषी लेते हैं: आकाश क्या कर रहा है इसकी एक टिप्पणी, "
            "जानने योग्य, पर अपनी कुंडली पढ़ने का विकल्प नहीं। यहाँ का कोई राशिफल बीमारी, दुर्घटना, मृत्यु या "
            "हानि का भविष्यकथन नहीं करता, और इनमें से कुछ भी चिकित्सीय, कानूनी या आर्थिक सलाह की जगह नहीं लेता।",
            "यदि आपको सचमुच अपने बारे में कुछ चाहिए, तो वह कुंडली में है - आपकी अपनी दशा, अपने गोचर, अपना "
            "लग्न। यहाँ कुंडली बनाना मुफ़्त है।",
        )),
    ),
    "faqs": (
        ("मुझे चंद्र राशि देखनी चाहिए या सूर्य राशि?",
         "भारतीय राशिफल के लिए चंद्र राशि - यहाँ राशि का यही अर्थ है और ये पाठ उसी के लिए बनते हैं। यदि आप "
         "पश्चिमी राशिफल के अभ्यस्त हैं, तो वहाँ सूर्य राशि और यहाँ चंद्र राशि पढ़ना विरोधाभास नहीं, संगति "
         "है: वे अलग पद्धतियाँ हैं जो अपने-अपने ढंग से उत्तर देती हैं।"),
        ("दूसरी साइट मेरी राशि अलग क्यों बताती है?",
         "लगभग हमेशा दो में से एक कारण। या तो वह साइट सायन राशिचक्र में आपकी सूर्य राशि दे रही है जबकि यह "
         "निरयन में आपकी चंद्र राशि लेती है, या वह अलग अयनांश प्रयोग कर रही है। हम लाहिड़ी लेते हैं, जिसे "
         "भारत सरकार के पंचांग मानते हैं।"),
        ("राशिफल के लिए जन्म समय चाहिए?",
         "एक बार राशि पता हो जाने के बाद पाठ के लिए नहीं। समय तब चाहिए जब चंद्र राशि ही निकालनी हो, क्योंकि "
         "चंद्रमा लगभग सवा दो दिन में राशि बदल देता है।"),
        ("क्या दैनिक राशिफल सटीक होता है?",
         "आकाश के बारे में वह सटीक है - जिन स्थितियों पर वह बना है वे गणना की गई हैं, गढ़ी नहीं गईं। राशि से "
         "पढ़ा गया गोचर आपके दिन के बारे में कुछ बताता है या नहीं, यह वही खुला प्रश्न है जो ज्योतिष पर "
         "सामान्यतः लागू होता है, और हम उसका उत्तर अपने ज्योतिष पृष्ठ पर साफ़ देते हैं: गणना खगोल विज्ञान है, "
         "भविष्यकथन के दावे वैज्ञानिक रूप से सिद्ध नहीं हैं।"),
        ("एक ही राशि के लिए दो ज्योतिषी अलग पाठ क्यों देते हैं?",
         "क्योंकि व्याख्या विवेक का काम है, और परंपराओं में मतभेद है कि कौन-सा गोचर सबसे अधिक मायने रखता है। "
         "स्थितियाँ स्वयं अलग नहीं होतीं - उन्हें कोई भी जाँच सकता है।"),
        ("राशिफल और होरोस्कोप एक ही हैं?",
         "रोज़मर्रा के प्रयोग में हाँ: दोनों का अर्थ आपकी राशि का पाठ है। कड़े अर्थ में 'होरोस्कोप' जन्मकुंडली "
         "को भी कहते हैं, जो अलग और कहीं बड़ी चीज़ है - इस साइट पर वही कुंडली है।"),
        ("राशिफल कितनी बार पढ़ना चाहिए?",
         "जितनी बार उपयोगी लगे, उससे अधिक नहीं। ईमानदार उत्तर यह है कि दैनिक पाठ में कुछ जुड़ता नहीं जाता: "
         "तीन बार पढ़ने से वह अधिक जानकारी नहीं देता, और जिन धीमे गोचरों की बात मासिक या वार्षिक पाठ करता "
         "है उन्हीं में सबसे अधिक सामग्री होती है।"),
        ("जन्म समय ठीक न पता हो तो क्या राशि बदल सकती है?",
         "हाँ, बदल सकती है। चंद्रमा लगभग सवा दो दिन में राशि बदलता है, इसलिए अधिकतर जन्मदिनों के लिए केवल "
         "तिथि से काम चल जाता है - पर यदि जन्म उसी दिन हुआ जिस दिन चंद्रमा ने राशि बदली, तो समय ही तय करता "
         "है कि कौन-सी, और उसके बिना दो संभावनाएँ रहती हैं।"),
        ("इसमें और व्यक्तिगत रिपोर्ट में क्या अंतर है?",
         "पैमाने का। राशिफल आज के आकाश को बारह में से एक बिंदु से पढ़ता है। रिपोर्ट आपकी कुंडली पढ़ती है: "
         "आपका लग्न, हर ग्रह किस भाव में है, आप कौन-सी दशा में चल रहे हैं, कौन-से गोचर आपके अपने संवेदनशील "
         "अंशों से गुज़र रहे हैं। पहला आकाश के बारे में है, दूसरा आपकी कुंडली के बारे में।"),
        ("एक ही राशि का पाठ दूसरे दिन अलग क्यों होता है?",
         "क्योंकि आकाश चला। पूरी प्रक्रिया यही है: चंद्रमा ने राशि या तिथि बदली और पाठ उसके पीछे चला। जिस "
         "साइट का दैनिक पाठ बदलता ही न हो, संदेह उस पर करना चाहिए।"),
    ),
}


MR = {
    "heading": "राशिभविष्य समजून घेताना",
    "more_link": "ज्योतिष आणि तिच्या पद्धतींची संपूर्ण माहिती वाचा",
    "intro": "राशिभविष्य म्हणजे काय, ही वाचने कशी तयार होतात, आणि बारापैकी एक वाचन तुम्हाला प्रामाणिकपणे काय "
             "सांगू शकते आणि काय नाही.",
    "sections": (
        ("what", "राशिभविष्य नेमके काय असते", (
            "राशिभविष्य म्हणजे ग्रह आत्ता कुठे आहेत याचे वाचन, जे बारा राशींपैकी एकीच्या दृष्टिकोनातून केले "
            "जाते. हे तुमच्या स्वतःच्या जन्मकुंडलीतून काढलेले भविष्य नव्हे; हे आजचे आकाश आहे, त्या "
            "बिंदूपासून वाचलेले जो तुम्ही त्याच राशीच्या प्रत्येकासोबत वाटून घेता.",
            "ही वाचण्यासारखी खरीखुरी गोष्ट आहे आणि मर्यादितही. शनी खरोखरच आज एका राशीतून जात आहे, आणि ज्याचा "
            "चंद्र तुमच्यासारख्या ठिकाणी आहे त्याच्यासाठी त्या गोचराचा अर्थ काय, याबद्दल परंपरेकडे खरोखर "
            "काहीतरी सांगण्यासारखे आहे. जे ते करू शकत नाही ते म्हणजे तुमच्याबद्दल आणखी काही जाणणे.",
        )),
        ("moon-sign", "तुमची रास ही चंद्ररास आहे, सूर्यरास नव्हे", (
            "इथेच बहुतेकांचा गोंधळ होतो, आणि त्यात सहसा त्यांचा दोष नसतो. भारतीय ज्योतिषात तुमची रास म्हणजे "
            "जन्माच्या वेळी चंद्र ज्या राशीत होता ती - चंद्ररास. पंचांग यालाच तुमची रास म्हणते, घरचा ज्योतिषी "
            "हीच विचारतो, आणि या संकेतस्थळावरील वाचने याच्यासाठीच तयार होतात.",
            "पाश्चात्त्य अॅप किंवा वर्तमानपत्रातील सदर जी रास देते ती तुमची सूर्यरास असते, तीही सायन "
            "राशिचक्रातील. दोन फरक एकत्र येतात: वेगळा ग्रह, आणि वेगळे राशिचक्र जे भारतीयापासून सुमारे २४ अंश "
            "दूर आहे. म्हणूनच एकच व्यक्ती एका पद्धतीत सिंह आणि दुसरीत कर्क निघते, आणि दोन्हींपैकी कोणतीही "
            "चुकीची नाही.",
            "तुम्हाला तुमची चंद्ररास माहीत नसेल, तर ती काढण्यासाठी जन्मतारीख, वेळ आणि स्थान लागते - चंद्र "
            "जवळपास सव्वादोन दिवसांत रास बदलतो, त्यामुळे कधीकधी नुसत्या तारखेने भागत नाही.",
        )),
        ("how-made", "ही वाचने कशी तयार होतात", (
            "या संकेतस्थळावरील प्रत्येक वाचन गणन केलेल्या स्थितींपासून सुरू होते: आज कोणता ग्रह कुठे आहे, "
            "कोण रास बदलत आहे, आणि प्रत्येक राशीतून वाचल्यास त्याचा अर्थ काय. स्थिती स्विस एफेमेरिसमधून "
            "येतात, लाहिरी अयनांशासह - कुंडल्या ज्या पद्धतीने मांडल्या जातात अगदी तशाच.",
            "वाचनाची भाषा त्याच स्थितींवर आधारून लिहिली जाते, म्हणूनच बारा राशींची वाचने शब्दांत नव्हे तर "
            "आशयात एकमेकांपेक्षा वेगळी असतात, आणि शांत आठवड्याला भरण्याऐवजी शांत म्हणण्याची मुभा असते.",
        )),
        ("periods", "दैनिक, साप्ताहिक, मासिक, वार्षिक - कोणते काय प्रामाणिकपणे सांगू शकते", (
            "दैनिक वाचन आकाशाच्या सर्वात वेगाने चालणाऱ्या भागाचे असते: चंद्र, जो सव्वादोन दिवसांत रास "
            "बदलतो, आणि तिथी. ती मनःस्थिती आणि गती आहे, घटना नव्हे.",
            "साप्ताहिक वाचनात सूर्य आणि आतले ग्रहही येतात, त्यामुळे त्याच्याकडे अधिक सामग्री असते: आठवडा "
            "इतका मोठा असतो की त्यात एखादा गोचर सुरू किंवा संपू शकतो.",
            "मासिक वाचनात संथ ग्रह महत्त्वाचे ठरू लागतात, आणि तारखांच्या खिडक्या शक्य होतात - ग्रहाचे रास "
            "बदलणे ही तारीख असते.",
            "वार्षिक वाचन संथ ग्रहांचे असते: गुरू आणि शनी, ज्यांचे राशिबदल संपूर्ण वर्षाला आकार देतात, आणि "
            "राहू-केतू. राशीवर आधारित वाचनाकडे इथेच सर्वात जास्त सांगण्यासारखे असते, कारण ते ज्या गोचरांबद्दल "
            "बोलते ते खरोखर तितके दीर्घ चालतात.",
        )),
        ("twelve", "बारा राशी आणि त्यांचे पारंपरिक वाचन", (
            "प्रत्येक राशीला एक स्वामी ग्रह, एक तत्त्व आणि एक स्वभाव असतो, आणि पारंपरिक वाचन बहुतांशी याच "
            "तिघांवर उभे असते. मेष, सिंह आणि धनू या अग्नी राशी; वृषभ, कन्या आणि मकर पृथ्वी; मिथुन, तूळ आणि "
            "कुंभ वायू; कर्क, वृश्चिक आणि मीन जल.",
            "व्यवहारात स्वामी तत्त्वापेक्षा अधिक महत्त्वाचा ठरतो, कारण एखाद्या गोचराचा अर्थ बहुधा राशीच्या "
            "स्वामीमार्गेच येतो. शनी मकर आणि कुंभ दोन्हींना एकाच वेळी कसोटी लावत असेल, तर ते शनी दोन्हींचा "
            "स्वामी असल्यामुळे.",
            "तिसरी बाजू स्वभावाची - चर, स्थिर किंवा द्विस्वभाव. मेष, कर्क, तूळ आणि मकर चर; वृषभ, सिंह, "
            "वृश्चिक आणि कुंभ स्थिर; मिथुन, कन्या, धनू आणि मीन द्विस्वभाव. एखादा काळ कसा येतो - अचानक, "
            "हळूहळू, की दोन टप्प्यांत - हे सांगण्यासाठी पारंपरिक वाचन याचा वापर करते.",
        )),
        ("nakshatra", "राशीच्या खाली: नक्षत्र", (
            "भारतीय ज्योतिष त्याच वर्तुळाची दुसऱ्यांदाही विभागणी करते - सत्तावीस नक्षत्रांत, प्रत्येक १३ अंश "
            "२० कलांचे. तुमचे जन्मनक्षत्र म्हणजे जन्माच्या वेळी चंद्र ज्यात होता ते, आणि ते राशीपेक्षा अधिक "
            "सूक्ष्म असते - एका राशीत दोनपेक्षा थोडी अधिक नक्षत्रे येतात.",
            "बहुतेक दैनिक वाचने या पातळीपर्यंत जात नाहीत, आणि जी जातील ती बारा नव्हे तर सत्तावीस वाचने "
            "होतील. नक्षत्राचे सर्वाधिक महत्त्व दशापद्धतीत आहे, जी त्यापासूनच सुरू होते, आणि मुहूर्तात - "
            "एखादे काम सुरू करण्याची वेळ निवडताना.",
        )),
        ("history", "दैनिक राशिभविष्याचे सदर कुठून आले", (
            "मोठ्या वाचकवर्गासाठीची राशीवर आधारित वाचने ज्योतिषापेक्षा कितीतरी अलीकडची आहेत. वर्तमानपत्रातील "
            "सदराची सुरुवात सामान्यतः १९३० पासून मानली जाते, जेव्हा एका ब्रिटिश वृत्तपत्राने नवजात राजकन्या "
            "मार्गारेटच्या कुंडलीवर लेख छापला आणि तो इतका लोकप्रिय ठरला की नियमित झाला. बारा छोटी वाचने "
            "वर्तमानपत्राच्या पानावर मावत; प्रत्येक वाचकाची कुंडली मावत नाही.",
            "भारतात छापील आणि रेडिओवरील राशिभविष्यानेही हाच तर्क स्वीकारला. हे जाणणे महत्त्वाचे कारण हे "
            "स्वरूप - बारा वाचने, प्रत्येक राशीला एक - ही छपाईची मर्यादा आहे, शास्त्रीय सिद्धांत नव्हे. "
            "शास्त्रे कुंडली वाचतात.",
        )),
        ("using", "याचा वापर कसा करावा", (
            "ज्या गोचराचे वर्णन आहे त्यासाठी वाचा, जो परिणाम सुचवला आहे त्यासाठी नव्हे. वाचन सांगत असेल की "
            "शनी तुमच्या वर्षातील कसोटीच्या टप्प्यातून जात आहे, तर उपयोगाचा भाग तो कालखंड आहे, विशेषण नव्हे.",
            "एकच रास सातत्याने वाचा. एका संकेतस्थळावर चंद्ररास आणि दुसऱ्यावर सूर्यरास पाहून त्या दिवशी जे "
            "बरे वाटेल ते स्वीकारणे - हीच ती सवय जी निश्चितपणे काहीच सांगणार नाही.",
            "आणि घाबरवणारे वाचन हे तिथून निघून जाण्याचे कारण माना, पैसे देण्याचे नव्हे. जे वाचन आधी एखादे "
            "संकट सांगते आणि मग त्यावरचा उपाय विकते, ती विक्रीची युक्ती आहे, जिला परंपरा स्वतः दुजोरा देत नाही.",
        )),
        ("limits", "बारापैकी एक वाचन काय असू शकत नाही", (
            "तुमची रास सुमारे सव्वाशे कोटी लोकांसोबत सामायिक आहे. त्या सर्वांसाठी लिहिलेले कोणतेही वाचन "
            "एखाद्या गोचराबद्दलचे विधान आहे, तुमच्या आयुष्याबद्दल नव्हे, आणि जो ते वैयक्तिक भविष्य म्हणून "
            "मांडतो तो अतिशयोक्ती करतो.",
            "परंपरेतील काळजीपूर्वक ज्योतिषी जसे घेतात तसेच घ्या: आकाश काय करत आहे याची एक नोंद, जाणण्यासारखी, "
            "पण स्वतःची कुंडली वाचण्याचा पर्याय नव्हे. इथले कोणतेही राशिभविष्य आजार, अपघात, मृत्यू किंवा "
            "हानीचे भविष्य सांगत नाही, आणि यातले काहीही वैद्यकीय, कायदेशीर किंवा आर्थिक सल्ल्याची जागा घेत नाही.",
            "तुम्हाला खरोखर स्वतःबद्दल काही हवे असेल, तर ते कुंडलीत आहे - तुमची स्वतःची दशा, तुमचे गोचर, "
            "तुमचे लग्न. इथे कुंडली मांडणे मोफत आहे.",
        )),
    ),
    "faqs": (
        ("मी चंद्ररास पाहावी की सूर्यरास?",
         "भारतीय राशिभविष्यासाठी चंद्ररास - इथे रास म्हणजे तेच, आणि ही वाचने त्यासाठीच तयार होतात. तुम्हाला "
         "पाश्चात्त्य राशिभविष्याची सवय असेल, तर तिथे सूर्यरास आणि इथे चंद्ररास वाचणे हा विरोधाभास नसून "
         "सुसंगती आहे: त्या वेगळ्या पद्धती आहेत, आपापल्या भाषेत उत्तर देणाऱ्या."),
        ("दुसरे संकेतस्थळ माझी रास वेगळी का सांगते?",
         "जवळपास नेहमी दोनपैकी एक कारण. एकतर ते संकेतस्थळ सायन राशिचक्रातील तुमची सूर्यरास देते आणि हे "
         "निरयनातील तुमची चंद्ररास घेते, किंवा ते वेगळा अयनांश वापरते. आम्ही लाहिरी वापरतो, जो भारत "
         "सरकारची पंचांगे पाळतात."),
        ("राशिभविष्यासाठी जन्मवेळ लागते का?",
         "एकदा रास माहीत झाल्यावर वाचनासाठी नाही. वेळ तेव्हा लागते जेव्हा चंद्ररासच काढायची असते, कारण "
         "चंद्र जवळपास सव्वादोन दिवसांत रास बदलतो."),
        ("दैनिक राशिभविष्य अचूक असते का?",
         "आकाशाबद्दल ते अचूक आहे - ज्या स्थितींवर ते उभे आहे त्या गणन केलेल्या आहेत, रचलेल्या नाहीत. "
         "राशीवरून वाचलेला गोचर तुमच्या दिवसाबद्दल काही सांगतो का, हा तोच खुला प्रश्न आहे जो ज्योतिषाला "
         "सर्वसाधारणपणे लागू होतो, आणि त्याचे उत्तर आम्ही आमच्या ज्योतिष पानावर स्पष्ट देतो: गणना "
         "खगोलशास्त्र आहे, भविष्यकथनाचे दावे शास्त्रीयदृष्ट्या सिद्ध झालेले नाहीत."),
        ("एकाच राशीसाठी दोन ज्योतिषी वेगळे वाचन का देतात?",
         "कारण व्याख्या हे विवेकाचे काम आहे, आणि कोणता गोचर सर्वाधिक महत्त्वाचा याबद्दल परंपरांत मतभेद आहे. "
         "स्थिती मात्र वेगळ्या नसतात - त्या कोणीही तपासू शकतो."),
        ("राशिभविष्य आणि होरोस्कोप एकच आहेत का?",
         "रोजच्या वापरात होय: दोन्हींचा अर्थ तुमच्या राशीचे वाचन. काटेकोरपणे 'होरोस्कोप' म्हणजे जन्मकुंडलीही, "
         "जी वेगळी आणि कितीतरी मोठी गोष्ट आहे - या संकेतस्थळावरील कुंडली तीच आहे."),
        ("राशिभविष्य किती वेळा वाचावे?",
         "जितके उपयोगी वाटेल तितके, त्याहून अधिक नाही. प्रामाणिक उत्तर असे की दैनिक वाचनात काही साचत जात "
         "नाही: तीनदा वाचून ते अधिक माहिती देत नाही, आणि मासिक किंवा वार्षिक वाचन ज्या संथ गोचरांबद्दल "
         "बोलते त्यांतच सर्वाधिक सामग्री असते."),
        ("जन्मवेळ नेमकी माहीत नसेल तर रास बदलू शकते का?",
         "होय, बदलू शकते. चंद्र जवळपास सव्वादोन दिवसांत रास बदलतो, त्यामुळे बहुतेक वाढदिवसांसाठी नुसत्या "
         "तारखेने भागते - पण जन्म ज्या दिवशी चंद्राने रास बदलली त्याच दिवशी झाला असेल, तर वेळच ठरवते कोणती, "
         "आणि तिच्याशिवाय दोन शक्यता राहतात."),
        ("यात आणि वैयक्तिक अहवालात काय फरक आहे?",
         "व्याप्तीचा. राशिभविष्य आजचे आकाश बारापैकी एका बिंदूतून वाचते. अहवाल तुमची कुंडली वाचतो: तुमचे "
         "लग्न, प्रत्येक ग्रह कोणत्या भावात आहे, तुम्ही कोणत्या दशेत आहात, कोणते गोचर तुमच्याच संवेदनशील "
         "अंशांवरून जात आहेत. पहिले आकाशाबद्दल आहे, दुसरे तुमच्या कुंडलीबद्दल."),
        ("एकाच राशीचे वाचन दुसऱ्या दिवशी वेगळे का असते?",
         "कारण आकाश पुढे सरकले. संपूर्ण प्रक्रिया हीच आहे: चंद्राने रास किंवा तिथी बदलली आणि वाचन त्यामागे "
         "गेले. ज्या संकेतस्थळाचे दैनिक वाचन बदलतच नाही, शंका त्यावर घ्यायला हवी."),
    ),
}

#: THE CROSS-LINK'S TEXT LIVES HERE, not in the hub's label table. My first version read it from
#: `labels.guide_more`, which does not exist - Jinja renders an undefined as empty, so the page
#: carried <a href="/astrology"></a>: a link with no text, which is worse than no link at all for
#: anyone using a screen reader and worth nothing to a crawler. A test now fails on an empty anchor.

#: Published languages, by the same rule as the pillar page: a language is here only when its copy
#: is complete, and the template renders nothing for a language that is not.
GUIDES = {"en": EN, "hi": HI, "mr": MR}
