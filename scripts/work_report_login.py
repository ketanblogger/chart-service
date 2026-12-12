#!/usr/bin/env python
"""Mint ONE single-use link to /admin/work-report and print it once.

    sudo -u astro .venv/bin/python scripts/work_report_login.py

The link is valid for thirty minutes and dies the moment it is used; opening it sets a cookie that
lasts thirty days, so this is run once per browser, not once per visit.

NOTHING STORES THE LINK. The database keeps only a sha256 of the token, for the same reason a
password is never stored as itself: a copy of the database must not hand anybody a way in. The token
exists in this process's memory and in the terminal that printed it - so do not paste it into a
report, a commit, a ticket or a chat, and do not run this with its output piped into a log.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.admin import work_report  # noqa: E402
from app.web import site  # noqa: E402


def main() -> int:
    base = site.base_url().rstrip("/")
    token = work_report.mint_login_token()
    print(f"{base}/admin/work-report/login?t={token}")
    print()
    print(f"  single use, valid {work_report.LOGIN_LINK_TTL // 60} minutes, then sets a "
          f"{work_report.COOKIE_MAX_AGE // 86400}-day cookie for this browser only.")
    print("  do not paste this line anywhere it would be stored.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
