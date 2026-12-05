"""Copy for the Grahan (eclipse) year pages, in the three trees.

WHAT THIS PAGE KNOWS THAT THE COMPETITION DOES NOT. Most pages ranking for "grahan 2027" list every
eclipse on Earth, including the ones nobody in India can see, and say nothing about which are
observed as a grahan. The engine answers both questions per eclipse - `visible_in_india` and
`observed_as_grahan` are separate fields - and gives the times and the fraction covered per city.

A NUMBER IN PROSE IS A PIN NOBODY TESTS, so no sentence in this file states how many eclipses there
are, how many are visible, or how many are grahans. 2027 has five, three visible and one grahan;
2028 has five, two visible and two grahans. A sentence written from one year's figures would simply
be false on the next page. The counts reach the page through {count}, {solar}, {lunar}, {visible}
and {grahan}, computed at render time.

THE SAME RULE APPLIES TO MAGNITUDE, and it caught me out once already. I wrote "partial from India
at magnitude 0.30" in a report and it was approved back to me as the line the page must carry. It is
the default city's figure: for 2 August 2027 the engine gives Mumbai 0.43 and Delhi 0.17, two and a
half times apart. So the page prints the city table and no national figure at all.
"""

from __future__ import annotations

COPY: dict[str, dict] = {
    "en": {
        "title": "Grahan {year} - Solar and Lunar Eclipse Dates in India",
        "meta": ("Grahan {year}: every solar and lunar eclipse with the dates, which are visible "
                 "from India, the times in your city, and which one sutak is observed for."),
        "h1": "Grahan {year}: Eclipse Dates for India",
        "lede": ("Every eclipse of {year}, with the two questions most lists leave out: can you see "
                 "it from India, and is it observed as a grahan? They are different questions, and "
                 "they do not have the same answer."),
        "all_heading": "Every eclipse of {year}",
        "visible_heading": "Which ones you can see from India",
        "visible_body": ("An eclipse is only an event where it is above the horizon at the time. The "
                         "ones marked below as not visible happen while it is daylight here, or "
                         "while the Moon is down - there is nothing to look for, and nothing is "
                         "observed for them."),
        "grahan_heading": "Which one is a grahan, and what sutak follows",
        "grahan_body": ("A penumbral lunar eclipse is the Moon passing through the outer shadow. It "
                        "dims very slightly, and most people looking up would see an ordinary full "
                        "Moon. Sutak is not kept for one. That is why a year can have more eclipses "
                        "visible from India than it has grahans - the counts above are this year's, "
                        "not a rule."),
        "city_heading": "Times where you are",
        "city_body": ("How much of the Sun or Moon is covered depends on where you stand, and the "
                      "spread across India is wider than people expect. Each line is computed for "
                      "that city rather than adjusted from one national figure."),
        "sutak_heading": "Sutak",
        "sutak_body": ("Sutak is kept in the hours before a visible eclipse - traditionally about "
                       "twelve before a solar one and nine before a lunar one, counted back from "
                       "when it begins where you are, so the city table above is what decides it. "
                       "Temples close, cooked food kept through it is avoided, and bathing follows "
                       "the end. Families and sampradayas differ on the details, and your own "
                       "tradition decides them, not this page."),
        "chart_heading": "Where it falls in your own chart",
        "chart_body": ("An eclipse happens in a particular sign and nakshatra, shown in the table. "
                       "Traditional reading pays attention to whether that is close to something in "
                       "your own chart - your Moon, your ascendant, a dasha lord. That depends on "
                       "your chart rather than your sun sign, so the only honest way to answer it "
                       "is from your birth details."),
        "chart_cta": "See your own chart, free",
        "nothing_heading": "What this page will not do",
        "nothing_body": ("It will not tell you an eclipse will harm you, and it will not sell you a "
                         "stone to prevent one. An eclipse is an alignment that can be calculated "
                         "centuries ahead, which is why these dates agree with every almanac. What "
                         "tradition makes of it is practice, and practice is yours."),
        "safety": ("Never look at a solar eclipse with your eyes, through sunglasses, exposed film "
                   "or smoked glass. Use a certified solar filter, or watch a projection."),
        "table": {"date": "Date", "what": "Eclipse", "visible": "Visible from India",
                  "grahan": "Grahan", "time": "Time (IST)", "sign": "Sign", "nakshatra": "Nakshatra",
                  "city": "City", "starts": "Starts", "maximum": "Maximum", "ends": "Ends",
                  "covered": "Fraction covered"},
        "yes": "Yes", "no": "No", "none_visible": "None of this year's eclipses is visible from India.",
        "solar": "Solar", "lunar": "Lunar",
        "kinds": {"total": "total", "annular": "annular", "partial": "partial",
                  "penumbral": "penumbral", "hybrid": "hybrid"},
        "faqs": (
            ("How many eclipses are there in {year}?",
             "{count} in all - {solar} solar and {lunar} lunar. {visible} can be seen from India, "
             "and {grahan} of those is observed as a grahan. The table above lists each one."),
            ("Which eclipse of {year} is visible in India?",
             "The visible ones are marked in the table with their times. Visible is not the same as "
             "significant: a penumbral lunar eclipse is technically visible and looks like an "
             "ordinary full Moon to anyone glancing up."),
            ("Is sutak observed for every eclipse?",
             "No. Sutak is kept for an eclipse visible where you are, and not for a penumbral lunar "
             "eclipse at all. An eclipse below your horizon is not an event where you stand."),
            ("What is the difference between a total, annular and partial eclipse?",
             "In a total solar eclipse the Moon covers the Sun completely; in an annular one it is "
             "slightly too far away and leaves a ring of sun; in a partial one only part is "
             "covered. The same eclipse is total on its central track and partial seen from further "
             "away - which is how a total eclipse can still be partial from India."),
            ("Can I look at a solar eclipse?",
             "Not with your eyes, and not through sunglasses, exposed film or smoked glass - any of "
             "those can cost you your sight. Use a certified solar filter or watch a projection. "
             "This is the one line on this page that is not about tradition."),
            ("What is done during a grahan?",
             "Traditionally: the sutak hours are kept, cooked food held through it is avoided, "
             "people chant or sit quietly, and a bath follows the end. Nothing here needs to be "
             "bought, and anybody selling a remedy for an eclipse is selling you something."),
            ("Does an eclipse affect my rashi?",
             "It falls in one sign and nakshatra, which the table gives, and traditional reading "
             "looks at whether that is near something in your own chart. Twelve predictions for "
             "twelve sun signs cannot answer it; your own chart can."),
            ("Why do eclipse dates differ between calendars?",
             "For the astronomy they do not - these are computed with the Swiss Ephemeris and agree "
             "with any almanac. What differs is which eclipses a calendar bothers to list, because "
             "many leave out the ones not visible locally."),
            ("Are the times on this page for my city?",
             "The table gives several cities across India. If yours is not listed, the nearest is "
             "close for the start and end - but read the covered column from the city itself, "
             "because that figure varies across the country more than the timings do."),
            ("When is the next eclipse?",
             "There are between four and seven a year worldwide, in a cycle of roughly eighteen "
             "years, so most are not visible from any one place. The next year's page lists them "
             "once that year's panchang is published."),
        ),
    },
    "hi": {
        "title": "ग्रहण {year} - सूर्य और चंद्र ग्रहण की तारीखें",
        "meta": ("ग्रहण {year}: हर सूर्य और चंद्र ग्रहण की तारीख, भारत से कौन दिखेगा, आपके शहर का "
                 "समय, और सूतक किस पर लगता है।"),
        "h1": "ग्रहण {year}: भारत के लिए तारीखें और समय",
        "lede": ("{year} का हर ग्रहण, उन दो सवालों के साथ जो बाकी सूचियाँ छोड़ देती हैं: भारत से "
                 "दिखेगा या नहीं, और ग्रहण माना जाएगा या नहीं। ये दो अलग सवाल हैं और इनके जवाब एक "
                 "जैसे नहीं हैं।"),
        "all_heading": "{year} के सभी ग्रहण",
        "visible_heading": "भारत से कौन-कौन दिखेंगे",
        "visible_body": ("ग्रहण वहीं घटना है जहाँ वह उस समय क्षितिज के ऊपर हो। नीचे जिन्हें 'नहीं "
                         "दिखेगा' लिखा है, वे यहाँ दिन में पड़ते हैं या चंद्रमा डूबा होता है - "
                         "देखने के लिए कुछ नहीं होता, और उन पर कुछ नहीं माना जाता।"),
        "grahan_heading": "ग्रहण कौन है, और सूतक किस पर",
        "grahan_body": ("उपच्छाया चंद्रग्रहण में चंद्रमा पृथ्वी की बाहरी छाया से गुजरता है। वह बहुत "
                        "थोड़ा मंद पड़ता है और ऊपर देखने वाले को साधारण पूर्णिमा का चाँद ही दिखता "
                        "है। उस पर सूतक नहीं लगता। इसीलिए किसी वर्ष में भारत से दिखने वाले ग्रहणों "
                        "की संख्या, माने जाने वाले ग्रहणों से अधिक हो सकती है - ऊपर की संख्याएँ इस "
                        "वर्ष की हैं, कोई नियम नहीं।"),
        "city_heading": "आपके शहर का समय",
        "city_body": ("सूर्य या चंद्रमा का कितना भाग ढकेगा, यह इस पर निर्भर करता है कि आप कहाँ खड़े "
                      "हैं, और भारत भर में यह अंतर लोगों की अपेक्षा से अधिक है। नीचे हर पंक्ति उसी "
                      "शहर के लिए गणित है, किसी एक राष्ट्रीय आँकड़े से समायोजित नहीं।"),
        "sutak_heading": "सूतक",
        "sutak_body": ("सूतक दिखने वाले ग्रहण से पहले के घंटों में रखा जाता है - परंपरा से सूर्य "
                       "ग्रहण पर लगभग बारह और चंद्र ग्रहण पर नौ घंटे, वहीं से गिनकर जहाँ वह शुरू "
                       "होता है, इसलिए ऊपर का शहर-वार समय ही इसे तय करता है। मंदिर बंद रहते हैं, "
                       "बना भोजन रखा नहीं जाता, और अंत के बाद स्नान होता है। विवरण परिवार और "
                       "संप्रदाय से बदलते हैं, और वह आपकी परंपरा तय करती है, यह पृष्ठ नहीं।"),
        "chart_heading": "आपकी कुंडली में कहाँ पड़ता है",
        "chart_body": ("ग्रहण किसी एक राशि और नक्षत्र में होता है, जो तालिका में दिया है। परंपरागत "
                       "विचार देखता है कि वह आपकी कुंडली की किसी चीज़ के निकट है या नहीं - आपका "
                       "चंद्र, लग्न, या दशा का स्वामी। यह आपकी कुंडली पर निर्भर है, सूर्य राशि पर "
                       "नहीं, इसलिए ईमानदार उत्तर जन्म विवरण से ही बनता है।"),
        "chart_cta": "अपनी कुंडली मुफ़्त देखिए",
        "nothing_heading": "यह पृष्ठ क्या नहीं करेगा",
        "nothing_body": ("यह नहीं कहेगा कि ग्रहण आपको हानि पहुँचाएगा, और न ही उसे रोकने के लिए कोई "
                         "रत्न बेचेगा। ग्रहण एक ऐसी स्थिति है जिसकी गणना सदियों पहले हो सकती है, "
                         "इसीलिए ये तारीखें हर पंचांग से मिलती हैं। उसका अर्थ परंपरा तय करती है, और "
                         "परंपरा आपकी है।"),
        "safety": ("सूर्य ग्रहण को कभी खुली आँखों से, धूप के चश्मे, एक्सपोज़ की हुई फ़िल्म या काँच "
                   "से न देखें। प्रमाणित सोलर फ़िल्टर लें, या छाया-प्रक्षेपण से देखें।"),
        "table": {"date": "तारीख", "what": "ग्रहण", "visible": "भारत से दिखेगा",
                  "grahan": "ग्रहण माना जाएगा", "time": "समय (IST)", "sign": "राशि",
                  "nakshatra": "नक्षत्र", "city": "शहर", "starts": "आरंभ", "maximum": "मध्य",
                  "ends": "समाप्ति", "covered": "कितना ढकेगा"},
        "yes": "हाँ", "no": "नहीं",
        "none_visible": "इस वर्ष का कोई ग्रहण भारत से नहीं दिखेगा।",
        "solar": "सूर्य", "lunar": "चंद्र",
        "kinds": {"total": "पूर्ण", "annular": "वलयाकार", "partial": "आंशिक",
                  "penumbral": "उपच्छाया", "hybrid": "संकर"},
        "faqs": (
            ("{year} में कितने ग्रहण हैं?",
             "कुल {count} - {solar} सूर्य और {lunar} चंद्र। इनमें {visible} भारत से दिखेंगे, और "
             "उनमें {grahan} को ग्रहण माना जाएगा। तालिका में हर एक दिया है।"),
            ("{year} में भारत में कौन सा ग्रहण दिखेगा?",
             "जो दिखेंगे वे तालिका में समय के साथ चिह्नित हैं। दिखना और महत्व एक बात नहीं: उपच्छाया "
             "चंद्रग्रहण तकनीकी रूप से दिखता है पर ऊपर देखने वाले को साधारण चाँद लगता है।"),
            ("क्या हर ग्रहण पर सूतक लगता है?",
             "नहीं। सूतक वहीं लगता है जहाँ ग्रहण दिख रहा हो, और उपच्छाया चंद्रग्रहण पर नहीं लगता। "
             "जो ग्रहण आपके क्षितिज के नीचे है, वह आपके यहाँ घटना ही नहीं है।"),
            ("पूर्ण, वलयाकार और आंशिक ग्रहण में क्या अंतर है?",
             "पूर्ण सूर्यग्रहण में चंद्रमा सूर्य को पूरा ढक लेता है; वलयाकार में वह कुछ दूर होता है "
             "और सूर्य की वलय बची रहती है; आंशिक में कुछ भाग ही ढकता है। एक ही ग्रहण अपनी केंद्र-रेखा "
             "पर पूर्ण और दूर से आंशिक होता है - इसी से पूर्ण ग्रहण भारत से आंशिक हो सकता है।"),
            ("क्या सूर्य ग्रहण देख सकते हैं?",
             "खुली आँखों से नहीं, और धूप के चश्मे, फ़िल्म या काँच से भी नहीं - इनमें से कोई भी आपकी "
             "दृष्टि ले सकता है। प्रमाणित सोलर फ़िल्टर लें या प्रक्षेपण से देखें। इस पृष्ठ की यही "
             "एक बात परंपरा की नहीं है।"),
            ("ग्रहण के समय क्या किया जाता है?",
             "परंपरा से: सूतक का समय रखा जाता है, बना हुआ भोजन रखा नहीं जाता, जप या मौन किया जाता "
             "है, और अंत पर स्नान होता है। इसमें कुछ भी ख़रीदने की ज़रूरत नहीं, और ग्रहण का उपाय "
             "बेचने वाला आपको कुछ बेच रहा है।"),
            ("ग्रहण का मेरी राशि पर असर होता है?",
             "वह एक राशि और नक्षत्र में पड़ता है, जो तालिका में है, और परंपरागत विचार देखता है कि वह "
             "आपकी कुंडली की किसी चीज़ के पास है या नहीं। बारह राशियों के बारह वाक्य इसका उत्तर नहीं "
             "दे सकते; आपकी कुंडली दे सकती है।"),
            ("पंचांगों में ग्रहण की तारीखें अलग क्यों दिखती हैं?",
             "खगोल की दृष्टि से अलग नहीं हैं - ये स्विस एफेमेरिस से गणित हैं और हर पंचांग से मिलती "
             "हैं। अंतर इसमें है कि कौन सा पंचांग किन ग्रहणों को छापता है, क्योंकि बहुत से वे छोड़ "
             "देते हैं जो स्थानीय रूप से नहीं दिखते।"),
            ("तालिका का समय मेरे शहर का है?",
             "तालिका में भारत के कई शहर हैं। आपका न हो तो निकटतम शहर आरंभ और समाप्ति के लिए पास है - "
             "पर 'कितना ढकेगा' उसी शहर से पढ़िए, क्योंकि वह आँकड़ा देश भर में समय से अधिक बदलता है।"),
            ("अगला ग्रहण कब है?",
             "विश्व भर में वर्ष में चार से सात होते हैं, लगभग अठारह वर्ष के चक्र में, इसलिए अधिकांश "
             "किसी एक जगह से नहीं दिखते। अगले वर्ष का पृष्ठ उस वर्ष का पंचांग बनने पर उन्हें देगा।"),
        ),
    },
    "mr": {
        "title": "ग्रहण {year} - सूर्य आणि चंद्रग्रहणाच्या तारखा",
        "meta": ("ग्रहण {year}: प्रत्येक सूर्य व चंद्रग्रहणाची तारीख, भारतातून कोणते दिसेल, तुमच्या "
                 "शहरातील वेळ, आणि सुतक कशावर पाळले जाते."),
        "h1": "ग्रहण {year}: भारतासाठी तारखा आणि वेळा",
        "lede": ("{year} मधील प्रत्येक ग्रहण, त्या दोन प्रश्नांसह जे इतर याद्या वगळतात: भारतातून "
                 "दिसेल का, आणि ग्रहण मानले जाईल का? हे दोन वेगळे प्रश्न आहेत आणि त्यांची उत्तरे "
                 "एकसारखी नाहीत."),
        "all_heading": "{year} मधील सर्व ग्रहणे",
        "visible_heading": "भारतातून कोणती दिसतील",
        "visible_body": ("ग्रहण ही घटना तिथेच आहे जिथे ते त्या वेळी क्षितिजावर असेल. खाली 'दिसणार "
                         "नाही' असे लिहिलेली इथे दिवसा घडतात किंवा चंद्र मावळलेला असतो - पाहण्यासारखे "
                         "काहीच नसते, आणि त्यांवर काही पाळले जात नाही."),
        "grahan_heading": "ग्रहण कोणते, आणि सुतक कशावर",
        "grahan_body": ("उपछाया चंद्रग्रहणात चंद्र पृथ्वीच्या बाहेरील छायेतून जातो. तो अगदी थोडा "
                        "मंद होतो आणि वर पाहणाऱ्याला साधारण पौर्णिमेचा चंद्रच दिसतो. त्यावर सुतक "
                        "पाळले जात नाही. म्हणूनच एखाद्या वर्षी भारतातून दिसणाऱ्या ग्रहणांची संख्या "
                        "मानल्या जाणाऱ्या ग्रहणांपेक्षा जास्त असू शकते - वरील आकडे या वर्षाचे आहेत, "
                        "नियम नाही."),
        "city_heading": "तुमच्या शहरातील वेळ",
        "city_body": ("सूर्य किंवा चंद्राचा किती भाग झाकला जाईल हे तुम्ही कुठे उभे आहात यावर अवलंबून "
                      "असते, आणि भारतभर हा फरक लोकांच्या अपेक्षेपेक्षा मोठा आहे. खालील प्रत्येक ओळ "
                      "त्या शहरासाठी गणित केलेली आहे, एका राष्ट्रीय आकड्यावरून जुळवलेली नाही."),
        "sutak_heading": "सुतक",
        "sutak_body": ("सुतक दिसणाऱ्या ग्रहणाच्या आधीच्या तासांत पाळले जाते - परंपरेने सूर्यग्रहणाला "
                       "सुमारे बारा आणि चंद्रग्रहणाला नऊ तास, ते जिथे सुरू होते तिथून मागे मोजून, "
                       "म्हणून वरील शहरनिहाय वेळच हे ठरवते. देवळे बंद राहतात, शिजवलेले अन्न ठेवले "
                       "जात नाही, आणि शेवटी स्नान होते. तपशील कुटुंब आणि संप्रदायानुसार बदलतात, आणि "
                       "ते तुमची परंपरा ठरवते, हे पान नाही."),
        "chart_heading": "तुमच्या कुंडलीत कुठे पडते",
        "chart_body": ("ग्रहण एका राशीत आणि नक्षत्रात होते, जे तक्त्यात दिले आहे. पारंपरिक विचार "
                       "पाहतो की ते तुमच्या कुंडलीतील कशाच्या जवळ आहे का - तुमचा चंद्र, लग्न, किंवा "
                       "दशेचा स्वामी. हे तुमच्या कुंडलीवर अवलंबून आहे, सूर्यराशीवर नाही, म्हणून "
                       "प्रामाणिक उत्तर जन्मतपशिलांवरूनच मिळते."),
        "chart_cta": "तुमची कुंडली मोफत पाहा",
        "nothing_heading": "हे पान काय करणार नाही",
        "nothing_body": ("ग्रहण तुमचे नुकसान करेल असे हे सांगणार नाही, आणि ते टाळण्यासाठी रत्न विकणार "
                         "नाही. ग्रहण ही अशी स्थिती आहे जिचे गणित शतके आधी करता येते, म्हणूनच या "
                         "तारखा प्रत्येक पंचांगाशी जुळतात. त्याचा अर्थ परंपरा ठरवते, आणि परंपरा "
                         "तुमची आहे."),
        "safety": ("सूर्यग्रहण कधीही उघड्या डोळ्यांनी, गॉगल, एक्सपोज केलेली फिल्म किंवा काजळी "
                   "लावलेल्या काचेतून पाहू नका. प्रमाणित सोलर फिल्टर वापरा, किंवा प्रक्षेपणातून पाहा."),
        "table": {"date": "तारीख", "what": "ग्रहण", "visible": "भारतातून दिसेल",
                  "grahan": "ग्रहण मानले जाईल", "time": "वेळ (IST)", "sign": "राशी",
                  "nakshatra": "नक्षत्र", "city": "शहर", "starts": "आरंभ", "maximum": "मध्य",
                  "ends": "समाप्ती", "covered": "किती झाकेल"},
        "yes": "होय", "no": "नाही",
        "none_visible": "या वर्षीचे कोणतेही ग्रहण भारतातून दिसणार नाही.",
        "solar": "सूर्य", "lunar": "चंद्र",
        "kinds": {"total": "खग्रास", "annular": "कंकणाकृती", "partial": "खंडग्रास",
                  "penumbral": "उपछाया", "hybrid": "संकर"},
        "faqs": (
            ("{year} मध्ये किती ग्रहणे आहेत?",
             "एकूण {count} - {solar} सूर्य आणि {lunar} चंद्र. त्यांपैकी {visible} भारतातून दिसतील, "
             "आणि त्यांतील {grahan} ग्रहण मानले जाईल. तक्त्यात प्रत्येक दिले आहे."),
            ("{year} मध्ये भारतात कोणते ग्रहण दिसेल?",
             "जी दिसतील ती तक्त्यात वेळेसह चिन्हांकित आहेत. दिसणे आणि महत्त्व एक नाही: उपछाया "
             "चंद्रग्रहण तांत्रिकदृष्ट्या दिसते पण वर पाहणाऱ्याला साधारण चंद्रच वाटतो."),
            ("प्रत्येक ग्रहणावर सुतक पाळले जाते का?",
             "नाही. सुतक तिथेच पाळले जाते जिथे ग्रहण दिसते, आणि उपछाया चंद्रग्रहणावर पाळले जात "
             "नाही. तुमच्या क्षितिजाखालचे ग्रहण तुमच्याकडे घटनाच नाही."),
            ("खग्रास, कंकणाकृती आणि खंडग्रास यांत काय फरक?",
             "खग्रास सूर्यग्रहणात चंद्र सूर्याला पूर्ण झाकतो; कंकणाकृतीत तो थोडा दूर असतो आणि "
             "सूर्याची कडी शिल्लक राहते; खंडग्रासात काही भागच झाकतो. एकच ग्रहण त्याच्या मध्यरेषेवर "
             "खग्रास आणि दूरवरून खंडग्रास असते - त्यामुळेच खग्रास ग्रहण भारतातून खंडग्रास असू शकते."),
            ("सूर्यग्रहण पाहता येते का?",
             "उघड्या डोळ्यांनी नाही, आणि गॉगल, फिल्म किंवा काजळीच्या काचेतूनही नाही - यांपैकी काहीही "
             "तुमची दृष्टी घेऊ शकते. प्रमाणित सोलर फिल्टर वापरा किंवा प्रक्षेपणातून पाहा. या पानावरील "
             "हीच एक गोष्ट परंपरेबद्दल नाही."),
            ("ग्रहणाच्या वेळी काय केले जाते?",
             "परंपरेने: सुतकाचा काळ पाळला जातो, शिजवलेले अन्न ठेवले जात नाही, जप किंवा मौन केले जाते, "
             "आणि शेवटी स्नान होते. यात काहीही विकत घ्यावे लागत नाही, आणि ग्रहणावर उपाय विकणारा "
             "तुम्हाला काहीतरी विकत आहे."),
            ("ग्रहणाचा माझ्या राशीवर परिणाम होतो का?",
             "ते एका राशीत आणि नक्षत्रात पडते, जे तक्त्यात आहे, आणि पारंपरिक विचार पाहतो की ते "
             "तुमच्या कुंडलीतील कशाच्या जवळ आहे का. बारा राशींची बारा वाक्ये याचे उत्तर देऊ शकत "
             "नाहीत; तुमची कुंडली देऊ शकते."),
            ("पंचांगांमध्ये ग्रहणाच्या तारखा वेगळ्या का दिसतात?",
             "खगोलशास्त्रीयदृष्ट्या वेगळ्या नाहीत - या स्विस एफेमेरिसने गणित केल्या आहेत आणि "
             "प्रत्येक पंचांगाशी जुळतात. फरक इतकाच की कोणते पंचांग कोणती ग्रहणे छापते, कारण बरीच "
             "स्थानिक पातळीवर न दिसणारी वगळतात."),
            ("तक्त्यातील वेळा माझ्या शहराच्या आहेत का?",
             "तक्त्यात भारतातील अनेक शहरे आहेत. तुमचे नसेल तर जवळचे शहर आरंभ-समाप्तीसाठी जवळपास "
             "बरोबर आहे - पण 'किती झाकेल' ते त्याच शहरावरून वाचा, कारण तो आकडा देशभर वेळेपेक्षा "
             "जास्त बदलतो."),
            ("पुढचे ग्रहण कधी?",
             "जगभर वर्षात चार ते सात होतात, सुमारे अठरा वर्षांच्या चक्रात, म्हणून बरीचशी एका "
             "ठिकाणाहून दिसत नाहीत. पुढील वर्षाचे पान त्या वर्षाचे पंचांग तयार झाल्यावर ती देईल."),
        ),
    },
}
