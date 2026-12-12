"""Diwali, the year's calendar, and the ekadashis - all computed, none written.

NOT `festival_pages.py`, which already exists and serves /muhurat/{festival}-{year}: the per-city
puja windows for one named festival on one named evening. This module is the year-wide view -
every festival's date, the ekadashis, the amavasyas and the purnimas - and it imports that module's
answer for Dhanteras and Lakshmi puja rather than computing those two a second way.

The dates come from app/engine/hindu_calendar.py and the Lakshmi puja windows from
app/engine/festivals.py, which is the module that decides an evening observance by the tithi at
pradosh. Nothing on these pages is stored or generated, so a year rolls over by adding it to
i18n.YEAR_PAGES and nothing else.

WHERE PANCHANGS DISAGREE, THE PAGE SAYS SO rather than picking one and sounding certain. A family
acts on these dates. Two things are said out loud: that a festival is dated by the tithi at sunrise
while an evening observance is decided at pradosh, and that local panchangs can differ by a day.
"""
from __future__ import annotations

from fastapi import Request
from fastapi.responses import HTMLResponse, Response

from app.engine import festivals as festival_engine
from app.engine import hindu_calendar as calendar
from app.web import i18n
from app.web.muhurat_year import MONTH_NAMES

CITIES = festival_engine.MAJOR_CITIES

TITLES = {
    "diwali-year": {
        "en": ("Diwali {year}: date and Lakshmi Puja muhurat",
               "Diwali {year} - Date and Lakshmi Puja Muhurat by City"),
        "hi": ("दिवाली {year}: तारीख़ और लक्ष्मी पूजा मुहूर्त",
               "दिवाली {year} - Diwali Date aur Lakshmi Puja Muhurat"),
        "mr": ("दिवाळी {year}: तारीख आणि लक्ष्मी पूजन मुहूर्त",
               "दिवाळी {year} - Diwali Tarikh ani Lakshmi Pujan Muhurat"),
    },
    "hindu-calendar": {
        "en": ("Hindu calendar {year}: every festival, month by month",
               "Hindu Calendar {year} - Festival Dates, Ekadashi, Purnima"),
        "hi": ("हिंदू कैलेंडर {year}: सभी त्योहार, महीने के अनुसार",
               "हिंदू कैलेंडर {year} - Hindu Calendar aur Tyohar"),
        "mr": ("हिंदू दिनदर्शिका {year}: सर्व सण, महिन्यानुसार",
               "हिंदू दिनदर्शिका {year} - Hindu Calendar ani San"),
    },
    "ekadashi-year": {
        "en": ("Ekadashi {year}: every fasting date",
               "Ekadashi {year} - All Dates, Shukla and Krishna Paksha"),
        "hi": ("एकादशी {year}: सभी व्रत तिथियाँ",
               "एकादशी {year} - Ekadashi Vrat Dates"),
        "mr": ("एकादशी {year}: सर्व व्रत तारखा",
               "एकादशी {year} - Ekadashi Vrat Tarkha"),
    },
}

COPY = {
    "en": {
        "diwali_lede": "Diwali {year} falls on {date}. The Lakshmi Puja muhurat below is computed "
                       "for each city from its own sunset, because the window is decided by the "
                       "tithi at pradosh and that moment is not the same in Mumbai and Kolkata.",
        "calendar_lede": "Every major festival of {year} with its date, month by month, plus the "
                         "year's ekadashis, amavasyas and purnimas. Computed with Swiss Ephemeris.",
        "ekadashi_lede": "All {n} ekadashis of {year}, with the paksha each one falls in.",
        "ekadashi_meta": "Every ekadashi date in {year} - all {n} of them, shukla and krishna "
                         "paksha, computed with Swiss Ephemeris from the tithi at sunrise.",
        "diwali_meta": "Diwali {year} is on {date}. Lakshmi Puja muhurat computed for eight major "
                       "cities from each one's own sunset, with the pradosh window.",
        "calendar_meta": "Every Hindu festival of {year} month by month, with the ekadashi, "
                         "amavasya and purnima dates - computed, not copied.",
        "muhurat_heading": "Lakshmi Puja muhurat by city",
        "city": "City", "from": "From", "to": "To", "date": "Date", "festival": "Festival",
        "paksha": "Paksha", "tithi": "Tithi",
        "ekadashi_heading": "Ekadashi dates",
        "amavasya_heading": "Amavasya dates",
        "purnima_heading": "Purnima dates",
        "convention_heading": "How these dates are decided",
        "convention": "A festival is dated by the tithi running at sunrise, which is how a panchang "
                      "names a day. An observance done in the evening - Dhanteras and Lakshmi Puja "
                      "- is decided by the tithi at pradosh instead, because a tithi lasts about "
                      "23 hours 37 minutes and the one at sunset is often the next one. Local "
                      "panchangs can still differ by a day; where yours does, follow it.",
        "weekday": "Day",
        "tithi_table_note": ("Dates only - these tithis carry no individual names in our panchang, "
                             "so the table gives the day of the week instead, which is what people "
                             "actually plan around."),
        "smarta": "Smarta",
        "vaishnava": "Vaishnava (ISKCON)",
        "same_ekadashi_note": ("One ekadashi here has two dates, because that tithi is current at two "
                               "sunrises. Smarta observance keeps the first day and Vaishnava the "
                               "second, which is how printed panchangs resolve it. Some traditions "
                               "also observe other ekadashis a day later, on dwadashi, where dashami "
                               "touches the sunrise - we do not calculate that, so for anything you "
                               "are fasting on, follow the panchang your family keeps."),
        "faq_heading": "Common questions",
        "faqs_calendar": (
            ("How are these {year} festival dates calculated?",
             "Each from the tithi, nakshatra and the Sun's position computed with the Swiss "
             "Ephemeris and the Lahiri ayanamsa - the standard professional panchang software uses. "
             "Nothing here is copied from another calendar."),
            ("Why does my local panchang show a different date?",
             "A festival is dated by the tithi running at sunrise, and sunrise differs across the "
             "country, so a tithi beginning late in the day can be current at sunrise in one place "
             "and not another. Where your panchang differs, follow it - it is computed for where "
             "you are."),
            ("How many ekadashis, purnimas and amavasyas are there in {year}?",
             "{n_ekadashi} ekadashi dates, {n_purnima} purnimas and {n_amavasya} amavasyas, all "
             "listed on this page. The ekadashi count can pass twenty-four when one tithi is "
             "current at two sunrises."),
            ("What is the difference between shukla and krishna paksha?",
             "Shukla paksha is the waxing fortnight, new Moon to full Moon; krishna paksha is the "
             "waning one. Each has its own ekadashi, which is why there are two a lunar month."),
            ("Which festivals are decided at sunset rather than sunrise?",
             "The evening observances, Dhanteras and Lakshmi Puja among them. A tithi lasts about "
             "23 hours 37 minutes, so the one running at sunset is often the next one, and dating "
             "those by sunrise would put them on the wrong evening."),
            ("Is this calendar for the whole of India?",
             "The dates are computed for a reference longitude, as a printed panchang is. The "
             "evening muhurats are computed per city, because those depend on that city's sunset."),
            ("Can I print this calendar?",
             "Yes - the printable version is linked at the top of the page."),
            ("What does amavasya mean for shradh and tarpan?",
             "Amavasya is the traditional day for offerings to ancestors and the dates are above. "
             "What is done on them is family practice, and this page does not prescribe it."),
        ),
        "print": "Printable calendar (PDF)",
        "cta_panchang": "Today's panchang",
        "cta_muhurat": "Auspicious dates for {year}",
    },
    "hi": {
        "diwali_lede": "दिवाली {year} को {date} है। नीचे दिया लक्ष्मी पूजा मुहूर्त हर शहर के अपने "
                       "सूर्यास्त से निकाला गया है, क्योंकि यह समय प्रदोष की तिथि से तय होता है और "
                       "वह क्षण मुंबई और कोलकाता में एक नहीं होता।",
        "calendar_lede": "{year} के सभी प्रमुख त्योहार तिथि सहित, महीने के अनुसार, और साथ में वर्ष "
                         "की एकादशियाँ, अमावस्याएँ और पूर्णिमाएँ। Swiss Ephemeris से गणना की गई।",
        "ekadashi_lede": "{year} की सभी {n} एकादशियाँ, हर एक का पक्ष सहित।",
        "ekadashi_meta": "{year} की हर एकादशी तिथि - कुल {n}, शुक्ल और कृष्ण पक्ष दोनों, "
                         "सूर्योदय की तिथि से Swiss Ephemeris द्वारा गणना की गई।",
        "diwali_meta": "दिवाली {year} {date} को है। आठ बड़े शहरों के अपने सूर्यास्त से निकाला गया "
                       "लक्ष्मी पूजा मुहूर्त, प्रदोष काल सहित।",
        "calendar_meta": "{year} के सभी हिंदू त्योहार महीने के अनुसार, साथ में एकादशी, अमावस्या "
                         "और पूर्णिमा की तिथियाँ - गणना की गई, कहीं से ली नहीं।",
        "muhurat_heading": "शहर के अनुसार लक्ष्मी पूजा मुहूर्त",
        "city": "शहर", "from": "से", "to": "तक", "date": "तारीख़", "festival": "त्योहार",
        "paksha": "पक्ष", "tithi": "तिथि",
        "ekadashi_heading": "एकादशी तिथियाँ",
        "amavasya_heading": "अमावस्या तिथियाँ",
        "purnima_heading": "पूर्णिमा तिथियाँ",
        "convention_heading": "ये तिथियाँ कैसे तय होती हैं",
        "convention": "त्योहार की तिथि सूर्योदय के समय चल रही तिथि से तय होती है - पंचांग इसी तरह "
                      "दिन का नाम रखता है। शाम को किया जाने वाला अनुष्ठान - धनतेरस और लक्ष्मी पूजा "
                      "- प्रदोष की तिथि से तय होता है, क्योंकि तिथि लगभग 23 घंटे 37 मिनट चलती है "
                      "और सूर्यास्त की तिथि अक्सर अगली होती है। स्थानीय पंचांग एक दिन अलग हो सकता "
                      "है; जहाँ आपका अलग हो, उसी का पालन करें।",
        "weekday": "दिन",
        "tithi_table_note": ("केवल तारीखें - हमारे पंचांग में इन तिथियों के अलग नाम नहीं हैं, इसलिए "
                             "तालिका में उनकी जगह सप्ताह का दिन दिया है, जो योजना बनाने में काम आता है।"),
        "smarta": "स्मार्त",
        "vaishnava": "वैष्णव (इस्कॉन)",
        "same_ekadashi_note": ("यहाँ एक एकादशी की दो तारीखें हैं, क्योंकि वह तिथि दो सूर्योदय पर चल "
                               "रही है। स्मार्त पहले दिन और वैष्णव दूसरे दिन मानते हैं, छपे पंचांग "
                               "इसी तरह इसे सुलझाते हैं। कुछ परंपराएँ अन्य एकादशियों पर भी एक दिन "
                               "बाद, द्वादशी को व्रत रखती हैं, जहाँ दशमी सूर्योदय को छू रही हो - उसकी "
                               "गणना हम नहीं करते, इसलिए जिस दिन आप व्रत रख रहे हों, उसके लिए अपने "
                               "परिवार का पंचांग देखिए।"),
        "faq_heading": "सामान्य प्रश्न",
        "faqs_calendar": (
            ("{year} की ये त्योहार तारीखें कैसे निकाली गई हैं?",
             "हर एक तिथि, नक्षत्र और सूर्य की स्थिति से, जो स्विस एफेमेरिस और लाहिरी अयनांश से गणित "
             "होती है - वही मानक जो पेशेवर पंचांग सॉफ़्टवेयर इस्तेमाल करते हैं। यहाँ कुछ भी किसी "
             "दूसरे कैलेंडर से नहीं लिया गया।"),
            ("मेरे स्थानीय पंचांग में तारीख अलग क्यों है?",
             "त्योहार की तारीख सूर्योदय पर चल रही तिथि से तय होती है, और सूर्योदय देश भर में अलग "
             "होता है - इसलिए देर से शुरू होने वाली तिथि एक जगह सूर्योदय पर चल सकती है और दूसरी जगह "
             "नहीं। जहाँ आपका पंचांग अलग कहे, उसे मानिए - वह आपके स्थान के लिए बना है।"),
            ("{year} में कितनी एकादशी, पूर्णिमा और अमावस्या हैं?",
             "{n_ekadashi} एकादशी तारीखें, {n_purnima} पूर्णिमा और {n_amavasya} अमावस्या, सब इसी "
             "पृष्ठ पर। जब एक तिथि दो सूर्योदय पर चले तो एकादशी की संख्या चौबीस से अधिक हो सकती है।"),
            ("शुक्ल और कृष्ण पक्ष में क्या अंतर है?",
             "शुक्ल पक्ष बढ़ते चंद्रमा का पखवाड़ा है, अमावस्या से पूर्णिमा तक; कृष्ण पक्ष घटते का। "
             "दोनों की अपनी एकादशी होती है, इसीलिए एक चांद्र मास में दो आती हैं।"),
            ("कौन से त्योहार सूर्यास्त से तय होते हैं?",
             "संध्या के व्रत - धनतेरस और लक्ष्मी पूजा इनमें हैं। तिथि लगभग 23 घंटे 37 मिनट चलती है, "
             "इसलिए सूर्यास्त पर चलने वाली तिथि अक्सर अगली होती है; उन्हें सूर्योदय से तय करना ग़लत "
             "संध्या पर रख देता।"),
            ("यह कैलेंडर पूरे भारत के लिए है?",
             "तारीखें एक संदर्भ रेखांश के लिए गणित हैं, जैसे छपे पंचांग में। संध्या के मुहूर्त हर "
             "शहर के लिए अलग गणित होते हैं, क्योंकि वे उस शहर के सूर्यास्त पर निर्भर हैं।"),
            ("क्या इस कैलेंडर को छाप सकते हैं?",
             "हाँ - छपाई वाला रूप पृष्ठ के ऊपर दिया है।"),
            ("श्राद्ध और तर्पण के लिए अमावस्या का क्या अर्थ है?",
             "अमावस्या पितरों को अर्पण का पारंपरिक दिन है, तारीखें ऊपर दी हैं। उस दिन क्या किया जाए "
             "यह कुल की परंपरा है, और यह पृष्ठ उसे निर्धारित नहीं करता।"),
        ),
        "print": "छपाई योग्य कैलेंडर (PDF)",
        "cta_panchang": "आज का पंचांग",
        "cta_muhurat": "{year} के शुभ मुहूर्त",
    },
    "mr": {
        "diwali_lede": "दिवाळी {year} ही {date} रोजी आहे. खालील लक्ष्मी पूजन मुहूर्त प्रत्येक "
                       "शहराच्या स्वतःच्या सूर्यास्तावरून काढला आहे, कारण ही वेळ प्रदोषाच्या "
                       "तिथीवरून ठरते आणि तो क्षण मुंबई आणि कोलकात्यात एकसारखा नसतो.",
        "calendar_lede": "{year} मधील सर्व प्रमुख सण तारखेसह, महिन्यानुसार, आणि सोबत वर्षातील "
                         "एकादशी, अमावस्या आणि पौर्णिमा. Swiss Ephemeris ने गणना केलेली.",
        "ekadashi_lede": "{year} मधील सर्व {n} एकादशी, प्रत्येकीच्या पक्षासह.",
        "ekadashi_meta": "{year} मधील प्रत्येक एकादशी तारीख - एकूण {n}, शुक्ल आणि कृष्ण दोन्ही "
                         "पक्ष, सूर्योदयाच्या तिथीवरून Swiss Ephemeris ने गणना केलेली.",
        "diwali_meta": "दिवाळी {year} ही {date} रोजी आहे. आठ मोठ्या शहरांच्या स्वतःच्या "
                       "सूर्यास्तावरून काढलेला लक्ष्मी पूजन मुहूर्त, प्रदोष काळासह.",
        "calendar_meta": "{year} मधील सर्व हिंदू सण महिन्यानुसार, सोबत एकादशी, अमावस्या आणि "
                         "पौर्णिमेच्या तारखा - गणना केलेली, कुठूनही घेतलेली नाही.",
        "muhurat_heading": "शहरानुसार लक्ष्मी पूजन मुहूर्त",
        "city": "शहर", "from": "पासून", "to": "पर्यंत", "date": "तारीख", "festival": "सण",
        "paksha": "पक्ष", "tithi": "तिथी",
        "ekadashi_heading": "एकादशी तारखा",
        "amavasya_heading": "अमावस्या तारखा",
        "purnima_heading": "पौर्णिमा तारखा",
        "convention_heading": "या तारखा कशा ठरतात",
        "convention": "सणाची तारीख सूर्योदयाच्या वेळी चालू असलेल्या तिथीवरून ठरते - पंचांग अशाच "
                      "प्रकारे दिवसाला नाव देते. संध्याकाळी केले जाणारे व्रत - धनत्रयोदशी आणि "
                      "लक्ष्मी पूजन - प्रदोषाच्या तिथीवरून ठरते, कारण तिथी सुमारे 23 तास 37 मिनिटे "
                      "चालते आणि सूर्यास्ताची तिथी अनेकदा पुढची असते. स्थानिक पंचांग एक दिवस वेगळे "
                      "असू शकते; तुमचे वेगळे असेल तिथे त्याचेच पालन करा.",
        "weekday": "वार",
        "tithi_table_note": ("फक्त तारखा - आमच्या पंचांगात या तिथींना वेगळी नावे नाहीत, म्हणून "
                             "तक्त्यात त्याऐवजी आठवड्याचा वार दिला आहे, जो नियोजनात उपयोगी पडतो."),
        "smarta": "स्मार्त",
        "vaishnava": "वैष्णव (इस्कॉन)",
        "same_ekadashi_note": ("येथे एका एकादशीच्या दोन तारखा आहेत, कारण ती तिथी दोन सूर्योदयांना "
                               "चालू आहे. स्मार्त पहिला दिवस आणि वैष्णव दुसरा दिवस पाळतात, छापील "
                               "पंचांगे अशाच प्रकारे हे सोडवतात. काही परंपरा इतर एकादशींनाही एक दिवस "
                               "नंतर, द्वादशीला व्रत करतात, जेथे दशमी सूर्योदयाला स्पर्श करते - "
                               "त्याचे गणित आम्ही करत नाही, म्हणून तुम्ही ज्या दिवशी व्रत करत आहात "
                               "त्यासाठी तुमच्या घरचे पंचांग पाहा."),
        "faq_heading": "सामान्य प्रश्न",
        "faqs_calendar": (
            ("{year} च्या या सणांच्या तारखा कशा काढल्या आहेत?",
             "प्रत्येक तिथी, नक्षत्र आणि सूर्याच्या स्थितीवरून, जी स्विस एफेमेरिस आणि लाहिरी "
             "अयनांशाने गणित केली जाते - व्यावसायिक पंचांग सॉफ्टवेअर वापरते तेच मानक. येथील काहीही "
             "दुसऱ्या कॅलेंडरवरून घेतलेले नाही."),
            ("माझ्या स्थानिक पंचांगात तारीख वेगळी का आहे?",
             "सणाची तारीख सूर्योदयाला चालू असलेल्या तिथीवरून ठरते, आणि सूर्योदय देशभर वेगळा असतो - "
             "म्हणून उशिरा सुरू होणारी तिथी एका ठिकाणी सूर्योदयाला चालू असू शकते आणि दुसऱ्या ठिकाणी "
             "नाही. तुमचे पंचांग वेगळे सांगत असेल तर तेच पाळा - ते तुमच्या ठिकाणासाठी गणित केलेले आहे."),
            ("{year} मध्ये किती एकादशी, पौर्णिमा आणि अमावस्या आहेत?",
             "{n_ekadashi} एकादशी तारखा, {n_purnima} पौर्णिमा आणि {n_amavasya} अमावस्या, सर्व या "
             "पानावर. एक तिथी दोन सूर्योदयांना चालू असल्यास एकादशींची संख्या चोवीसहून जास्त होऊ शकते."),
            ("शुक्ल आणि कृष्ण पक्षात काय फरक?",
             "शुक्ल पक्ष वाढत्या चंद्राचा पंधरवडा, अमावस्येपासून पौर्णिमेपर्यंत; कृष्ण पक्ष "
             "घटत्याचा. दोघांची स्वतःची एकादशी असते, म्हणून एका चांद्रमासात दोन येतात."),
            ("कोणते सण सूर्यास्तावरून ठरतात?",
             "संध्याकाळचे व्रत - धनत्रयोदशी आणि लक्ष्मीपूजन त्यांत आहेत. तिथी सुमारे 23 तास 37 "
             "मिनिटे चालते, म्हणून सूर्यास्ताला चालू असलेली तिथी बहुधा पुढची असते; त्यांना "
             "सूर्योदयावरून ठरवणे चुकीच्या संध्याकाळी नेले असते."),
            ("हे कॅलेंडर संपूर्ण भारतासाठी आहे का?",
             "तारखा एका संदर्भ रेखांशासाठी गणित आहेत, जसे छापील पंचांगात. संध्याकाळचे मुहूर्त "
             "प्रत्येक शहरासाठी वेगळे गणित होतात, कारण ते त्या शहराच्या सूर्यास्तावर अवलंबून असतात."),
            ("हे कॅलेंडर छापता येते का?",
             "होय - छपाईयोग्य आवृत्ती पानाच्या वर दिली आहे."),
            ("श्राद्ध आणि तर्पणासाठी अमावस्येचा काय अर्थ?",
             "अमावस्या हा पितरांना अर्पण करण्याचा पारंपरिक दिवस आहे, तारखा वर दिल्या आहेत. त्या "
             "दिवशी काय करावे ही कुळाची परंपरा आहे, आणि हे पान ती ठरवत नाही."),
        ),
        "print": "छापण्यायोग्य दिनदर्शिका (PDF)",
        "cta_panchang": "आजचे पंचांग",
        "cta_muhurat": "{year} चे शुभ मुहूर्त",
    },
}


def _clock(moment) -> str:
    """HH:MM in the moment's own zone, or "" - the muhurta windows are datetimes."""
    return moment.strftime("%H:%M") if moment is not None else ""


def _date_text(day, lang: str) -> str:
    return f"{day.day} {MONTH_NAMES[lang][day.month - 1]} {day.year}"


def _offer_cta(lang: str) -> dict | None:
    from app.web.routes import offer_2027_cta

    return offer_2027_cta(lang)


def _muhurat_label(purpose: str, lang: str, year: int) -> str:
    """The muhurat page's own h1, so the link says where it goes."""
    from app.web.muhurat_year import TITLES as _MUHURAT_TITLES

    return _MUHURAT_TITLES[purpose][lang][0].format(year=year)


def _weekday(day, lang: str) -> str:
    """The day of the week in the reader's language, from the engine's own vara.

    NOT strftime. My first version read a `weekday_names` list from the UI words, which does not
    exist - so it fell through to `day.strftime("%A")` and would have printed "Thursday" on the
    Hindi and Marathi pages. `vara_info` is already here, needs no ephemeris call, and carries the
    Devanagari form beside the Sanskrit name.
    """
    from app.engine.muhurta import vara_info

    vara = vara_info(day)
    return vara["name"] if lang == "en" else vara["devanagari"]


def by_month(year: int, lang: str) -> list[dict]:
    """The year's festivals grouped into months, every month present."""
    items = calendar.festivals(year)
    months = {number: [] for number in range(1, 13)}
    for item in items:
        months[item["date"].month].append({
            "day": item["date"].day,
            "date_text": _date_text(item["date"], lang),
            "name": item["names"][lang],
            "basis": item["basis"],
        })
    # NOT "items". Jinja resolves `month.items` to the DICT'S OWN .items METHOD before it looks at
    # the key, so the template iterated a bound method and raised. A key named after something every
    # mapping already has is a key that works everywhere except in a template.
    return [{"number": number, "name": MONTH_NAMES[lang][number - 1], "festivals": entries}
            for number, entries in sorted(months.items())]


def add_routes(router, page_context, respond, _json_ld) -> None:
    for lang in i18n.LANGS:
        for year in i18n.YEAR_PAGES:
            _add_diwali(router, page_context, respond, _json_ld, lang, year)
            _add_calendar(router, page_context, respond, _json_ld, lang, year)
            _add_ekadashi(router, page_context, respond, _json_ld, lang, year)


def _shell(page_context, _json_ld, key: str, lang: str, year: int, path: str) -> dict:
    from app.web import seo as _seo

    h1, title = (text.format(year=year) for text in TITLES[key][lang])
    context = page_context(key, lang, year=year)
    context.update({
        "words": COPY[lang], "year": year, "h1": h1, "title": title,
        "panchang_path": i18n.url_for("panchang", lang),
        # The seasonal 2027 offer, behind OFFER_2027. These pages are read by somebody planning a
        # year, which is the same person the report is for.
        "offer_2027": _offer_cta(lang),
        "muhurat_path": i18n.url_for("muhurat-year", lang, purpose="vivah", year=year),
        # BOTH THE HIGH-INTENT ONES, labelled with the muhurat pages' OWN headings rather than a
        # generic "auspicious dates" - a button that announces something other than where it goes
        # has caught a screenshot three times in this file's history. These pages already existed;
        # the calendar linked only one of them.
        "muhurat_links": [
            {"href": i18n.url_for("muhurat-year", lang, purpose=purpose, year=year),
             "label": _muhurat_label(purpose, lang, year)}
            for purpose in ("vivah", "griha-pravesh")
        ],
        "calendar_path": i18n.url_for("hindu-calendar", lang, year=year),
        "diwali_path": i18n.url_for("diwali-year", lang, year=year),
        "diwali_label": TITLES["diwali-year"][lang][0].format(year=year),
        "calendar_label": TITLES["hindu-calendar"][lang][0].format(year=year),
        "ekadashi_path": i18n.url_for("ekadashi-year", lang, year=year),
        "json_ld": [_json_ld(_seo.breadcrumbs([
            (context["ui"]["home"], i18n.url_for("home", lang)), (h1, path)]))],
    })
    return context


def _add_diwali(router, page_context, respond, _json_ld, lang: str, year: int) -> None:
    path = i18n.url_for("diwali-year", lang, year=year)

    def diwali_page(request: Request):
        rows = []
        day = None
        for city in CITIES:
            answer = festival_engine.windows("lakshmi-puja", year, city)
            if not answer:
                continue
            day = day or answer["date"]
            # `windows()` hands back real datetimes, with keys `start` and `end` - not ISO
            # strings and not `from`/`to`. Slicing a datetime raises rather than quietly
            # producing nonsense, which is the better failure of the two.
            window = answer.get("muhurta") or {}
            rows.append({"city": city,
                         "from": _clock(window.get("start")),
                         "to": _clock(window.get("end")),
                         "sunset": _clock(answer.get("sunset"))})
        context = _shell(page_context, _json_ld, "diwali-year", lang, year, path)
        context.update({
            "cities": rows,
            "diwali_date": _date_text(day, lang) if day else "",
            "lede": COPY[lang]["diwali_lede"].format(
                year=year, date=_date_text(day, lang) if day else ""),
            "meta_description": COPY[lang]["diwali_meta"].format(
                year=year, date=_date_text(day, lang) if day else "")[:180],
        })
        return respond(request, "diwali_year.html", context)

    router.add_api_route(path, diwali_page, methods=["GET"], response_class=HTMLResponse,
                         name=f"diwali-{year}-{lang}", include_in_schema=False)


def _add_calendar(router, page_context, respond, _json_ld, lang: str, year: int) -> None:
    path = i18n.url_for("hindu-calendar", lang, year=year)

    def calendar_page(request: Request):
        if request.query_params.get("print") == "1":
            from starlette.concurrency import run_in_threadpool

            return _print_pdf(lang, year)
        context = _shell(page_context, _json_ld, "hindu-calendar", lang, year, path)
        # DATE AND WEEKDAY, as rows. These were a dot-joined run of dates - "7 Jan · 5 Feb · ..." -
        # which is the right information in the wrong shape: nobody scans a run of thirteen dates
        # for the one they want, and the day of the week, which is what people plan around, was
        # missing entirely. The tithis have no individual names in our panchang, so the weekday is
        # the honest second column rather than a name we would have to invent.
        amavasyas = [{"date_text": _date_text(item["date"], lang),
                      "weekday": _weekday(item["date"], lang)}
                     for item in calendar.amavasyas(year)]
        purnimas = [{"date_text": _date_text(item["date"], lang),
                     "weekday": _weekday(item["date"], lang)}
                    for item in calendar.purnimas(year)]
        ekadashis = calendar.ekadashis(year)
        faqs = tuple((question.format(year=year), answer.format(
                          year=year, n_ekadashi=len(ekadashis), n_purnima=len(purnimas),
                          n_amavasya=len(amavasyas)))
                     for question, answer in COPY[lang]["faqs_calendar"])
        context.update({
            "months": by_month(year, lang),
            "amavasyas": amavasyas,
            "purnimas": purnimas,
            "faqs": faqs,
            "lede": COPY[lang]["calendar_lede"].format(year=year),
            "meta_description": COPY[lang]["calendar_meta"].format(year=year)[:180],
            "print_path": path + "?print=1",
        })
        from app.web import seo as _seo

        context["json_ld"] = list(context.get("json_ld") or []) + [_json_ld(_seo.faq_page(faqs))]
        return respond(request, "hindu_calendar.html", context)

    router.add_api_route(path, calendar_page, methods=["GET"], response_class=HTMLResponse,
                         name=f"hindu-calendar-{year}-{lang}", include_in_schema=False)


def _add_ekadashi(router, page_context, respond, _json_ld, lang: str, year: int) -> None:
    path = i18n.url_for("ekadashi-year", lang, year=year)

    def ekadashi_page(request: Request):
        items = calendar.ekadashis(year)
        context = _shell(page_context, _json_ld, "ekadashi-year", lang, year, path)
        # ONE EKADASHI, ONE ROW - even when it has two dates. The page listed twenty-five rows for
        # 2027 where a year has twenty-four ekadashis, because the tithi on 3 and 4 March is current
        # at both sunrises; 2026 has the same on 26 and 27 May. Two unexplained rows side by side
        # was the one presentation that was certainly wrong.
        #
        # Where that happens, Smarta observance keeps the first day and Vaishnava the second, which
        # is how printed panchangs resolve it. So the pair becomes a single row carrying both
        # labelled dates, and the COUNT is the number of ekadashis - twenty-four - never the number
        # of rows the tithi filter produced.
        #
        # WHAT THIS DOES NOT CLAIM: that the other twenty-three have no such split. Vaishnava
        # practice can also shift to dwadashi when dashami touches the ekadashi at sunrise, and we
        # do not compute dashami-vedha - so the note below sends a reader to their own panchang
        # rather than implying our single date is the only one anybody observes.
        rows, index = [], 0
        while index < len(items):
            item = items[index]
            following = items[index + 1] if index + 1 < len(items) else None
            pair = following if following and (following["date"] - item["date"]).days == 1 else None
            rows.append({
                "date_text": _date_text(item["date"], lang),
                "second_date_text": _date_text(pair["date"], lang) if pair else None,
                "paksha": item["paksha"]["devanagari"] if lang != "en" else item["paksha"]["name"],
                "weekday": _weekday(item["date"], lang),
                "second_weekday": _weekday(pair["date"], lang) if pair else None,
                "shared": bool(pair),
            })
            index += 2 if pair else 1
        faqs = tuple((question.format(year=year), answer.format(
                          year=year, n_ekadashi=len(rows),
                          n_purnima=len(calendar.purnimas(year)),
                          n_amavasya=len(calendar.amavasyas(year))))
                     for question, answer in COPY[lang]["faqs_calendar"])
        context.update({
            "ekadashis": rows,
            "has_shared": any(row["shared"] for row in rows),
            "faqs": faqs,
            # NEVER len(items): that is the row count the tithi filter produced, and it says
            # twenty-five for a year with twenty-four ekadashis.
            "lede": COPY[lang]["ekadashi_lede"].format(year=year, n=len(rows)),
            "meta_description": COPY[lang]["ekadashi_meta"].format(year=year, n=len(rows))[:180],
        })
        from app.web import seo as _seo

        context["json_ld"] = list(context.get("json_ld") or []) + [_json_ld(_seo.faq_page(faqs))]
        return respond(request, "ekadashi_year.html", context)

    router.add_api_route(path, ekadashi_page, methods=["GET"], response_class=HTMLResponse,
                         name=f"ekadashi-{year}-{lang}", include_in_schema=False)


def _print_pdf(lang: str, year: int) -> Response:
    """The printable calendar. Rendered from the same month grouping the page shows, so a reader who
    prints it gets what they just read rather than a second list that might disagree."""
    from markupsafe import Markup

    from app.pdf import browser
    from app.pdf.render import PDF_DIR, env

    css = Markup((PDF_DIR.parent / "biodata" / "sheet.css").read_text(encoding="utf-8"))
    html = env(lang).get_template("hindu_calendar_print.html").render(
        css=css, lang=lang, year=year, months=by_month(year, lang), words=COPY[lang],
        title=TITLES["hindu-calendar"][lang][0].format(year=year))
    return Response(browser.html_to_pdf(html), media_type="application/pdf",
                    headers={"Content-Disposition":
                             f'attachment; filename="hindu-calendar-{year}-{lang}.pdf"'})
