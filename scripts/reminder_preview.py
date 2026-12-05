#!/usr/bin/env python3
"""Print the reminder that WOULD be sent, for every order currently eligible. Sends nothing.

    cd /srv/astrology && .venv/bin/python scripts/reminder_preview.py

WHY THIS EXISTS SEPARATELY FROM delivery_report.py. That script answers "who has not downloaded
their report", which is a list. The proprietor asked to see the exact text that would reach a
customer before anything goes out, and reading the composer's source is not the same as seeing what
it produces for a real order - the link, the product name and the subject all come from the row.

READ-ONLY BY CONSTRUCTION. It opens the database for reading, asks download_state() the same
question the job asks, and composes the mail in memory. There is no --send flag to add by mistake:
nothing here can post a message. The job that sends is delivery-reminder.timer, which ships
disabled.

THE ADDRESS IS MASKED HERE, not by whoever pastes the output somewhere. Deciding whether to send
needs the domain and two characters, never the whole address, and output that has to be sanitised
by hand eventually will not be.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import db                                     # noqa: E402
from app.payments import delivery                      # noqa: E402
from app.payments.order_email import compose_reminder   # noqa: E402


def masked(address: str) -> str:
    """"someone@example.com" -> "so***@example.com"."""
    name, _, host = (address or "").partition("@")
    return f"{name[:2]}***@{host}" if name and host else "(none)"


def main() -> int:
    started = delivery.tracking_started()
    with db.transaction(write=False) as conn:
        rows = conn.execute(
            "SELECT * FROM orders WHERE status = 'paid' AND COALESCE(internal, 0) = 0").fetchall()

    now = time.time()
    eligible = []
    for row in rows:
        order = dict(row)
        state, _at = delivery.download_state(order, started=started)
        if delivery.should_remind(order, now=now, state=state):
            eligible.append(order)

    print(f"{len(rows)} paid order(s); {len(eligible)} currently eligible for the one reminder.\n")
    for order in eligible:
        to, subject, body = compose_reminder(order)
        print(f"order    : {order['id']}")
        print(f"to       : {masked(to)}")
        print(f"paid     : {order.get('paid_at')}")
        print(f"subject  : {subject}")
        print("body     :")
        for line in (body or "").splitlines():
            print(f"  | {line}")
        print()
    print("Nothing was sent. The job that sends is delivery-reminder.timer, and it is not enabled.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
