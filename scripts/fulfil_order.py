"""Admin: finish (or inspect) paid orders. A paid order is never lost - this is the manual retry path.

    .venv/bin/python scripts/fulfil_order.py --list                 # paid orders that are not delivered yet
    .venv/bin/python scripts/fulfil_order.py ORDER                  # show one order (our id, order_... id, or token)
    .venv/bin/python scripts/fulfil_order.py ORDER --run            # deliver it now, in this process (report: 1-3 min)
    .venv/bin/python scripts/fulfil_order.py ORDER --reconcile      # order still "created"/"failed" here? ask Razorpay
                                                                    # whether a payment was captured; if so mark paid + deliver

`--run` ignores the automatic retry schedule and a stale job lease. `--reconcile` needs the Razorpay keys and
trusts only Razorpay's API answer (captured payment, same amount and currency). Refunds are done by hand in the
Razorpay dashboard; this script never moves money. Exit code: 0 delivered / nothing to do, 1 not delivered, 2 usage.
"""

import argparse
import datetime as dt
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.ai import config as _config  # noqa: E402,F401  (loads .env)
from app.payments import first_sale, razorpay, service, store  # noqa: E402


def _supply_numerology_inputs(order: dict, born: str, name: str | None) -> dict | None:
    """Write a name and date of birth onto a numerology order that was created without them.

    WHY THIS EXISTS. Until 6 November 2026 a numerology order stored only `subject` - a one-way
    digest of the numbers - so after payment there was nothing to rebuild the report from and every
    retry failed the same way. The fix stores the inputs; this is the repair for the orders placed
    before it, and there is no way to recover the date from the order itself.

    IT WILL NOT GUESS. The digest on the order is what the customer's report id was computed from,
    so the name and date given here must reproduce it exactly. If they do not, this refuses - a
    wrong date would deliver a stranger's reading under their paid order, which is worse than the
    order still being undelivered.
    """
    from app.ai.report import facts_digest
    from app.numerology import core

    if order["product"] != "numerology-report":
        print(f"--born is only for numerology-report orders; this is {order['product']}")
        return None
    try:
        day = dt.date.fromisoformat(born)
    except ValueError:
        print(f"--born must be YYYY-MM-DD, not {born!r}")
        return None

    stored_name = name if name is not None else (order.get("names") or {}).get("self", "")
    request = dict(order.get("request") or {})
    expected = request.get("subject")
    digest = facts_digest(core.for_chat(day, stored_name or ""))
    if expected and digest != expected:
        print(f"REFUSED: {stored_name!r} born {born} does not produce the numbers this order was sold.\n"
              f"    The order's own digest is {expected}; these inputs give {digest}.\n"
              f"    Check the date (and the name's spelling - it is part of the numbers).")
        return None

    request["numerology"] = {"name": (stored_name or "").strip()[:60], "born": day.isoformat()}
    store.set_request(order["id"], request)
    print(f"    recorded name + date of birth on {order['id']} (digest matches the purchase)")
    return store.get_order(order["id"])


def _when(ts) -> str:
    return dt.datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M") if ts else "-"


def _line(order: dict) -> str:
    target = order["report_id"] or order["session_id"] or ""
    return (f"{order['id']}  {order['razorpay_order_id']}  {order['product']:<20} Rs {order['amount_paise'] / 100:g}  "
            f"status={order['status']:<8} fulfilment={order['fulfilment']:<10} attempts={order['attempts']}  "
            f"paid={_when(order['paid_at'])} via={order['paid_via'] or '-'}  {target}" + (f"\n    last error: {order['error']}" if order["error"] else ""))


def _correct_chart_birth(order: dict, date_text: str | None, time_text: str | None,
                         city_text: str | None) -> dict | None:
    """Replace a chart order's birth details with corrected ones, then let it be re-run.

    THROUGH order_fix.apply_correction, which is what the customer's own page calls. A second
    implementation here would be a second opinion about what a corrected order looks like - and that
    function does three things each easy to forget: it re-pins `report_id` (without which fulfilment
    refuses the new chart as "differs from the purchased" and writes the order off), it reopens the
    queue, and it logs that a correction happened WITHOUT logging the dates.

    The place is resolved by app.api.BirthDetails, so a city this system does not know is refused here
    rather than written into an order - the same gate the buying form goes through.
    """
    from app.api import BirthDetails
    from app.payments import order_fix

    stored = order_fix.stored_birth(order)
    if not stored:
        print(f"{order['id']} has no birth details to correct (product {order['product']})")
        return None
    refusal = order_fix.why_not(order)
    if refusal:
        # The SAME refusals the customer's page gives - already refunded, already delivered, not paid -
        # so the two routes cannot disagree about whether a correction is allowed.
        print(f"REFUSED: {refusal}")
        return None

    fields = {"date": date_text or stored.get("date"), "time": time_text or stored.get("time"),
              "city": city_text or stored.get("city")}
    if not fields.get("city"):
        # An order stored with lat/lon and no city name: correcting it by name would move the place.
        fields.pop("city", None)
        fields.update(lat=stored.get("lat"), lon=stored.get("lon"), timezone=stored.get("timezone"))
    try:
        birth = BirthDetails(**fields)
    except Exception as problem:            # noqa: BLE001 - pydantic's message is the useful one
        print(f"REFUSED: {problem}")
        return None

    moved = sorted(key for key in ("date", "time", "city")
                   if str(stored.get(key) or "") != str(fields.get(key) or stored.get(key) or ""))
    order_fix.apply_correction(order, birth)
    # WHICH FIELDS MOVED, NEVER THEIR VALUES. This prints to a terminal that may be in a scrollback,
    # a tmux log or a screen recording, and the values are the customer's.
    print(f"corrected {order['id']}: {', '.join(moved) or 'nothing'} changed; "
          f"report id re-pinned and the order re-queued")
    return store.get_order(order["id"])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Finish or inspect paid orders.")
    parser.add_argument("order", nargs="?", help="our order id (ord_...), Razorpay order id (order_...) or access token")
    parser.add_argument("--list", action="store_true", help="list paid orders that are not delivered")
    parser.add_argument("--run", action="store_true", help="deliver now (synchronously)")
    parser.add_argument("--reconcile", action="store_true", help="check Razorpay for a captured payment first")
    parser.add_argument("--born", help="numerology orders placed before 6 Nov 2026 only: the buyer's date of "
                                       "birth (YYYY-MM-DD), which those orders did not store")
    parser.add_argument("--name", help="with --born: the buyer's name, if the order did not keep it either")
    # (32c): CORRECT A CHART ORDER'S BIRTH DETAILS FROM THE COMMAND LINE.
    #
    # The customer can do this themselves on their order page (app/payments/order_fix.py), and that
    # is the route to prefer - it needs no server access and nobody reading a birth time out of an
    # e-mail. This exists for the case the decision described: the customer replies with the right
    # details and somebody has to put them in.
    #
    # PASSED AS ARGUMENTS, never read from a file, because the decision said so and the reason is
    # good: a file of a customer's birth details is a file that gets committed, backed up, or left in
    # a home directory. These live in one shell invocation and in the row they correct.
    parser.add_argument("--birth-date", help="corrected date of birth, YYYY-MM-DD (chart orders)")
    parser.add_argument("--birth-time", help="corrected time of birth, HH:MM (chart orders)")
    parser.add_argument("--birth-city", help="corrected place - a name GET /api/cities knows")
    args = parser.parse_args(argv)

    if args.list:
        print(first_sale.summary())  # has the real first sale happened? (Swiss Ephemeris licence clock)
        orders = store.unfinished_paid_orders()
        print("\n".join(_line(order) for order in orders) or "no paid order is waiting for delivery")
        return 0
    if not args.order:
        parser.print_usage()
        return 2
    order = store.find(args.order)
    if order is None:
        print(f"no such order: {args.order}")
        return 2

    if args.reconcile and order["status"] != "paid":
        payments = razorpay.order_payments(order["razorpay_order_id"])
        captured = [p for p in payments if p.get("status") == "captured" and p.get("amount") == order["amount_paise"]
                    and p.get("currency") == order["currency"]]
        print(f"Razorpay reports {len(payments)} payment attempt(s), {len(captured)} captured for the right amount")
        if captured:
            store.mark_paid(order["razorpay_order_id"], captured[0]["id"], "reconcile")
            order = store.get_order(order["id"])
            first_sale.note_paid(order)  # a sale found by reconciliation still starts the licence week

    if args.born:
        order = _supply_numerology_inputs(order, args.born, args.name)
        if order is None:
            return 2

    if args.birth_date or args.birth_time or args.birth_city:
        order = _correct_chart_birth(order, args.birth_date, args.birth_time, args.birth_city)
        if order is None:
            return 2

    if (args.run or args.reconcile) and order["status"] == "paid":
        service.fulfil(order, sync=True, force=True)
        order = store.get_order(order["id"])
    print(_line(order))
    if order["status"] == "paid":
        print(f"    customer page: /order/{order['token']}")
    if order["status"] != "paid":
        if args.run or args.reconcile:
            print("    NOT PAID - nothing was delivered")
            return 1
        return 0
    return 0 if order["fulfilment"] == "ready" else 1


if __name__ == "__main__":
    sys.exit(main())
