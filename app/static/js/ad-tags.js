/* Meta Pixel and Google Ads, loaded only after the reader has said yes.
 *
 * NOTHING IS FETCHED UNTIL THEN. The identifiers are not in the page at all until consent is
 * recorded (see app/web/ad_tags.py), so with no consent this file finds nothing to do and inserts
 * nothing. Loading a tag and then asking it to behave is not consent: by the time its script runs it
 * has already set its cookies and already reported the visit.
 *
 * NO INLINE SCRIPT ANYWHERE, because the site's CSP forbids it - the same reason analytics.js
 * exists as a file instead of the snippet Google hands out.
 */
(function () {
  "use strict";

  var root = document.currentScript;
  if (!root) { return; }

  var pixelId = (root.getAttribute("data-pixel-id") || "").trim();
  var adsId = (root.getAttribute("data-ads-id") || "").trim();
  var label = (root.getAttribute("data-purchase-label") || "").trim();
  var value = (root.getAttribute("data-purchase-value") || "").trim();
  var currency = (root.getAttribute("data-purchase-currency") || "INR").trim();
  /* The order id. Both partners dedupe on an id we supply, so a reader who reloads the order
   * page reports one conversion and not two. It is the order id and nothing about the person. */
  var purchaseId = (root.getAttribute("data-purchase-id") || "").trim();
  /* The product this page is selling, if it is a sales page. Decision (44) asks for ViewContent on
   * the Varsh Darpan page; it is a data attribute rather than a path test so the next sales page
   * needs no change here. */
  var viewProduct = (root.getAttribute("data-view-product") || "").trim();
  var viewValue = (root.getAttribute("data-view-value") || "").trim();

  function addScript(src) {
    var tag = document.createElement("script");
    tag.async = true;
    tag.src = src;
    document.head.appendChild(tag);
    return tag;
  }

  if (pixelId) {
    /* Facebook's own snippet, with its bootstrap written out rather than eval'd from a string. */
    var fbq = window.fbq = window.fbq || function () {
      (fbq.callMethod ? fbq.callMethod.apply(fbq, arguments) : fbq.queue.push(arguments));
    };
    fbq.queue = fbq.queue || [];
    fbq.loaded = true;
    fbq.version = "2.0";
    window._fbq = window._fbq || fbq;
    addScript("https://connect.facebook.net/en_US/fbevents.js");
    fbq("init", pixelId);
    fbq("track", "PageView");
  }

  if (adsId) {
    window.dataLayer = window.dataLayer || [];
    function gtag() { window.dataLayer.push(arguments); }
    window.gtag = window.gtag || gtag;
    addScript("https://www.googletagmanager.com/gtag/js?id=" + encodeURIComponent(adsId));
    gtag("js", new Date());
    gtag("config", adsId);
  }

  /* ONE WAY IN FOR EVERY OTHER EVENT. pay.js knows when a checkout opens and nothing else about
   * advertising; this keeps the partners' names, the consent rule and the configured check in one
   * file, so a caller is a single guarded line. Silent and harmless when nothing is configured or
   * the reader said no, because then this script was never loaded at all. */
  window.rkAdEvent = function (name, params) {
    var payload = params || {};
    if (pixelId && window.fbq) {
      window.fbq("track", name, payload);
    }
    if (adsId && window.gtag) {
      window.gtag("event", name, payload);
    }
  };

  /* A SALES PAGE, SEEN. Fired once on load, with the price the page is actually showing. */
  if (viewProduct) {
    var seen = { content_type: "product", content_ids: [viewProduct], currency: currency };
    var seenValue = parseFloat(viewValue);
    if (!isNaN(seenValue) && seenValue > 0) { seen.value = seenValue; }
    window.rkAdEvent("ViewContent", seen);
  }

  /* THE PURCHASE EVENT, and only where the server said this is a paid order. The value is read from
   * the page rather than computed here: the server knows what was actually charged, and a number
   * worked out in the browser is a number a reader can edit. */
  if (value) {
    var amount = parseFloat(value);
    if (!isNaN(amount) && amount > 0) {
      if (pixelId && window.fbq) {
        /* The fourth argument is Meta's: eventID is what it deduplicates on. */
        window.fbq("track", "Purchase", { value: amount, currency: currency },
                   purchaseId ? { eventID: purchaseId } : undefined);
      }
      if (adsId && label && window.gtag) {
        var conversion = {
          send_to: adsId + "/" + label, value: amount, currency: currency
        };
        if (purchaseId) { conversion.transaction_id = purchaseId; }
        window.gtag("event", "conversion", conversion);
      }
    }
  }
})();
