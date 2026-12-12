"""Which remedy a month gets, chosen from a fixed library - never written by a model.

THE RULE FROM THE SPEC, in its own words: "REMEDY LIBRARY is fixed, reviewed text, never
AI-invented." So nothing here generates anything. This module SELECTS, and every piece it returns
already exists somewhere a human reviewed:

  * the beej mantra and its weekday come from `engine.gemstone.STONES`, which carries all nine
    grahas' mantras alongside the stone, metal and finger;
  * the stotra or chalisa is a slug into `app/mantra/texts.py`, where each text is sourced to
    Wikisource and carries a verification flag that this module checks before offering it;
  * the deity per graha and the one-line puja are the tables below - fixed strings, reviewed, and
    the only new text in this file.

WHAT THE MODEL IS ALLOWED TO DO with the result is place it and introduce it in the month's language.
It is never handed a blank and asked for a remedy, because a model asked for a mantra will produce
something that scans like one, and a wrong mantra in a paid report is worse than no mantra.

THE PRIORITY IS DELIBERATE. Sade sati and dhaiya outrank the dasha lord, because somebody living
through Saturn's passage is being told about it all year and expects the Shani remedies the spec
names. Below that the antardasha lord is used rather than the mahadasha lord: the mahadasha can run
sixteen years, so using it would hand a buyer the same upay in all twelve months.
"""

from __future__ import annotations

from app.engine.gemstone import STONES
from app.mantra import texts as mantra_texts

#: graha -> (deity, a one-line simple puja). Traditional assignments, written out as fixed text.
#: Hanuman appears for Mars and Saturn both: for Mars as the deity of that graha, and for Saturn
#: because Hanuman worship is the remedy tradition gives for Shani, which is what the spec asks for.
GRAHA_DEITY = {
    "Sun":     ("Surya", "offer water to the rising sun on Sunday morning, facing east"),
    "Moon":    ("Shiva", "offer water on a Shiva lingam on Monday"),
    "Mars":    ("Hanuman", "light a lamp before Hanuman on Tuesday"),
    "Mercury": ("Ganesha", "offer durva grass to Ganesha on Wednesday"),
    "Jupiter": ("Brihaspati", "offer a yellow cloth or chana dal on Thursday"),
    "Venus":   ("Lakshmi", "light a ghee lamp before Lakshmi on Friday"),
    "Saturn":  ("Shani", "light a sesame-oil lamp on Saturday and give food in charity"),
    "Rahu":    ("Durga", "offer a lamp to Durga on Saturday"),
    "Ketu":    ("Ganesha", "offer a lamp to Ganesha and feed a dog"),
}

#: The Shani set, named in the spec text for text. These are offered together whenever Saturn is the
#: reason for the month's remedy - sade sati, dhaiya, or a Saturn dasha.
SHANI_MANTRAS = (
    "ॐ शं शनैश्चराय नमः",   # Om Sham Shanaishcharaya Namah - the standard Shani japa mantra
)
SHANI_TEXT_SLUGS = ("hanuman-chalisa", "shani-chalisa")

#: Per-graha stotra or chalisa where our reviewed library has one. A graha absent from here simply
#: gets its beej mantra and its puja; nothing is substituted and nothing is invented.
GRAHA_TEXT_SLUGS = {
    "Mars": ("hanuman-chalisa",),
    "Saturn": SHANI_TEXT_SLUGS,
    "Rahu": ("durga-chalisa",),
    "Ketu": ("ganesh-chalisa",),
    "Mercury": ("ganesh-chalisa",),
    "Moon": ("shiv-chalisa",),
}


def _verified(slugs) -> list[str]:
    """Only texts our own library has and has marked verified. An unverified or missing slug is
    dropped in silence rather than offered, because the alternative is a report linking to a page
    that does not exist or to a text nobody checked."""
    out = []
    for slug in slugs:
        text = mantra_texts.BY_SLUG.get(slug)
        if text is not None and mantra_texts.is_verified(text):
            out.append(slug)
    return out



def _lord_key(period: dict | None) -> str | None:
    """The graha of a dasha period. It sits at period["lord"]["key"] - two levels down, not one.

    Reading `period["lord"]` yields a DICT, which is truthy, so a wrong read of this does not fail
    loudly: it passes a dict along as if it were a graha name. Reading `period["key"]` yields nothing,
    which reads as "no dasha is running". Both are wrong in a way that only shows on a month that
    reaches this code, and for a chart in sade sati that can be the seventh month of the year.
    """
    return ((period or {}).get("lord") or {}).get("key")

def upay_for(graha: str, *, saturn_reason: str | None = None) -> dict:
    """The fixed remedy block for one graha. `saturn_reason` ("sade_sati"/"dhaiya") adds the Shani set."""
    if graha not in GRAHA_DEITY:
        raise ValueError(f"unknown graha {graha!r}; expected one of {sorted(GRAHA_DEITY)}")
    deity, puja = GRAHA_DEITY[graha]
    stone = STONES[graha]
    mantras = [stone["mantra"]]
    slugs = GRAHA_TEXT_SLUGS.get(graha, ())
    if saturn_reason or graha == "Saturn":
        mantras.extend(SHANI_MANTRAS)
        slugs = SHANI_TEXT_SLUGS
    return {
        "because": saturn_reason or "dasha",
        "graha": graha,
        "deity": deity,
        "weekday": stone["day"],
        "mantras": mantras,
        "texts": _verified(slugs),
        "puja": puja,
        # So the writer cannot mistake this for a prompt to improvise on.
        "fixed_text": True,
    }


def monthly_upay(month: dict) -> dict:
    """The remedy for one month, from `year_months.month_facts`.

    TWO PARTS, because one would be either wrong or useless. The `primary` remedy comes from the
    significant period - sade sati or dhaiya if either is running, otherwise the antardasha lord -
    and it is deliberately STABLE: somebody in Saturn's passage should be told the same thing every
    month, and a remedy that changed monthly for the sake of variety would be advice we did not mean.

    But stable alone is thin. For the test chart the antardasha runs from November 2026 to December
    2027, so five consecutive months came out identical before this split. `also` carries the
    pratyantardasha lord's remedy, which moved through six grahas across 2027 - that is the part of
    the dasha that genuinely belongs to the month. It is omitted when it would repeat the primary.
    """
    if month.get("sade_sati", {}).get("active"):
        primary = upay_for("Saturn", saturn_reason="sade_sati")
    elif month.get("dhaiya", {}).get("active"):
        primary = upay_for("Saturn", saturn_reason="dhaiya")
    else:
        dasha = month.get("dasha") or {}
        lord = _lord_key(dasha.get("antardasha")) or _lord_key(dasha.get("mahadasha"))
        if not lord:
            raise ValueError(
                "month has neither a Saturn condition nor a running dasha to draw a remedy from")
        primary = upay_for(lord)

    out = {"primary": primary}
    minor = _lord_key((month.get("dasha") or {}).get("pratyantardasha"))
    if minor and minor != primary["graha"]:
        out["also"] = upay_for(minor)
    return out


__all__ = ["GRAHA_DEITY", "GRAHA_TEXT_SLUGS", "SHANI_MANTRAS", "SHANI_TEXT_SLUGS",
           "monthly_upay", "upay_for"]
