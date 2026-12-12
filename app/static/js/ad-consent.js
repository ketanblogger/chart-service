/* The consent strip: shown only when there is something to consent to.
 *
 * The server decides whether to render it at all (app/web/ad_tags.py: `should_ask`), so this file
 * does nothing on a page that does not carry one - which is every page of the site until the
 * proprietor supplies a Pixel or Ads identifier.
 *
 * ON "YES" THE PAGE RELOADS. The identifiers are only put into the HTML once the cookie says yes,
 * so the tags cannot start on the click; the reload is what makes them appear, and it means there
 * is exactly one path by which they ever load. On "no" nothing reloads and nothing is fetched.
 */
(function () {
  "use strict";

  var strip = document.getElementById("ad-consent");
  if (!strip) { return; }

  /* HOW TALL THE STRIP IS, published to the stylesheet.
   *
   * It is fixed to the bottom edge, and so are the sticky "get your report" bar and the wallet
   * chip - so without this it sits ON TOP of the two things a buyer actually clicks, and swallows
   * the click. Nothing caught that until the identifiers arrived, because an unconfigured site
   * never renders the strip at all: two browser checks failed the same afternoon with
   * "<div id=ad-consent> intercepts pointer events".
   *
   * The height cannot be a constant: the text wraps to two or three lines on a narrow phone. So it
   * is measured and published as --ad-consent-h, and site.css lifts the other bottom layers by it.
   */
  function publishHeight() {
    var tall = strip.hidden ? 0 : strip.offsetHeight;
    document.documentElement.style.setProperty("--ad-consent-h", tall + "px");
  }
  publishHeight();
  window.addEventListener("resize", publishHeight);
  /* Web fonts and a late stylesheet both change the wrap, and so the height, after first paint - and
     `load` is too blunt a signal for it. A font swapping rewrapped this strip by one line, 18px, AFTER
     the page had settled: readers get a late jump at the bottom of every page, and anything measuring
     the document gets coordinates that are already wrong. It showed up as the rendered-contrast gate
     reporting dark text on white as 3.40:1 - the measuring box had been left half a line above the
     glyphs it was aimed at, so it read their faint bottom edges - and as a page that changed size
     between two photographs of it. A ResizeObserver cannot miss the change, whatever causes it. */
  if (window.ResizeObserver) {
    new window.ResizeObserver(publishHeight).observe(strip);
  } else {
    window.addEventListener("load", publishHeight);
    if (document.fonts && document.fonts.ready) { document.fonts.ready.then(publishHeight); }
  }

  function answer(choice) {
    strip.hidden = true;
    publishHeight();
    var done = function () { if (choice === "yes") { window.location.reload(); } };
    try {
      fetch("/api/ad-consent", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ choice: choice }),
        credentials: "same-origin"
      }).then(done, done);
    } catch (err) {
      done();
    }
  }

  var yes = strip.querySelector("[data-consent='yes']");
  var no = strip.querySelector("[data-consent='no']");
  if (yes) { yes.addEventListener("click", function () { answer("yes"); }); }
  if (no) { no.addEventListener("click", function () { answer("no"); }); }
})();
