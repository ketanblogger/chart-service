/* Razorpay payments for the paid products (Phase 6).
 *
 * Listens for the site-wide cancelable `product:purchase` event (see app.js) and, when payments are
 * configured on the server (<script data-pay data-enabled="1">), takes it over:
 *   report products  -> small panel (report language, e-mail, optional phone) -> POST /api/payments/order
 *                       -> Razorpay Checkout -> POST /api/payments/verify -> "preparing your report" (polls
 *                       GET /api/payments/order/{id}) -> PDF download button + permanent /order/{token} link
 *   consultation (₹ pack price; ALWAYS includes the Kundali PDF report for that consultation's birth details)
 *                     -> the same panel without the language select -> order -> Checkout -> verify -> `consultation:credited` (chat.js reloads the quota) and a status
 *                        box above the paywall: "questions added, your Kundali PDF is being prepared" -> PDF button
 * When payments are not configured the event is left alone and app.js shows its "launching soon" note.
 *
 * Every panel shows what will be charged BEFORE Checkout opens: the listed price, the GST added to it and
 * the total, in the page's language. The listed prices are GST-exclusive (app/payments/gst.py), so the total
 * is not the number the page advertises, and the button that opens a payment window has to say the figure the
 * window will ask for. Those three numbers are rendered into the buy button's data attributes by the server;
 * nothing here multiplies anything by a tax rate.
 *
 * The amount is never sent from here: the server prices the product from its own catalogue. Nothing is unlocked
 * by this script either - the server verifies Razorpay's signature; this file only shows what the server says.
 * The ONE external URL of the whole site is Razorpay's checkout.js, loaded lazily on the first Pay click.
 * The same file drives the status box of the /order/{token} page.
 */
(function (root) {
  "use strict";

  /* ONE INITIALISATION PER PAGE, however many tags load this file. The header's wallet chip needs
     AstroPay.loadCheckout - the single external URL below - on EVERY page, so base.html loads this
     file site-wide; the pages that SELL something keep their own `<script data-pay>` tag, which stays
     the one place the configuration is read from (the lookup below is by selector, not by own tag, so
     the earlier copy still finds it). Without this guard those pages would run the whole file twice
     and bind every handler twice - and on the pay button, two bindings mean two orders for one click.
     `root.AstroPay` is the flag because it is what the file exports: nothing extra to keep in step. */
  if (root.AstroPay) return;

  var CHECKOUT_URL = "https://checkout.razorpay.com/v1/checkout.js";
  var LANGUAGES = [["en", "English"], ["hi", "हिंदी"], ["mr", "मराठी"]];
  // The wait we promise, mirrored from order_page.WAIT_RANGE (tests/test_payments.py asserts they agree).
  // The server sends `report_wait` on every order view, so this table is only for the panel shown BEFORE an
  // order exists - the one moment the client has nothing to read it off.
  var WAIT = { "kundali-report-simple": "3-5" }, WAIT_DEFAULT = "5-10";
  function waitFor(product) { return WAIT[product] || WAIT_DEFAULT; }

  // How long to keep polling. DERIVED from the promise rather than set beside it: the two drifted apart
  // before, when the copy said "1-3 minutes" and this said 12 - four times the headroom, until the book grew
  // to twelve calls and measured 8.8 minutes, leaving 1.4x. Polling then simply STOPS, and the spinner spins
  // for ever with no message, so the page lies rather than merely being slow. Nothing is lost when it happens
  // (the order page link is in the copy right above it), but nothing says so either. Twice the top of what we
  // promised, floor ten minutes - so it can only drift if someone changes the promise, which changes this too.
  var POLL_MS = 4000;
  function pollLimitMs(wait) {
    var top = parseInt(String(wait || WAIT_DEFAULT).split("-").pop(), 10);
    return Math.max(10, (isFinite(top) ? top : 10) * 2) * 60 * 1000;
  }

  // Page language (html lang): Marathi (/mr/...) and Hindi (/hi/...) pages get a purchase panel in that language and
  // default the REPORT language to it; everything else is English. All three dictionaries have the same keys (tested).
  // Vocabulary follows the page copy of each tree (app/web/content): Hindi says सवाल, Marathi says प्रश्न.
  var TEXT = {
    en: {
      language: "Report language", state: "State (for GST)", statePick: "Select your state",
      noState: "Please choose your state - it is needed for the GST on your invoice.",
      email: "E-mail", emailConfirm: "Confirm e-mail",
      emailKnown: "Sending to {email}. ", emailChange: "Use a different address",
      walletUse: "Pay from my wallet (\u20b9{balance} available)",
      walletNote: "Your balance comes off this order. Anything it does not cover is what you pay now.",
      emailHint: "We send your permanent download link here. Please check it: a typo means the link goes to someone else.",
      phone: "Mobile number (optional)", pay: "Pay ₹{total} securely",
      priceLabel: "Price before GST", gstLabel: "GST at {rate}%", totalLabel: "Total to pay",
      methods: "UPI, cards, netbanking and wallets via Razorpay. The report is prepared in {wait} minutes after payment.",
      badEmail: "Please check the e-mail address.", noEmail: "Please enter your e-mail address.",
      emailMismatch: "The two e-mail addresses do not match.",
      badPhone: "Please enter a 10-digit mobile number, or leave it empty.",
      bornLabel: "Born",
      bornBoy: "Boy:", bornGirl: "Girl:",
      bornAsk: "- is that right?",
      bornChange: "Change",
      birthFuture: "A birth date cannot be in the future. Please check the date you entered.",
      opening: "Opening secure payment…", confirming: "Confirming your payment…",
      startFailed: "We could not start the payment. Please try again.",
      stillConfirming: "We are confirming your payment. This page will update by itself.",
      closed: "Payment window closed - the payment was not completed. You can try again whenever you like.",
      failed: "The payment did not go through. You can try again or use another method.",
      blocked: "The payment window could not be loaded. Please check your connection (or ad blocker) and try again.",
      offline: "Could not reach the server. Please check your connection and try again.",
      download: "Download your PDF", orderPage: "Your order page (bookmark it to download again): ", reference: "Order reference: ",
      unpaidTitle: "Payment not completed",
      unpaidText: "No payment has been confirmed for this order. If money was deducted it will be confirmed here automatically within a few minutes.",
      creditedTitle: "Payment received - thank you", creditedText: "{n} questions have been added to your consultation.",
      bundlePreparingTitle: "Payment received - {n} questions added",
      bundlePreparingText: "You can continue your consultation now. Your Kundali PDF report, which is included, is being written " +
        "from your exact chart - this takes {wait} minutes. It will appear here and on your order page.",
      bundleReadyTitle: "{n} questions added - your Kundali PDF is ready",
      bundleReadyText: "Payment received - thank you. Download your Kundali report below; you can download it again at any time from your order page.",
      bundleDelayedTitle: "{n} questions added - your Kundali PDF is delayed",
      bundleDelayedText: "Your payment is safe and your questions are ready to use. Preparing the included Kundali report is taking " +
        "longer than it should; we will complete it and it will appear on your order page. Please keep the link below.",
      readyTitle: "Your report is ready",
      readyText: "Payment received - thank you. Download your PDF below. You can download it again at any time from your order page.",
      delayedTitle: "Payment received - we hit a problem making your report",
      // HONEST ABOUT A FAILURE, not just about slowness. This said "it is taking longer than it
      // should; we will complete it", which is a promise rather than news - a customer whose
      // fulfilment had failed five times read that for three hours.
      delayedText: "Your payment is safe and recorded. Something went wrong while making your report. We know about " +
        "it and are on it: we will e-mail you when it is ready, or refund you in full if we cannot make it. " +
        "Please keep the link below.",
      stages: ["Calculating your exact chart", "Writing your highlights",
               "Writing your life timeline", "Preparing your PDF"],
      emailCopy: "We have e-mailed your permanent download link to {email}. It works even if you close this page.",
      preparingTitle: "Payment received - preparing your report",
      preparingText: "Your report is being written from your exact chart. This takes {wait} minutes. You can keep this page open, " +
        "or come back later using your order page link below.",
      preparingBusyText: "Your report is being written from your exact chart. {others} other reports are being " +
        "prepared at the same time, so this one should be ready in about {minutes} minutes rather " +
        "than the usual {wait}. You can keep this page open, or come back later using your order " +
        "page link below.",
      // A NUMEROLOGY REPORT IS NOT WRITTEN FROM A CHART. The customer who waited three hours on
      // 5 November was told their Marathi numerology report was being written "from your exact
      // kundali", and watched stages about a chart and a life timeline it does not contain.
      numerologyPreparingText: "Your report is being written from your numbers. This takes {wait} minutes. You can keep " +
        "this page open, or come back later using your order page link below.",
      numerologyStages: ["Working out your numbers", "Reading your Lo Shu grid",
                         "Finding spellings of your name", "Preparing your PDF"]
    },
    mr: {
      language: "अहवालाची भाषा", state: "राज्य (जीएसटीसाठी)", statePick: "तुमचे राज्य निवडा",
      noState: "कृपया तुमचे राज्य निवडा - तुमच्या इनव्हॉइसवरील जीएसटीसाठी ते आवश्यक आहे.",
      email: "ई-मेल", emailConfirm: "ई-मेल पुन्हा लिहा",
      emailKnown: "{email} वर पाठवले जाईल. ", emailChange: "दुसरा पत्ता वापरा",
      walletUse: "माझ्या वॉलेटमधून पैसे द्या (\u20b9{balance} शिल्लक)",
      walletNote: "तुमची शिल्लक या ऑर्डरला वापरली जाईल. जे त्यातून भरले जात नाही तेवढेच आता द्यायचे.",
      emailHint: "तुमचा कायमचा डाउनलोड दुवा याच पत्त्यावर पाठवला जातो. पत्ता तपासून घ्या: चूक झाल्यास दुवा दुसऱ्याकडे जाईल.",
      phone: "मोबाइल क्रमांक (ऐच्छिक)", pay: "₹{total} सुरक्षितपणे भरा",
      priceLabel: "किंमत (जीएसटीपूर्वी)", gstLabel: "जीएसटी {rate}%", totalLabel: "एकूण भरणा",
      methods: "Razorpay द्वारे UPI, कार्ड, नेटबँकिंग आणि वॉलेट. पेमेंटनंतर {wait} मिनिटांत अहवाल तयार होतो.",
      badEmail: "कृपया ई-मेल पत्ता तपासा.", noEmail: "कृपया तुमचा ई-मेल पत्ता लिहा.",
      emailMismatch: "दोन्ही ई-मेल पत्ते जुळत नाहीत.",
      badPhone: "कृपया 10 अंकी मोबाइल क्रमांक भरा, किंवा तो रिकामा ठेवा.",
      bornLabel: "जन्म",
      bornBoy: "वर:", bornGirl: "वधू:",
      bornAsk: "- हे बरोबर आहे?",
      bornChange: "बदला",
      birthFuture: "जन्मतारीख भविष्यातील असू शकत नाही. कृपया तारीख तपासा.",
      opening: "सुरक्षित पेमेंट उघडत आहे…", confirming: "तुमच्या पेमेंटची खात्री करत आहोत…",
      startFailed: "पेमेंट सुरू करता आले नाही. कृपया पुन्हा प्रयत्न करा.",
      stillConfirming: "तुमच्या पेमेंटची खात्री करत आहोत. हे पान आपोआप अद्ययावत होईल.",
      closed: "पेमेंटची खिडकी बंद झाली - पेमेंट पूर्ण झाले नाही. तुम्ही केव्हाही पुन्हा प्रयत्न करू शकता.",
      failed: "पेमेंट होऊ शकले नाही. पुन्हा प्रयत्न करा किंवा दुसरी पद्धत वापरा.",
      blocked: "पेमेंटची खिडकी उघडता आली नाही. कृपया इंटरनेट जोडणी (किंवा ad blocker) तपासून पुन्हा प्रयत्न करा.",
      offline: "सर्व्हरशी संपर्क होऊ शकला नाही. कृपया इंटरनेट जोडणी तपासून पुन्हा प्रयत्न करा.",
      download: "तुमचा PDF डाउनलोड करा", orderPage: "तुमच्या ऑर्डरचे पान (पुन्हा डाउनलोड करण्यासाठी जपून ठेवा): ", reference: "ऑर्डर क्रमांक: ",
      unpaidTitle: "पेमेंट पूर्ण झाले नाही",
      unpaidText: "या ऑर्डरसाठी कोणत्याही पेमेंटची खात्री झालेली नाही. पैसे कापले गेले असतील तर काही मिनिटांत येथे आपोआप नोंद होईल.",
      creditedTitle: "पेमेंट मिळाले - धन्यवाद", creditedText: "तुमच्या सल्लामसलतीत {n} प्रश्न जमा झाले आहेत.",
      bundlePreparingTitle: "पेमेंट मिळाले - {n} प्रश्न जमा झाले",
      bundlePreparingText: "तुम्ही आता सल्लामसलत पुढे सुरू ठेवू शकता. यासोबत मिळणारा तुमचा कुंडली PDF अहवाल तुमच्या नेमक्या कुंडलीवरून " +
        "लिहिला जात आहे - याला {wait} मिनिटे लागतात. तो येथे आणि तुमच्या ऑर्डरच्या पानावर दिसेल.",
      bundleReadyTitle: "{n} प्रश्न जमा झाले - तुमचा कुंडली PDF तयार आहे",
      bundleReadyText: "पेमेंट मिळाले - धन्यवाद. खालील बटणाने कुंडली अहवाल डाउनलोड करा; ऑर्डरच्या पानावरून तो केव्हाही पुन्हा डाउनलोड करता येईल.",
      bundleDelayedTitle: "{n} प्रश्न जमा झाले - कुंडली PDF ला उशीर होत आहे",
      bundleDelayedText: "तुमचे पेमेंट सुरक्षित आहे आणि तुमचे प्रश्न वापरासाठी तयार आहेत. सोबतचा कुंडली अहवाल तयार होण्यास अपेक्षेपेक्षा जास्त " +
        "वेळ लागत आहे; आम्ही तो पूर्ण करू आणि तो तुमच्या ऑर्डरच्या पानावर दिसेल. कृपया खालील दुवा जपून ठेवा.",
      readyTitle: "तुमचा अहवाल तयार आहे",
      readyText: "पेमेंट मिळाले - धन्यवाद. खालील बटणाने PDF डाउनलोड करा. तुमच्या ऑर्डरच्या पानावरून तो केव्हाही पुन्हा डाउनलोड करता येईल.",
      delayedTitle: "पेमेंट मिळाले - अहवाल तयार करताना अडचण आली",
      delayedText: "तुमचे पेमेंट सुरक्षित आहे आणि त्याची नोंद झाली आहे. अहवाल तयार करताना काहीतरी चुकले. आम्हाला ते माहीत आहे " +
        "आणि आम्ही त्यावर काम करत आहोत: तयार झाल्यावर आम्ही तुम्हाला ई-मेल करू, आणि जर तो तयार करता आला नाही तर पूर्ण परतावा देऊ. " +
        "कृपया खालील दुवा जपून ठेवा.",
      stages: ["तुमची नेमकी कुंडली मांडत आहे", "ठळक मुद्दे लिहीत आहे",
               "तुमचा जीवनपट लिहीत आहे", "तुमचा PDF तयार करत आहे"],
      emailCopy: "तुमचा कायमचा डाउनलोड दुवा आम्ही {email} या पत्त्यावर ई-मेलने पाठवला आहे. हे पान बंद केले तरी तो चालतो.",
      preparingTitle: "पेमेंट मिळाले - तुमचा अहवाल तयार होत आहे",
      numerologyPreparingText: "तुमच्या अंकांवरून अहवाल लिहिला जात आहे. याला {wait} मिनिटे लागतात. हे पान उघडे ठेवा, किंवा खालील दुव्याने नंतर परत या.",
      numerologyStages: ["तुमचे अंक काढले जात आहेत", "तुमचा लो शू ग्रिड वाचला जात आहे",
                         "तुमच्या नावाची स्पेलिंग शोधली जात आहेत", "तुमची PDF तयार केली जात आहे"],
      preparingText: "तुमच्या नेमक्या कुंडलीवरून अहवाल लिहिला जात आहे. याला {wait} मिनिटे लागतात. हे पान उघडे ठेवा, किंवा खालील " +
        "ऑर्डरच्या पानाच्या दुव्यावरून नंतर परत या.",
      preparingBusyText: "तुमच्या नेमक्या कुंडलीवरून अहवाल लिहिला जात आहे. याच वेळी अजून {others} अहवाल तयार होत " +
        "आहेत, म्हणून हा नेहमीच्या {wait} मिनिटांऐवजी सुमारे {minutes} मिनिटांत तयार होईल. हे पान " +
        "उघडे ठेवा, किंवा खाली दिलेल्या ऑर्डरच्या पानाच्या दुव्याने नंतर परत या.",
    }
  };
  TEXT.hi = {
    language: "रिपोर्ट की भाषा", state: "राज्य (जीएसटी के लिए)", statePick: "अपना राज्य चुनें",
    noState: "कृपया अपना राज्य चुनें - आपके इनवॉइस पर जीएसटी के लिए यह ज़रूरी है।",
    email: "ई-मेल", emailConfirm: "ई-मेल दोबारा लिखें",
      emailKnown: "{email} पर भेजा जाएगा। ", emailChange: "दूसरा पता इस्तेमाल करें",
      walletUse: "मेरे वॉलेट से भुगतान कीजिए (\u20b9{balance} शेष)",
      walletNote: "आपकी शेष रक़म इस ऑर्डर में लगेगी। जो उससे पूरा न हो, वही अब देना है।",
    emailHint: "आपका स्थायी डाउनलोड लिंक इसी पते पर भेजा जाता है। पता जाँच लें: ग़लती होने पर लिंक किसी और के पास चला जाएगा।",
    phone: "मोबाइल नंबर (वैकल्पिक)", pay: "₹{total} सुरक्षित रूप से चुकाएँ",
    priceLabel: "क़ीमत (जीएसटी से पहले)", gstLabel: "जीएसटी {rate}%", totalLabel: "कुल भुगतान",
    methods: "Razorpay के ज़रिए UPI, कार्ड, नेटबैंकिंग और वॉलेट। भुगतान के बाद {wait} मिनट में रिपोर्ट तैयार होती है।",
    badEmail: "कृपया ई-मेल पता जाँचें।", noEmail: "कृपया अपना ई-मेल पता भरें।",
    emailMismatch: "दोनों ई-मेल पते एक जैसे नहीं हैं।",
    badPhone: "कृपया 10 अंकों का मोबाइल नंबर भरें, या इसे खाली छोड़ दें।",
    bornLabel: "जन्म",
    bornBoy: "वर:", bornGirl: "वधू:",
    bornAsk: "- यही सही है?",
    bornChange: "बदलें",
    birthFuture: "जन्म तिथि भविष्य की नहीं हो सकती। कृपया तारीख़ जाँच लें।",
    opening: "सुरक्षित भुगतान खुल रहा है…", confirming: "आपके भुगतान की पुष्टि हो रही है…",
    startFailed: "भुगतान शुरू नहीं हो सका। कृपया दोबारा कोशिश करें।",
    stillConfirming: "हम आपके भुगतान की पुष्टि कर रहे हैं। यह पेज अपने आप अपडेट हो जाएगा।",
    closed: "भुगतान की विंडो बंद हो गई - भुगतान पूरा नहीं हुआ। आप जब चाहें दोबारा कोशिश कर सकते हैं।",
    failed: "भुगतान नहीं हो सका। दोबारा कोशिश करें या कोई और तरीका चुनें।",
    blocked: "भुगतान की विंडो नहीं खुल सकी। कृपया इंटरनेट कनेक्शन (या ad blocker) जाँचकर दोबारा कोशिश करें।",
    offline: "सर्वर से संपर्क नहीं हो सका। कृपया इंटरनेट कनेक्शन जाँचकर दोबारा कोशिश करें।",
    download: "अपना PDF डाउनलोड करें", orderPage: "आपके ऑर्डर का पेज (दोबारा डाउनलोड के लिए सँभालकर रखें): ", reference: "ऑर्डर संदर्भ: ",
    unpaidTitle: "भुगतान पूरा नहीं हुआ",
    unpaidText: "इस ऑर्डर के लिए किसी भुगतान की पुष्टि नहीं हुई है। अगर पैसे कट गए हैं तो कुछ मिनटों में यहाँ अपने आप दर्ज हो जाएगा।",
    creditedTitle: "भुगतान मिल गया - धन्यवाद", creditedText: "आपकी बातचीत में {n} सवाल जोड़ दिए गए हैं।",
    bundlePreparingTitle: "भुगतान मिल गया - {n} सवाल जोड़ दिए गए",
    bundlePreparingText: "अब आप अपनी बातचीत जारी रख सकते हैं। इसके साथ मिलने वाली आपकी कुंडली PDF रिपोर्ट आपकी सटीक कुंडली से लिखी जा रही है - " +
      "इसमें {wait} मिनट लगते हैं। यह यहाँ और आपके ऑर्डर के पेज पर दिखेगी।",
    bundleReadyTitle: "{n} सवाल जोड़ दिए गए - आपकी कुंडली PDF तैयार है",
    bundleReadyText: "भुगतान मिल गया - धन्यवाद। नीचे से अपनी कुंडली रिपोर्ट डाउनलोड करें; ऑर्डर के पेज से इसे कभी भी दोबारा डाउनलोड किया जा सकता है।",
    bundleDelayedTitle: "{n} सवाल जोड़ दिए गए - कुंडली PDF में देर हो रही है",
    bundleDelayedText: "आपका भुगतान सुरक्षित है और आपके सवाल उपयोग के लिए तैयार हैं। साथ की कुंडली रिपोर्ट बनने में अपेक्षा से अधिक समय लग रहा है; " +
      "हम इसे पूरा करेंगे और यह आपके ऑर्डर के पेज पर दिखेगी। कृपया नीचे दिया लिंक सँभालकर रखें।",
    readyTitle: "आपकी रिपोर्ट तैयार है",
    readyText: "भुगतान मिल गया - धन्यवाद। नीचे से अपना PDF डाउनलोड करें। ऑर्डर के पेज से इसे कभी भी दोबारा डाउनलोड किया जा सकता है।",
    delayedTitle: "भुगतान मिल गया - रिपोर्ट बनाने में दिक्कत आई",
    delayedText: "आपका भुगतान सुरक्षित है और दर्ज हो चुका है। रिपोर्ट बनाते समय कुछ गड़बड़ हो गई। हमें इसकी जानकारी है " +
      "और हम इस पर काम कर रहे हैं: तैयार होते ही हम आपको ई-मेल करेंगे, और अगर बना नहीं पाए तो पूरा पैसा वापस करेंगे। " +
      "कृपया नीचे दिया लिंक सँभालकर रखें।",
    stages: ["आपकी सटीक कुंडली बनाई जा रही है", "मुख्य बातें लिखी जा रही हैं",
             "आपका जीवन-कालक्रम लिखा जा रहा है", "आपकी PDF तैयार की जा रही है"],
    emailCopy: "आपका स्थायी डाउनलोड लिंक हमने {email} पर ई-मेल कर दिया है। यह पेज बंद करने पर भी वह काम करता है।",
    preparingTitle: "भुगतान मिल गया - आपकी रिपोर्ट तैयार हो रही है",
    numerologyPreparingText: "आपके अंकों से रिपोर्ट लिखी जा रही है। इसमें {wait} मिनट लगते हैं। यह पेज खुला रखें, या नीचे दिए लिंक से बाद में आएँ।",
    numerologyStages: ["आपके अंक निकाले जा रहे हैं", "आपका लो शू ग्रिड पढ़ा जा रहा है",
                       "आपके नाम की वर्तनियाँ खोजी जा रही हैं", "आपकी PDF तैयार की जा रही है"],
    preparingText: "आपकी सटीक कुंडली से रिपोर्ट लिखी जा रही है। इसमें {wait} मिनट लगते हैं। यह पेज खुला रखें, या नीचे दिए " +
      "ऑर्डर के पेज के लिंक से बाद में लौटें।",
    preparingBusyText: "आपकी सटीक कुंडली से रिपोर्ट लिखी जा रही है। इसी समय {others} और रिपोर्ट भी तैयार हो रही हैं, " +
      "इसलिए यह आम {wait} मिनट के बजाय लगभग {minutes} मिनट में तैयार होगी। यह पेज खुला रखें, या " +
      "नीचे दिए ऑर्डर के पेज के लिंक से बाद में लौटें।",
  };
  function text(lang) { return TEXT[lang === "mr" || lang === "hi" ? lang : "en"]; }

  /** Report language offered first: a Marathi / Hindi page decides; otherwise what this visitor chose last; else English. */
  function defaultReportLanguage(pageLang, saved) {
    if (pageLang === "mr" || pageLang === "hi") return pageLang;
    return saved === "mr" || saved === "hi" || saved === "en" ? saved : "en";
  }

  /* ---------- pure helpers (also run by tests/test_payments.py in an embedded V8) ---------- */

  /** Every consultation tier ("consultation-basic", "consultation-premium", ...) buys questions for a chat
   * session rather than a report for birth details, so the panel and the body differ. Matching on the family
   * rather than on one id means a new tier needs no change here. */
  function isConsultation(product) {
    return typeof product === "string" && product.indexOf("consultation-") === 0;
  }

  /** `product:purchase` detail + the panel's form values -> body of POST /api/payments/order. No amount, ever. */
  function orderBody(detail, form) {
    form = form || {};
    var body = { product: detail.product };
    // The address goes on EVERY body, consultation included: it is required by the API for every
    // product, and this used to return early for consultations, which would refuse the purchase.
    var contact = (form.email || "").trim();
    if (contact) body.email = contact;
    // The place of supply goes on EVERY body, before the consultation early-return, for the reason the e-mail
    // line above exists: the API requires it for every product, and a field added after that return is a field
    // the consultation silently never sends - which is precisely how every consultation purchase came to be
    // refused 422 for two days in September.
    var state = (form.state || "").trim();
    if (state) body.place_of_supply = state;
    // ABOVE THE CONSULTATION RETURN, deliberately. Both comments above this line record a field
    // that was added BELOW it and so was silently never sent for consultations - the e-mail, and
    // the place of supply, which refused every consultation purchase 422 for two days in
    // September. Somebody with a balance buying questions must be able to spend it too.
    if (form.useWallet) body.use_wallet = true;
    if (isConsultation(detail.product)) {
      body.session_id = detail.sessionId || null;
      return body;
    }
    var request = detail.request || {};
    body.language = form.language || "en";
    if (detail.numerology) {
      /* THE OTHER PRODUCT THAT IS NOT A CHART. It is bought with a name and a date of birth, and
         `birth` is deliberately absent: the API refuses a numerology order that carries one,
         because a birth time and place are things this report does not use and will not ask for. */
      body.name = detail.numerology.name;
      body.born = detail.numerology.born;
      if (detail.numerology.numbers) body.numbers = detail.numerology.numbers;
      var nPhone = (form.phone || "").replace(/[\s-]/g, "");
      if (nPhone) body.phone = nPhone;
      return body;
    }
    if (detail.muhurta) {
      /* The one product that is not about a person: what is bought is a SEARCH. It travels in its own
         field and `birth` is deliberately absent - the API refuses a muhurta order that carries one
         instead, and would refuse this one if the search were left out. */
      body.muhurta = detail.muhurta;
      var mPhone = (form.phone || "").replace(/[\s-]/g, "");
      if (mPhone) body.phone = mPhone;
      return body;
    }
    if (request.boy || request.girl) {
      body.boy = request.boy; body.girl = request.girl;
      var names = detail.name && typeof detail.name === "object" ? detail.name : {};
      if (names.boy) body.boy_name = names.boy;
      if (names.girl) body.girl_name = names.girl;
    } else {
      body.birth = request;
      if (detail.name && typeof detail.name === "string") body.name = detail.name;
    }
    var phone = (form.phone || "").replace(/[\s-]/g, "");
    if (phone) body.phone = phone;
    return body;
  }

  /** Problems with the contact fields, as [{field, message}]. E-mail is required and typed twice.

     The address is where the permanent order link goes, so a buyer who skips it is exactly the buyer
     who cannot be helped after closing the tab. It is confirmed because a typo does not just lose a
     receipt: the link opens the order, and whoever owns the address actually typed can use it. */
  /* THE BIRTH DATE, CHECKED AND SHOWN BEFORE THE MONEY MOVES.
   *
   * A customer paid Rs 99 for a Kundali report whose birth date was the day they paid. It could not be
   * built, six retries could not help, and they had bought a reading of somebody hours old. The order
   * API now refuses such a date and the engine no longer crashes on one - this is the layer that tells
   * the buyer BEFORE they are sent to Razorpay, which is the only one of the three they can act on.
   *
   * THE SERVER IS STILL THE GATE. This runs on the browser's clock, so a buyer whose device is set to
   * yesterday, or who is in a timezone a day behind IST, can get a different answer here than the
   * server gives - and the server's answer is the one that decides. That is the right way round: this
   * exists to save a customer a wasted payment, not to be the rule. */
  function birthDateOf(detail) {
    var request = detail.request || {};
    return request.date || (detail.numerology && detail.numerology.born) || "";
  }

  function birthDateProblem(iso, lang) {
    var T = text(lang);
    if (!/^\d{4}-\d{2}-\d{2}$/.test(iso || "")) return "";   // not a date we can judge; the server will
    var bits = iso.split("-"), born = new Date(+bits[0], +bits[1] - 1, +bits[2]);
    var now = new Date(), today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
    /* ONE REFUSAL, and the server's is the same one. This used to refuse today's date and anything
       inside the last year as well, which I wrote from a wrong reading of a real failed order: the
       customer has confirmed their date was CORRECT - a newborn - and the failure was the timeline's
       current-month bug. Refusing them here would have been worse than the crash, because it happens
       BEFORE the pay button and tells a buyer their right answer is wrong. A newborn's kundali is one
       of the commonest readings there is. */
    if (born.getTime() > today.getTime()) return T.birthFuture;
    return "";
  }

  /* "12 March 1998, 10:30, Pune" - in the page's language, with NO MONTH LIST ADDED TO THIS FILE.
   * Intl already knows the month names in all three, and a date written in words is the whole point:
   * "06/12/2026" is exactly the form in which a wrong date looks like a right one. */
  /* ONE PERSON'S LINE. Split out of bornSummary so the matching report can show both: that product
   * takes two sets of birth details and had NO confirm line at all, because this read `request.date`
   * and a pair request carries `request.boy` / `request.girl` instead. The product with twice as much
   * to get wrong was the one without the check that catches it. */
  function personLine(person, lang) {
    person = person || {};
    var iso = person.date || "";
    if (!iso) return "";
    var bits = iso.split("-"), shown = iso;
    try {
      /* -u-nu-latn ON MARATHI, and the reason it is only there. `mr-IN` alone renders the digits in
       Devanagari - "१२ मार्च, १९९८" - beside a time this same line writes as "10:30", so one date read
       two ways in one sentence. The server has settled this everywhere else: order_page.py writes
       `{day} {month name in the language} {year}` with Latin digits, and a buyer confirming a birth
       date typed in Latin digits should be shown it back the same way. `hi-IN` already does this, so
       it is left alone rather than given a tag it does not need. */
      shown = new Date(+bits[0], +bits[1] - 1, +bits[2]).toLocaleDateString(
        lang === "hi" ? "hi-IN" : (lang === "mr" ? "mr-IN-u-nu-latn" : "en-IN"),
        { day: "numeric", month: "long", year: "numeric" });
    } catch (ignore) { /* an engine without Intl for this locale: the ISO date is still unambiguous */ }
    var parts = [shown];
    if (person.time) parts.push(person.time);
    if (person.city) parts.push(person.city);
    return parts.join(", ");
  }

  function bornSummary(detail, lang) {
    var request = detail.request || {}, T = text(lang);
    if (request.boy || request.girl) {
      var boy = personLine(request.boy, lang), girl = personLine(request.girl, lang);
      var both = [];
      if (boy) both.push(T.bornBoy + " " + boy);
      if (girl) both.push(T.bornGirl + " " + girl);
      return both.join(" \u00b7 ");
    }
    return personLine({ date: birthDateOf(detail), time: request.time, city: request.city }, lang);
  }

  function validateForm(form, lang) {
    var T = text(lang), errors = [], email = (form.email || "").trim(), phone = (form.phone || "").replace(/[\s-]/g, "");
    // `state` is checked here as well as being a required <select> with no preselected value, so that a panel
    // built without its options - the one way this could ship broken - stops at a message the customer can
    // read instead of a 422 from an endpoint they cannot see.
    var confirm = (form.emailConfirm || "").trim();
    if (!email) errors.push({ field: "email", message: T.noEmail });
    else if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) errors.push({ field: "email", message: T.badEmail });
    else if (confirm.toLowerCase() !== email.toLowerCase()) {
      errors.push({ field: "emailConfirm", message: T.emailMismatch });
    }
    if (phone && !/^\+?[0-9]{10,13}$/.test(phone)) errors.push({ field: "phone", message: T.badPhone });
    // Last, so a wrong e-mail is still reported as a wrong e-mail: the contact fields are what the customer
    // was thinking about, and a tax field jumping the queue changes which problem they are told to fix first.
    if (!(form.state || "").trim()) errors.push({ field: "state", message: T.noState });
    return errors;
  }

  /* WHAT RAZORPAY SHOWS THE CUSTOMER, and why none of it is left to the dashboard.
   *
   * `name` comes from the SERVER (`order.merchant`, which is site.SITE_NAME) rather than from the page. It
   * used to be read from the og:site_name meta with document.title as a fallback, and that resolved correctly
   * on every page today - but a page shipped without that meta would have put its TITLE on the payment
   * window, and a page title is a sentence of SEO copy in three scripts - not a merchant name.
   * Writing the brand into this file instead was the wrong repair: the suite rejects a hard-coded brand name
   * anywhere in source, because the brand is configuration and a rebrand must stay an env change. The server
   * knows the configured name, so it sends it.
   *
   * `image` is new. Without it Razorpay shows its own placeholder beside the amount.
   * Square (512x512), served from our own origin, and built from `location.origin` because Razorpay's
   * script fetches it from outside our document - a relative path resolves against THEIR page, not ours.
   * Our CSP does not govern that fetch; it governs the page that loads checkout.js, which is unchanged.
   *
   * `description` is the catalogue item's name (service.py:105), so it is already per product -
   * "Detailed Janam Kundali Report", "AI consultation: 10 questions + Kundali PDF report".
   *
   * NOTE, and it is the reason to check the live window rather than trust this: the merchant name reported
   * as a stale company name is NOT this option - the configured name was already being sent. A name on the
   * ACCOUNT can still appear in their own chrome, the payment receipt and the bank statement, and only the
   * dashboard's business name changes that. */
  var MERCHANT_LOGO = "/static/icons/icon-512.png";  // a path, not a brand string - safe to name here

  /** Server order (POST /api/payments/order response) -> options for `new Razorpay(options)`. */
  function checkoutOptions(order, handlers) {
    return {
      key: order.key_id,
      amount: order.amount,
      currency: order.currency,
      name: order.merchant,
      image: (root.location && root.location.origin ? root.location.origin : "") + MERCHANT_LOGO,
      description: order.description,
      order_id: order.order_id,
      prefill: order.prefill || {},
      // INDIGO, NEVER GOLD - the brand rule for third-party widgets.
      // Razorpay paints its Checkout header with this colour and writes the header text on it in WHITE,
      // and there is no option to change that text. So whatever goes here is judged against white, on
      // the one screen where a customer types card details:
      //     --color-primary #241B54  15.44:1   <- this
      //     --color-card    #2E2660  13.44:1
      //     --color-accent  #E0A526   2.19:1   <- the Brand section 2 failure, and the tempting edit
      //     --color-saffron #D2691E   3.63:1
      // "The accent is for CTAs, and Checkout is a CTA" is the plausible-looking change that breaks it.
      // tests/test_payments.py asserts the CONTRAST rather than the hex, so re-branding stays possible
      // and gold stays impossible. No stylesheet test can see this: it is a JS literal handed to a
      // widget that renders outside our CSS and our CSP.
      theme: { color: "#241B54" },
      handler: handlers.success,
      modal: { ondismiss: handlers.dismiss, confirm_close: true }
    };
  }

  function isNumerology(view) { return !!view && view.product === "numerology-report"; }

  /** Order status from the server -> what to show: {state, title, text, done}. lang: "en" (default) | "mr". */
  function describe(view, lang) {
    var T = text(lang);
    // The server decides how long to promise - it knows which tier the order entitles. Anything unknown
    // falls back to the LONGER wait, never the shorter, so we can only ever over-state it.
    var wait = (view && view.report_wait) || WAIT_DEFAULT;
    // THE BUSY FIGURE, sent by the server beside the range (payments/service._wait_extras), so this
    // panel and the order page say the same thing about the same report. `others` is company and
    // never a position in a queue.
    var others = (view && view.report_wait_others) || 0;
    var mins = (view && view.report_wait_minutes) || 0;
    function w(s) {
      return String(s).replace("{wait}", wait).replace("{others}", others).replace("{minutes}", mins);
    }
    function isBusy() {
      // Busy only when other reports actually push this one past its usual time. A queue of nobody,
      // mentioned anyway, would be noise dressed up as transparency.
      return others > 0 && mins > parseInt(String(wait).split("-").pop(), 10);
    }
    if (!view || view.status !== "paid") return { state: "unpaid", done: true, title: T.unpaidTitle, text: T.unpaidText };
    if (view.kind === "pack" && !view.includes_report) {
      return { state: "credited", done: true, title: T.creditedTitle, text: T.creditedText.replace("{n}", view.messages) };
    }
    if (view.kind === "pack") { // the consultation purchase: questions are already credited, the Kundali PDF follows
      var n = view.messages;
      if (view.fulfilment === "ready") return { state: "ready", done: true, title: T.bundleReadyTitle.replace("{n}", n), text: T.bundleReadyText };
      if (view.fulfilment === "failed" && !view.retrying) return { state: "delayed", done: true, title: T.bundleDelayedTitle.replace("{n}", n), text: T.bundleDelayedText };
      return { state: "preparing", done: false, title: T.bundlePreparingTitle.replace("{n}", n), text: w(T.bundlePreparingText) };
    }
    if (view.fulfilment === "ready") return { state: "ready", done: true, title: T.readyTitle, text: T.readyText };
    if (view.fulfilment === "failed" && !view.retrying) return { state: "delayed", done: true, title: T.delayedTitle, text: T.delayedText };
    // A numerology report is written from numbers, not from a chart - say so while they wait.
    var preparing = isNumerology(view) && T.numerologyPreparingText ? T.numerologyPreparingText
      : (isBusy() && T.preparingBusyText ? T.preparingBusyText : T.preparingText);
    return { state: "preparing", done: false, title: T.preparingTitle, text: w(preparing) };
  }

  // Where each stage STARTS, as a fraction of the wait the server quoted. Reassurance, not telemetry: the
  // server reports one bit for this order ("ready" or not), so nothing here can know which part is being
  // written. It is built so it cannot lie in the way that would matter - THE LAST STAGE NEVER COMPLETES ON
  // A TIMER. Only `fulfilment === "ready"` completes it, and by then this box has been replaced by the ready
  // state, so the customer never sees four ticks and no download. Stages cannot rewind either: they are a
  // function of elapsed time, and elapsed comes from `paid_at`, so a reload or another device resumes where
  // the work actually is rather than restarting the theatre.
  var STAGE_START = [0, 0.08, 0.35, 0.8];

  function elapsedSincePaid(view) {
    var paid = view && view.paid_at;
    if (!paid) return 0;   // no paid_at: stage one is active, which is where a fresh payment is anyway
    var ms = typeof paid === "number" ? paid * 1000 : Date.parse(paid);
    return isNaN(ms) ? 0 : Math.max(0, Date.now() - ms);
  }

  /** [{label, state}] for the waiting screen; state is "done" | "active" | "waiting". Pure. */
  function reportStages(view, lang, elapsedMs) {
    var T = text(lang);
    // The stage names must describe the document being made. A numerology buyer was shown
    // "Calculating your exact chart" and "Writing your life timeline" - neither of which their
    // report contains.
    var labels = (isNumerology(view) && T.numerologyStages) ? T.numerologyStages : T.stages;
    var out = [];
    var top = parseInt(String((view && view.report_wait) || WAIT_DEFAULT).split("-").pop(), 10) * 60000;
    var ready = Boolean(view && view.fulfilment === "ready");
    var elapsed = Math.max(0, elapsedMs || 0);
    for (var i = 0; i < labels.length; i++) {
      var started = ready || elapsed >= STAGE_START[i] * top;
      var last = i === labels.length - 1;
      var next = !last && (ready || elapsed >= STAGE_START[i + 1] * top);
      out.push({ label: labels[i], state: !started ? "waiting" : (ready || next ? "done" : "active") });
    }
    return out;
  }

  root.AstroPay = { orderBody: orderBody, validateForm: validateForm, checkoutOptions: checkoutOptions, describe: describe,
    birthDateProblem: birthDateProblem, bornSummary: bornSummary, birthDateOf: birthDateOf,
    reportStages: reportStages, elapsedSincePaid: elapsedSincePaid, textFor: text,
    defaultReportLanguage: defaultReportLanguage, waitFor: waitFor, pollLimitMs: pollLimitMs, WAIT: WAIT,
    charge: charge, chargeText: chargeText, CHECKOUT_URL: CHECKOUT_URL,
    loadCheckout: loadCheckout };
  if (typeof document === "undefined") return;

  /* ---------- DOM ---------- */

  var scriptTag = document.querySelector("script[data-pay]");
  var enabled = Boolean(scriptTag && scriptTag.getAttribute("data-enabled") === "1");
  var PENDING_KEY = "pending-order";
  var pageLang = (document.documentElement.getAttribute("lang") || "en").slice(0, 2);
  var T = text(pageLang);

  function api(method, url, body) {
    return fetch(url, {
      method: method, credentials: "same-origin",
      headers: body ? { "Content-Type": "application/json", Accept: "application/json" } : { Accept: "application/json" },
      body: body ? JSON.stringify(body) : undefined
    }).then(function (response) {
      return response.json().catch(function () { return null; }).then(function (data) {
        return { ok: response.ok, status: response.status, body: data };
      });
    }).catch(function () { return { ok: false, status: 0, body: null }; });
  }

  function errorMessage(result, fallback) {
    var detail = result && result.body && result.body.detail;
    if (detail && typeof detail === "object" && detail.message) return detail.message;
    if (result && result.status === 0) return T.offline;
    return fallback;
  }

  function node(tag, className, text) {
    var element = document.createElement(tag);
    if (className) element.className = className;
    if (text !== undefined && text !== null) element.textContent = text;
    return element;
  }

  function remember(value) {
    try {
      if (value) window.localStorage.setItem(PENDING_KEY, JSON.stringify(value));
      else window.localStorage.removeItem(PENDING_KEY);
    } catch (ignore) { /* storage unavailable: only the "come back later" banner is lost */ }
  }

  var checkoutPromise = null;
  function loadCheckout() {
    if (root.Razorpay) return Promise.resolve();
    if (!checkoutPromise) {
      checkoutPromise = new Promise(function (resolve, reject) {
        var script = document.createElement("script");
        script.src = CHECKOUT_URL;
        script.onload = function () { if (root.Razorpay) resolve(); else reject(new Error("checkout.js loaded without Razorpay")); };
        script.onerror = function () { checkoutPromise = null; reject(new Error("checkout.js failed to load")); };
        document.head.appendChild(script);
      });
    }
    return checkoutPromise;
  }

  /* ---------- status box (after payment, and on /order/{token}) ---------- */

  function renderStatus(box, view, extra) {
    var info = describe(view, pageLang);
    box.innerHTML = "";
    box.className = "pay-status pay-status--" + info.state;
    box.setAttribute("data-state", info.state);
    box.appendChild(node("p", "pay-status__title", info.title));
    box.appendChild(node("p", null, info.text));
    if (info.state === "preparing") {
      // The stage list replaces the bare spinner: same reassurance, but it says WHAT is happening. It
      // re-renders on every status poll, which is what advances it - no timer of its own to leak.
      var list = node("ol", "pay-stages");
      var stages = reportStages(view, pageLang, elapsedSincePaid(view));
      for (var s = 0; s < stages.length; s++) {
        var row = node("li", "pay-stages__step is-" + stages[s].state);
        var mark = node("span", "pay-stages__mark", stages[s].state === "done" ? "\u2713" : "");
        mark.setAttribute("aria-hidden", "true");
        row.appendChild(mark);
        row.appendChild(node("span", "pay-stages__label", stages[s].label));
        if (stages[s].state === "active") row.setAttribute("aria-current", "step");
        list.appendChild(row);
      }
      box.appendChild(list);
      if (view && view.email_copy) {
        box.appendChild(node("p", "pay-status__email small", T.emailCopy.replace("{email}", view.email_copy)));
      }
    }
    if (view && view.pdf_url) {
      var download = node("a", "btn btn--cta pay-status__download", T.download);
      download.setAttribute("href", view.pdf_url);
      download.setAttribute("download", "");
      box.appendChild(download);
    }
    if (view && view.order_url && !(extra && extra.onOrderPage)) {
      var keep = node("p", "pay-status__link small", T.orderPage);
      var link = node("a", null, window.location.origin + view.order_url);
      link.setAttribute("href", view.order_url);
      keep.appendChild(link);
      box.appendChild(keep);
    }
    if (view && view.status === "paid") box.appendChild(node("p", "small pay-status__id", T.reference + view.order_id));
    return info;
  }

  function poll(box, orderId, token, extra) {
    var started = Date.now(), limit = pollLimitMs(null);
    function tick() {
      api("GET", "/api/payments/order/" + encodeURIComponent(orderId) + (token ? "?token=" + encodeURIComponent(token) : "")).then(function (result) {
        if (result.ok && result.body) {
          limit = pollLimitMs(result.body.report_wait);  // the promise this order was actually given
          var info = renderStatus(box, result.body, extra);
          if (info.done) { if (info.state !== "unpaid") remember(null); return; }
        }
        if (Date.now() - started < limit) window.setTimeout(tick, POLL_MS);
      });
    }
    window.setTimeout(tick, POLL_MS);
  }

  /* ---------- order page ---------- */

  var orderBox = document.getElementById("order-status");
  if (orderBox) {
    // Always ask the server once: the first paint is server-rendered and may not know about the report that comes
    // with a consultation purchase, or about a job that finished since. Keeps polling only while something is pending.
    (function () {
      var id = orderBox.getAttribute("data-order-id"), token = orderBox.getAttribute("data-order-token");
      api("GET", "/api/payments/order/" + encodeURIComponent(id) + (token ? "?token=" + encodeURIComponent(token) : "")).then(function (result) {
        var info = result.ok && result.body ? renderStatus(orderBox, result.body, { onOrderPage: true }) : null;
        if (!info || !info.done) poll(orderBox, id, token, { onOrderPage: true });
      });
    })();
  }

  /* ---------- buying ---------- */

  function panelFor(button) {
    var holder = button.parentNode, panel = holder.querySelector(".pay");
    if (!panel) {
      panel = node("div", "pay");
      holder.insertBefore(panel, button.nextSibling);
    }
    return panel;
  }

  function say(panel, text, tone) {
    var message = panel.querySelector(".pay__message");
    if (!message) { message = node("p", "pay__message"); message.setAttribute("role", "status"); panel.appendChild(message); }
    message.textContent = text || "";
    message.className = "pay__message" + (tone ? " pay__message--" + tone : "");
    message.hidden = !text;
  }

  function afterPayment(panel, button, view) {
    var info = describe(view, pageLang), box = node("div", "pay-status");
    box.setAttribute("role", "status");
    if (view.kind === "pack" && !view.already_paid) {
      document.dispatchEvent(new CustomEvent("consultation:credited", { detail: view })); // chat.js re-opens the input
      if (!view.includes_report) { remember(null); say(panel, info.title + ". " + info.text, "ok"); return; }
      // The paywall card (where the button and panel live) disappears once the chat re-opens, so the report status
      // goes just above it, outside the card.
      var card = button.closest ? button.closest("aside") : null;
      var old = document.getElementById("pay-bundle-status");
      if (old && old.parentNode) old.parentNode.removeChild(old);
      box.id = "pay-bundle-status";
      say(panel, "");
      if (card && card.parentNode) card.parentNode.insertBefore(box, card); else panel.appendChild(box);
      renderStatus(box, view);
      if (!info.done) poll(box, view.order_id, null); else remember(null);
      return;
    }
    button.hidden = true;
    panel.innerHTML = "";
    panel.appendChild(box);
    renderStatus(box, view);
    if (!info.done) poll(box, view.order_id, null);
    else remember(null);
  }

  function pay(panel, button, detail, form, trigger) {
    trigger.disabled = true;
    say(panel, T.opening);
    function fail(text) { trigger.disabled = false; say(panel, text, "error"); }

    api("POST", "/api/payments/order", orderBody(detail, form)).then(function (created) {
      if (created.status === 503 && created.body && created.body.detail && created.body.detail.error === "payments_not_configured") {
        return fail(button.getAttribute("data-notice") || "Online payment is launching soon. Your free result above is complete and yours to keep.");
      }
      if (!created.ok || !created.body) return fail(errorMessage(created, T.startFailed));
      var order = created.body;
      if (order.already_paid) { trigger.disabled = false; return afterPayment(panel, button, order); }
      remember({ order_id: order.order_id, product: order.product, at: Date.now() });

      loadCheckout().then(function () {
        var checkout = new root.Razorpay(checkoutOptions(order, {
          success: function (payment) {
            say(panel, T.confirming);
            api("POST", "/api/payments/verify", {
              razorpay_order_id: payment.razorpay_order_id,
              razorpay_payment_id: payment.razorpay_payment_id,
              razorpay_signature: payment.razorpay_signature
            }).then(function (verified) {
              trigger.disabled = false;
              if (verified.ok && verified.body && verified.body.status === "paid") return afterPayment(panel, button, verified.body);
              // The webhook may still confirm it: keep watching the order instead of telling a payer "failed".
              say(panel, errorMessage(verified, T.stillConfirming), "error");
              var box = node("div", "pay-status"); panel.appendChild(box);
              poll(box, order.order_id, null);
            });
          },
          dismiss: function () {
            // UPI apps sometimes finish after the window is closed: ask the server once before saying "not completed".
            api("GET", "/api/payments/order/" + encodeURIComponent(order.order_id)).then(function (current) {
              trigger.disabled = false;
              if (current.ok && current.body && current.body.status === "paid") return afterPayment(panel, button, current.body);
              remember(null);
              say(panel, T.closed, "error");
            });
          }
        }));
        checkout.on("payment.failed", function (response) {
          var reason = response && response.error && response.error.description;
          say(panel, (reason ? reason + " " : "") + T.failed, "error");
        });
        say(panel, "");
        /* DECISION (44): InitiateCheckout, at the moment the buyer is actually sent to Razorpay.
         * `order.amount` is paise, from the server - the browser never decides what a thing costs.
         * window.rkAdEvent exists only when the tags are configured AND the reader consented. */
        if (window.rkAdEvent) {
          window.rkAdEvent("InitiateCheckout", {
            content_type: "product",
            content_ids: order.product ? [order.product] : [],
            value: (order.amount || 0) / 100,
            currency: order.currency || "INR"
          });
        }
        checkout.open();
      }).catch(function () {
        fail(T.blocked);
      });
    });
  }

  /** What this button will actually charge, read off the button the server rendered: {base, gst, total, rate}.
   *
   * The numbers are NOT computed here. GST is a server setting (app/payments/gst.py) and the prices are the
   * server catalogue's, so the tax split is rendered into data attributes beside `data-price-inr` - the same
   * rule the price has always followed, for the same reason: a figure typed into JS is a figure that can
   * disagree with the charge. The one arithmetic-free fallback is a page whose server sends no tax at all,
   * where the listed price IS the charge; tests/test_gst.py pins the attributes so that stops being a guess.
   */
  function charge(button, detail) {
    function number(name) {
      var raw = button && button.getAttribute ? button.getAttribute(name) : null;
      var value = raw === null || raw === "" ? NaN : Number(raw);
      return isFinite(value) ? value : null;
    }
    // data-base-inr is the TAXABLE VALUE and data-price-inr is the LISTED price. They are the same number only
    // under exclusive pricing: with GST_INCLUSIVE=1 the listed price IS the total, so reading the base off
    // data-price-inr made the panel print "\u20b9249 + \u20b937.98 GST = \u20b9249" - three numbers that do not add up,
    // on the screen where the customer decides to pay. Caught by scripts/browser_check_payments.py run with the
    // flag flipped, which is the only place that combination had ever been rendered.
    var base = number("data-base-inr");
    if (base === null) base = number("data-price-inr");
    if (base === null) base = typeof detail.priceInr === "number" ? detail.priceInr : null;
    var total = number("data-total-inr"), gst = number("data-gst-inr"), rate = button && button.getAttribute
      ? button.getAttribute("data-gst-rate") : null;
    if (total === null || gst === null || !gst) return { base: base, gst: 0, total: base, rate: null };
    return { base: base, gst: gst, total: total, rate: rate };
  }

  /** The rupee amounts as STRINGS, exactly as the server formatted them.
   *
   * `charge()` above parses the same attributes into numbers, and numbers are for deciding, not for showing:
   * Number("83.90") prints as "83.9", so a \u20b999 product under inclusive pricing displayed a taxable value of
   * "\u20b983.9" - a rupee amount with one decimal, which no statement has ever shown. Money is formatted ONCE, by
   * gst.money() on the server, and carried here as text. Never re-derived in JS.
   */
  function chargeText(button, amounts) {
    function text(name, fallback) {
      var raw = button && button.getAttribute ? button.getAttribute(name) : null;
      return raw === null || raw === "" ? String(fallback) : raw;
    }
    return { base: text("data-base-inr", amounts.base), gst: text("data-gst-inr", amounts.gst),
             total: text("data-total-inr", amounts.total) };
  }

  /** The three money rows above the Pay button: price, GST, total.
   *
   * Shown before Checkout opens rather than only inside it. The prices on the page are GST-EXCLUSIVE, so a
   * buyer who read "\u20b9249" and is asked for \u20b9293.82 has one question, and the answer belongs on our page
   * and in their language - Razorpay's window shows a total and no explanation of it. Nothing is rendered
   * when there is no tax: two identical rows and a zero would be noise, not disclosure. */
  function moneyRows(panel, amounts, shown) {
    if (!amounts.gst || !amounts.rate) return;
    var table = node("dl", "pay__sum");
    [[T.priceLabel, shown.base, ""], [T.gstLabel.replace("{rate}", amounts.rate), shown.gst, ""],
     [T.totalLabel, shown.total, " pay__sum__total"]].forEach(function (row) {
      var line = node("div", "pay__sum__row" + row[2]);
      line.appendChild(node("dt", null, row[0]));
      line.appendChild(node("dd", null, "\u20b9" + row[1]));
      table.appendChild(line);
    });
    panel.appendChild(table);
  }

  /** The panel shown before Checkout opens. `withLanguage` adds the report-language select.
   *
   * ONE panel for both products, and the consultation only got one when GST did. Until then a consultation
   * buy went straight to Checkout with an empty form, and `orderBody` therefore sent no `email` - which
   * POST /api/payments/order has REQUIRED since 2026-09-26, so every consultation purchase was refused with
   * a 422 before Razorpay ever opened. The test for that path passed a form the page never collected, so it
   * proved the body was right and nothing about the button. The e-mail is what the permanent order link is
   * sent to, so there was never a version of this that could skip the field.
   */
  function openPanel(button, detail, withLanguage) {
    var panel = panelFor(button);
    if (panel.getAttribute("data-open") === "1") {
      var open = panel.querySelector("select, input");
      if (open) open.focus();
      return;
    }
    panel.setAttribute("data-open", "1");
    panel.innerHTML = "";

    function field(id, labelText, control, hint) {
      var wrap = node("div", "pay__field"), label = node("label", null, labelText);
      label.setAttribute("for", id); control.id = id;
      wrap.appendChild(label); wrap.appendChild(control);
      if (hint) wrap.appendChild(node("span", "pay__hint", hint));
      panel.appendChild(wrap);
      return control;
    }

    /** The place-of-supply select, cloned from the options the SERVER rendered into #pay-state-options.
     *
     * Not a list in this file: 36 states in three languages is reference data a tax return is filed against,
     * and a copy here would be a second source of truth for it. The first option is an empty placeholder, so
     * "unset" is a state the customer has to leave rather than a default they can pay through - a preselected
     * Maharashtra would classify every silent buyer as intra-state. */
    function stateSelect() {
      var select = document.createElement("select");
      select.required = true;
      var blank = node("option", null, T.statePick);
      blank.value = "";
      select.appendChild(blank);
      var source = document.getElementById("pay-state-options");
      if (source) {
        var options = source.content ? source.content.querySelectorAll("option") : source.querySelectorAll("option");
        for (var i = 0; i < options.length; i++) select.appendChild(options[i].cloneNode(true));
      }
      return select;
    }

    var language = null;
    if (withLanguage) {
      var saved = null;
      try { saved = window.localStorage.getItem("report-language"); } catch (ignore) { /* default */ }
      saved = defaultReportLanguage(pageLang, saved);
      language = document.createElement("select");
      LANGUAGES.forEach(function (entry) {
        var option = node("option", null, entry[1]);
        option.value = entry[0];
        if (entry[0] === saved) option.selected = true;
        language.appendChild(option);
      });
      field("pay-language", T.language, language);
    }
    var email = document.createElement("input"); email.type = "email"; email.autocomplete = "email"; email.maxLength = 120;
    email.required = true;
    field("pay-email", T.email, email, T.emailHint);
    // Second box, and deliberately NOT autofilled: the point is that it is typed again, so a browser
    // repeating the first one would confirm nothing.
    var emailConfirm = document.createElement("input");
    emailConfirm.type = "email"; emailConfirm.autocomplete = "off"; emailConfirm.maxLength = 120;
    emailConfirm.required = true;
    field("pay-email-confirm", T.emailConfirm, emailConfirm);
    var phone = document.createElement("input"); phone.type = "tel"; phone.autocomplete = "tel"; phone.inputMode = "numeric"; phone.maxLength = 16;
    field("pay-phone", T.phone, phone);

    /* TWO FIELDS FEWER FOR SOMEBODY WHO IS SIGNED IN.
     *
     * The confirm field exists because a typo sends a paid report to a stranger - which is a real risk
     * for an address typed here, and no risk at all for the one the customer signed in with: a code was
     * sent to it and they read it. So when the server knows the address, it is filled in and the second
     * field goes away, with a line saying where the report will go and a link to use another address -
     * which brings both fields back exactly as they were.
     *
     * Fetched rather than rendered into the page: tool pages carry no Cache-Control of their own, and an
     * address in one could be held by a shared cache and served to the next person through it. The panel
     * is built first and adjusted when the answer arrives, so a slow or failed request costs nothing -
     * the customer simply types their address, as before.
     */
    fetch("/api/account/email", { credentials: "same-origin" })
      .then(function (response) { return response.ok ? response.json() : null; })
      .then(function (data) {
        var known = data && data.email;
        if (!known || email.value) return;
        email.value = known;
        var confirmRow = emailConfirm.closest(".pay__field");
        if (confirmRow) confirmRow.hidden = true;
        emailConfirm.value = known;          // the equality check downstream is left untouched
        var note = node("p", "pay__known", T.emailKnown.replace("{email}", known));
        var change = node("button", "pay__change", T.emailChange);
        change.type = "button";
        change.addEventListener("click", function () {
          email.value = "";
          emailConfirm.value = "";
          if (confirmRow) confirmRow.hidden = false;
          note.remove();
          email.focus();
        });
        note.appendChild(change);
        email.closest(".pay__field").appendChild(note);
      })
      .catch(function () { /* signed out, offline, or refused: the panel is already correct */ });
    // On both product paths, because both post to the same endpoint and it requires this.
    var state = field("pay-state", T.state, stateSelect());

    /* PAY FROM THE WALLET, when there is anything in it.
     *
     * FETCHED, NOT RENDERED INTO THE PAGE, for the same reason the address above is: a tool page
     * carries no Cache-Control of its own, so a balance baked into one could be held by a shared cache
     * and shown to the next person through it. The panel is built first and gains this row when the
     * answer arrives, so a slow, failed or signed-out request costs nothing.
     *
     * TICKED BY DEFAULT: a balance exists to be spent, and otherwise the gateway is asked for the whole
     * price while the customer's own money sits unused - which is the complaint that started this work.
     * The row says what it does and can be unticked.
     *
     * NO SPLIT IS SHOWN HERE, deliberately rather than by omission. The exact division needs the order
     * total in paise beside the balance in paise, and this page has the total only as the string the
     * server formatted - deriving money in this file is what once printed "Rs 83.9" on a checkout. The
     * server computes the split and Razorpay opens for the remainder.
     */
    var useWallet = null;
    fetch("/api/payments/wallet", { credentials: "same-origin" })
      .then(function (response) { return response.ok ? response.json() : null; })
      .then(function (data) {
        if (!data || !data.signed_in || !(data.balance_paise > 0)) return;
        var row = node("div", "pay__field pay__wallet");
        useWallet = document.createElement("input");
        useWallet.type = "checkbox";
        useWallet.id = "pay-use-wallet";
        useWallet.checked = true;
        var label = node("label", null, T.walletUse.replace("{balance}", String(data.balance_inr)));
        label.setAttribute("for", "pay-use-wallet");
        row.appendChild(useWallet);
        row.appendChild(label);
        row.appendChild(node("span", "pay__hint", T.walletNote));
        var money = panel.querySelector(".pay__money");
        if (money) panel.insertBefore(row, money);
        else panel.appendChild(row);
      })
      .catch(function () { /* signed out, offline or refused: the panel is already correct */ });

    var amounts = charge(button, detail), shown = chargeText(button, amounts);
    moneyRows(panel, amounts, shown);
    /* WHAT THEY ARE BUYING A READING OF, stated beside the button that pays for it.
     *
     * READ THIS BEFORE CHANGING IT TO AN EXTRA TAP. The decision asked for a confirm step - "Born 12
     * March 1998, 10:30, Pune - correct?" - before the Razorpay button. It is rendered here as the
     * line directly above that button, with a Change control, rather than as a second click every
     * buyer must make: the information is where the decision is already being taken, and nobody can
     * pay without it on screen. An extra tap on every sale to catch a mistake made by a minority is a
     * tax on the majority, and a tap people learn to make without reading catches nothing. If the
     * explicit acknowledgement is wanted anyway, it is a button and a flag here, not a redesign. */
    var summary = bornSummary(detail, pageLang);
    if (summary) {
      /* "Born" prefixes ONE person; for the pair each half already carries its own label, and
         "Born Boy: 15 May 1994 ... Girl: ..." reads as though the boy were named Born. The label
         stays out of bornSummary itself because tests/test_seo.py pins that function's unlabelled
         contract in all three languages. */
      var who = detail.request || {};
      var labelled = (who.boy || who.girl) ? summary : T.bornLabel + " " + summary;
      var subject = node("p", "pay__subject", labelled + " " + T.bornAsk);
      var dateField = document.querySelector("[data-date-part=\"day\"]");
      if (dateField) {
        var change = node("button", "pay__change", T.bornChange);
        change.type = "button";
        change.addEventListener("click", function () {
          // Leaves the panel open: they come back to a form they have already filled in, and closing
          // it would lose the e-mail they just typed.
          if (dateField.scrollIntoView) dateField.scrollIntoView({ block: "center" });
          dateField.focus();
        });
        subject.appendChild(document.createTextNode(" "));
        subject.appendChild(change);
      }
      panel.appendChild(subject);
    }
    var go = node("button", "btn btn--cta pay__go", T.pay.replace("{total}", shown.total));
    go.type = "button";
    panel.appendChild(go);
    panel.appendChild(node("p", "pay__hint", T.methods.replace("{wait}", waitFor(detail.product))));
    go.addEventListener("click", function () {
      var form = { email: email.value, emailConfirm: emailConfirm.value, phone: phone.value,
        state: state.value, useWallet: !!(useWallet && useWallet.checked) };
      if (language) form.language = language.value;
      // FIRST, because a birth date that cannot be a birth date makes the rest of the form moot: the
      // order would be refused by the server anyway, and the customer would have been sent to a
      // payment window to find out.
      var dateProblem = birthDateProblem(birthDateOf(detail), pageLang);
      if (dateProblem) {
        say(panel, dateProblem, "error");
        var dayField = document.querySelector("[data-date-part=\"day\"]");
        if (dayField) { dayField.focus(); }
        return;
      }
      var problems = validateForm(form, pageLang);
      if (problems.length) {
        var fields = { phone: phone, emailConfirm: emailConfirm, state: state, email: email };
        say(panel, problems[0].message, "error");
        (fields[problems[0].field] || email).focus();
        return;
      }
      if (language) { try { window.localStorage.setItem("report-language", language.value); } catch (ignore) { /* fine */ } }
      pay(panel, button, detail, form, go);
    });
    (language || email).focus();
  }


  if (enabled) {
    document.addEventListener("product:purchase", function (event) {
      var detail = event.detail || {}, button = event.target;
      if (!detail.product || !button || !button.getAttribute) return;
      event.preventDefault(); // payments are on: app.js must not show its "launching soon" note
      var notice = document.getElementById("cta-notice");
      if (notice) notice.hidden = true;
      if (isConsultation(detail.product)) {
        if (!detail.sessionId) return;
        // No report-language select: a consultation purchase is written in the language of the conversation
        // it belongs to, which the server reads off the session - offering a choice here would let the
        // buyer pick a language for a report that will be written in another one.
        openPanel(button, detail, false);
      } else if (detail.request || detail.numerology) {
        // OR detail.numerology. A numerology report is not about a chart, so it never has a
        // `request` - app.js says so where it attaches the button's own details - and this branch
        // asked for one. The body builder below has always known how to read detail.numerology;
        // nothing ever reached it, so the Rs 199 button opened no panel and sold nothing.
        openPanel(button, detail, true);
      }
    });

    // Came back after paying (tab closed during payment, UPI app switch ...): point to the order page.
    try {
      var pending = JSON.parse(window.localStorage.getItem(PENDING_KEY) || "null");
      if (pending && pending.order_id && Date.now() - pending.at < 24 * 3600 * 1000 && !orderBox) {
        api("GET", "/api/payments/order/" + encodeURIComponent(pending.order_id)).then(function (result) {
          if (!result.ok || !result.body || result.body.status !== "paid") { if (result.status === 404) remember(null); return; }
          remember(null);
          // a plain pack has nothing to download (chat.js shows the new balance by itself); the consultation purchase has its PDF
          if (!result.body.order_url || (result.body.kind === "pack" && !result.body.includes_report)) return;
          var main = document.getElementById("main"), banner = node("div", "wrap pay-banner");
          banner.setAttribute("role", "status");
          banner.appendChild(node("span", null, "Your payment for " + result.body.product_name + " was received. "));
          var link = node("a", null, "Open your order page");
          link.setAttribute("href", result.body.order_url);
          banner.appendChild(link);
          if (main) main.insertBefore(banner, main.firstChild);
        });
      } else if (pending && !orderBox) {
        remember(null);
      }
    } catch (ignore) { /* no storage */ }
  }
})(typeof window !== "undefined" ? window : globalThis);


/* THE ONE-TAP RATING under a delivered report.
 *
 * Buttons, not a form: there is nothing to submit and nowhere to navigate to. A tap posts the score with
 * the order token - the same credential the download on this page already uses - and swaps the row for a
 * thank-you line.
 *
 * A FAILED POST LEAVES THE BUTTONS. A rating that did not record must never look like one that did; the
 * row says so and the customer can tap again. Nothing here can affect the report, the download or the
 * payment, and every path ends with the page exactly as usable as it was.
 */
(function () {
  // NO DOM IN THE TEST ENGINE. This file is also evaluated by py_mini_racer, which reads pay.js's text
  // tables to check they match the server's - a bare JS VM with no `document` in it. A top-level DOM
  // read here fails the whole file, and every test that evaluates it reports a JSEvalException about
  // something unrelated. render.js learned this earlier in the same batch; this is the second time.
  if (typeof document === "undefined") return;
  /* The same reason as the guard above, for the same double-load: two bindings here would send two
     ratings for one click. This IIFE exports nothing, so it needs a flag of its own. */
  if (window.__astroRatingWired) return;
  window.__astroRatingWired = true;
  var row = document.getElementById("rating");
  if (!row) return;

  var scores = row.querySelector(".rating__scores");
  var prompt = row.querySelector(".rating__prompt");

  function say(message) {
    if (scores) scores.remove();
    if (prompt) prompt.textContent = message;
  }

  row.addEventListener("click", function (event) {
    var button = event.target.closest(".rating__score");
    if (!button || row.dataset.sent === "1") return;
    row.dataset.sent = "1";
    fetch("/api/payments/order/rating", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        token: row.dataset.orderToken,
        score: Number(button.dataset.score),
        language: row.dataset.lang || null
      })
    }).then(function (response) {
      if (!response.ok) throw new Error(String(response.status));
      say(row.dataset.thanks);
    }).catch(function () {
      row.dataset.sent = "";
      if (prompt) prompt.textContent = row.dataset.failed;
    });
  });
})();
