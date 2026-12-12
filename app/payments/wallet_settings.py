"""The wallet's commercial levers, in a table rather than in the code or the environment.

WHY A TABLE, like app/payments/offers.py and unlike every other setting here. Most settings in this
project are environment variables read at call time, which is right for a model name or a rate limit:
they change when the code's needs change. The thank-you credit is not that. It is a decision about
money that the proprietor makes and re-makes - switch it on, change the amount, change which products
earn it - and an environment variable means a candidate, a publish and a deploy for each of those.
The offers table exists for exactly this reason and this follows it.

THE ELIGIBLE PRODUCTS ARE A LIST, NOT A PRICE THRESHOLD. My first version of this used a minimum
order value of Rs 299, reasoning that a flat Rs 50 credit is nearly the whole margin on the Rs 99
report. That was a guess at the intent dressed up as arithmetic: it would also have quietly made any
future Rs 349 product eligible without anybody deciding so. The decision of 5 December is explicit -
the credit applies to the Rs 999 Jeevanpath report and never to the Rs 99, Rs 199 or Rs 299 ones - and
a list says that, where a threshold only implies it.

BOTH GUARDS HAVE TO PASS: the switch is off by default AND no product is eligible by default. Either
one alone would turn the credit on the moment somebody changed the other, and these two defaults have
different reasons - the switch is "we have not launched this yet", the empty list is "nobody has said
which products earn it".
"""

from __future__ import annotations

import time

from app import db

#: Keys. Anything not here is refused, so a typo on the admin form cannot write a setting that is
#: never read back - which would look like a change that silently did nothing.
BONUS_ENABLED = "bonus_enabled"
BONUS_PAISE = "bonus_paise"
BONUS_PRODUCTS = "bonus_products"

DEFAULTS: dict[str, str] = {
    BONUS_ENABLED: "0",
    BONUS_PAISE: "5000",     # Rs 50, as decided - the amount, not the decision to pay it
    BONUS_PRODUCTS: "",      # nothing is eligible until somebody names it
}

db.register_schema("wallet_settings", """
CREATE TABLE IF NOT EXISTS wallet_settings (
    key        TEXT PRIMARY KEY,
    value      TEXT NOT NULL,
    updated_at REAL NOT NULL
);
""")


class UnknownSetting(KeyError):
    pass


def get(key: str) -> str:
    if key not in DEFAULTS:
        raise UnknownSetting(key)
    with db.transaction(write=False) as conn:
        row = conn.execute("SELECT value FROM wallet_settings WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else DEFAULTS[key]


def set(key: str, value: str) -> None:        # noqa: A001 - the obvious name for the obvious thing
    if key not in DEFAULTS:
        raise UnknownSetting(key)
    with db.transaction() as conn:
        conn.execute("INSERT INTO wallet_settings (key, value, updated_at) VALUES (?, ?, ?) "
                     "ON CONFLICT(key) DO UPDATE SET value = excluded.value, "
                     "updated_at = excluded.updated_at", (key, str(value).strip(), time.time()))


def all_settings() -> dict[str, str]:
    """Every key with its effective value, defaults included, for the admin page."""
    return {key: get(key) for key in DEFAULTS}


def bonus_enabled() -> bool:
    return get(BONUS_ENABLED).strip() in ("1", "true", "yes", "on")


def bonus_paise() -> int:
    try:
        return max(0, int(float(get(BONUS_PAISE))))
    except ValueError:
        return int(DEFAULTS[BONUS_PAISE])


def bonus_products() -> frozenset[str]:
    return frozenset(p.strip() for p in get(BONUS_PRODUCTS).split(",") if p.strip())


def bonus_applies_to(product: str) -> bool:
    """Both guards. An empty list means nothing is eligible, never everything."""
    return bool(product) and bonus_enabled() and product in bonus_products()


__all__ = ["BONUS_ENABLED", "BONUS_PAISE", "BONUS_PRODUCTS", "DEFAULTS", "UnknownSetting",
           "all_settings", "bonus_applies_to", "bonus_enabled", "bonus_paise", "bonus_products",
           "get", "set"]
