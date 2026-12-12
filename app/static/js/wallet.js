/* The wallet recharge: four amounts or your own, Razorpay Checkout, then wait for the webhook.
 *
 * WHY IT POLLS INSTEAD OF BELIEVING THE BROWSER. A recharge is credited by app/payments/wallet_topup
 * .credit_paid, called from the SIGNED webhook - never from anything this file says. The checkout
 * success handler is the one signal a customer can replay, so the balance here comes from asking the
 * server again, and the honest message when the poll runs out is "it will appear here", not an error:
 * the money is taken and the webhook is authoritative, just slower than the redirect.
 *
 * EVERY ROOT, NOT ONE. It drives each `[data-wallet-topup]` element on the page, which is how the
 * header chip's sheet and the wallet page share one implementation instead of carrying two. State is
 * per root, so a recharge started in one cannot leave the other stuck behind an aria-busy it set.
 *
 * It reuses AstroPay.loadCheckout and the one external URL the site loads, rather than carrying a
 * second copy of the Razorpay bootstrap. No user-facing string is composed here: every message is a
 * data attribute put there by the template, so the copy stays in pages.py and stays translated.
 */
(function () {
  "use strict";

  /* ONCE PER PAGE. base.html loads this file wherever the header chip renders, and the wallet page
     and the chat paywall load it for their own roots - so on those pages two tags fetch it. A second
     binding would post two top-ups for one click. */
  if (window.__astroWalletWired) return;
  window.__astroWalletWired = true;

  var roots = document.querySelectorAll("[data-wallet-topup]");
  if (!roots.length || !window.AstroPay) return;

  var POLL_MS = 2000;
  var POLL_TRIES = 12;   // ~24 seconds, which is far longer than the webhook has ever taken

  function readBalance() {
    return fetch("/api/payments/wallet", { headers: { "Accept": "application/json" } })
      .then(function (r) { return r.ok ? r.json() : null; })
      .catch(function () { return null; });
  }

  /* EVERY PLACE THE BALANCE IS SHOWN, because there can be two: the chip in the header is on the
     wallet page as well, and a recharge from either must not leave the other reading the old sum. */
  function showBalance(inr) {
    var text = "₹" + inr;
    var shown = document.querySelectorAll("[data-wallet-balance], #wallet-balance-amount");
    for (var i = 0; i < shown.length; i += 1) shown[i].textContent = text;
  }

  /* The toast, for the chip: its sheet can be closed before the webhook lands, and a message written
     into a panel nobody is looking at is not feedback. The wallet page keeps its inline line, which
     is what a customer reading that page is already watching. */
  function toast(message) {
    if (!message) return;
    var node = document.createElement("div");
    node.className = "wallet-toast";
    node.setAttribute("role", "status");
    node.textContent = message;
    document.body.appendChild(node);
    window.setTimeout(function () { node.classList.add("wallet-toast--out"); }, 3600);
    window.setTimeout(function () { if (node.parentNode) node.parentNode.removeChild(node); }, 4200);
  }

  function setUp(root) {
    var say = root.querySelector("[data-wallet-say]") || document.getElementById("wallet-say");
    var inChip = !!root.closest("[data-wallet-chip]");
    var busy = false;

    function tell(message) {
      if (say) say.textContent = message || "";
      if (inChip) toast(message);
    }

    function free() {
      busy = false;
      root.removeAttribute("aria-busy");
    }

    /* Poll until the balance is higher than it was. `was` is read BEFORE the payment, so a customer
       who already had money does not see "done" the moment the first response arrives. */
    function waitForCredit(was, tries) {
      return readBalance().then(function (data) {
        if (data && typeof data.balance_inr === "number" && data.balance_inr > was) {
          showBalance(data.balance_inr);
          fillRecent(data);
          tell(root.dataset.done || "");
          free();
          /* THE SITE-WIDE "THIS CUSTOMER NOW HAS CREDIT" EVENT, which app/static/js/chat.js
             documents at the top of its own file and already listens for: it reloads the chat and
             puts the input back in place of the paywall. The chip is on every page, so a recharge
             from the header has to reopen the chat too - and dispatching the EXISTING event is how,
             rather than a second mechanism beside it. */
          document.dispatchEvent(new CustomEvent("consultation:credited"));
          return true;
        }
        if (tries <= 0) { tell(root.dataset.slow || ""); free(); return false; }
        return new Promise(function (resolve) {
          window.setTimeout(function () { resolve(waitForCredit(was, tries - 1)); }, POLL_MS);
        });
      });
    }

    /* The last three movements, filled when the sheet OPENS. Three lines of somebody's purchase
       history do not belong in the HTML of every page they load, and the endpoint that has them
       already exists. The kind's word comes from the template's map, never from this file. */
    var recent = root.querySelector("[data-wallet-recent]");
    var kinds = {};
    try { kinds = JSON.parse(root.dataset.kinds || "{}"); } catch (err) { kinds = {}; }

    function fillRecent(data) {
      if (!recent || !data) return;
      var entries = (data.entries || []).slice(0, 3);
      recent.textContent = "";
      if (!entries.length) {
        var none = document.createElement("li");
        none.className = "wallet-sheet__none";
        none.textContent = root.dataset.empty || "";
        recent.appendChild(none);
        return;
      }
      var lang = document.documentElement.lang || "en";
      /* -u-nu-latn ON MARATHI, and the reason it is only there. `mr-IN` alone renders the digits in
       Devanagari - "१२ मार्च, १९९८" - beside a time this same line writes as "10:30", so one date read
       two ways in one sentence. The server has settled this everywhere else: order_page.py writes
       `{day} {month name in the language} {year}` with Latin digits, and a buyer confirming a birth
       date typed in Latin digits should be shown it back the same way. `hi-IN` already does this, so
       it is left alone rather than given a tag it does not need. */
      var locale = lang === "hi" ? "hi-IN" : (lang === "mr" ? "mr-IN-u-nu-latn" : "en-IN");
      entries.forEach(function (entry) {
        var row = document.createElement("li");
        var what = document.createElement("span");
        what.className = "wallet-sheet__what";
        what.textContent = kinds[entry.kind] || entry.kind || "";
        var when = document.createElement("span");
        when.className = "wallet-sheet__when";
        try {
          when.textContent = new Date(entry.at * 1000).toLocaleDateString(locale,
            { day: "numeric", month: "short" });
        } catch (err) { when.textContent = ""; }
        var sum = document.createElement("span");
        /* The SIGN is the information here: a debit and a credit of the same size must not read
           alike. Both classes exist so the colour is the stylesheet's decision, not this file's. */
        var up = entry.delta_paise > 0;
        sum.className = "wallet-sheet__sum " + (up ? "is-up" : "is-down");
        sum.textContent = (up ? "+₹" : "-₹") + Math.abs(entry.delta_inr);
        row.appendChild(what);
        row.appendChild(when);
        row.appendChild(sum);
        recent.appendChild(row);
      });
    }

    var chip = root.closest("[data-wallet-chip]");
    if (chip && recent) {
      /* On open, and only on open: the header is on every page, so asking on load would be one
         request per page view for a panel most visitors never unfold. */
      chip.addEventListener("toggle", function () {
        if (!chip.open) return;
        readBalance().then(function (data) {
          if (!data) return;
          if (typeof data.balance_inr === "number") showBalance(data.balance_inr);
          fillRecent(data);
        });
      });
    }

    function start(amount) {
      if (busy) return;
      busy = true;
      root.setAttribute("aria-busy", "true");
      tell(root.dataset.starting || "");
      var was = 0;

      readBalance().then(function (data) {
        was = (data && typeof data.balance_inr === "number") ? data.balance_inr : 0;
        return fetch("/api/payments/wallet/topup", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ amount_inr: amount })
        });
      }).then(function (response) {
        if (response.status === 401) { window.location.href = root.dataset.loginPath; return null; }
        if (!response.ok) {
          return response.json().catch(function () { return {}; }).then(function (body) {
            throw new Error((body && (body.detail || body.message)) || String(response.status));
          });
        }
        return response.json();
      }).then(function (order) {
        if (!order) return null;
        return window.AstroPay.loadCheckout().then(function () {
          var checkout = new window.Razorpay({
            key: order.key_id,
            amount: order.amount,
            currency: order.currency,
            order_id: order.order_id,
            name: order.merchant,
            description: order.description,
            handler: function () { tell(root.dataset.confirming || ""); waitForCredit(was, POLL_TRIES); },
            modal: {
              ondismiss: function () {
                free();
                tell(root.dataset.cancelled || "");
              }
            }
          });
          checkout.open();
        });
      }).catch(function () {
        free();
        tell(root.dataset.failed || "");
      });
    }

    if (chip) {
      /* CLOSING IT, both ways a panel is expected to close. The close button is the one that matters
         on a phone, where the sheet covers its own summary and neither that nor Esc is available. The
         click outside is what a dropdown does on a desktop; it listens on the document rather than
         the sheet, so it must ignore clicks INSIDE the chip or it would shut on its own buttons. */
      root.addEventListener("click", function (event) {
        if (event.target.closest("[data-wallet-close]")) chip.open = false;
      });
      document.addEventListener("click", function (event) {
        if (chip.open && !event.target.closest("[data-wallet-chip]")) chip.open = false;
      });
    }

    root.addEventListener("click", function (event) {
      var button = event.target.closest("[data-amount]");
      if (button && root.contains(button)) { start(Number(button.dataset.amount)); return; }
      if (!event.target.closest("[data-wallet-custom]")) return;
      /* THE CUSTOM AMOUNT IS CHECKED HERE AS WELL AS BY THE SERVER, which refuses anything outside
         the range anyway. This is so the refusal is a sentence under the field instead of a failed
         request - and the bounds come from the template, which got them from wallet.py, so a floor
         that moves does not leave a stale number in this file. */
      var field = root.querySelector("[data-wallet-custom-amount]");
      if (!field) return;
      var wanted = Number(field.value);
      var low = Number(root.dataset.min || 0);
      var high = Number(root.dataset.max || 0);
      if (!field.value || !isFinite(wanted) || Math.floor(wanted) !== wanted
          || wanted < low || wanted > high) {
        tell(root.dataset.badAmount || "");
        field.focus();
        return;
      }
      start(wanted);
    });
  }

  for (var i = 0; i < roots.length; i += 1) setUp(roots[i]);
})();
