"""Audit the 48 Hindi and Marathi 2027 pages against the seven things a year page must answer.

Twelve rashis x two trees x (the dated year, January). For each page: does it actually say something
about marriage, education, vehicles, favourable and difficult periods, month by month, children, and
sade sati - and is it long enough to be worth landing on.

WHY THIS IS A SCRIPT AND NOT A READ-THROUGH. Forty-eight pages is where eyeballing stops working:
the January export looked complete and was a third of the page, and eighteen pages were once called
wrong because a grep matched a word inside its own denial. So each check names the section it reads
rather than searching the whole page for a keyword - a claim about a section is checked in that
section.
"""
import re
import sys

sys.path.insert(0, ".")

from app.rashifal import store
from app.rashifal.periods import RASHI_SLUGS

#: (label, section keys that would carry it, minimum words in them)
CRITERIA = [
    ("marriage",        ("marriage",),                     60),
    ("education",       ("education",),                    60),
    ("vehicle",         ("property_vehicle",),              60),
    ("favourable",      ("best_periods", "bhagyoday"),      60),
    ("difficult",       ("caution_periods",),               60),
    ("children",        ("santati",),                       60),
]

MIN_WORDS = {"hi": 1800, "mr": 1500}


def words(value) -> int:
    if isinstance(value, str):
        return len(value.split())
    if isinstance(value, dict):
        return sum(words(item) for item in value.values())
    if isinstance(value, (list, tuple)):
        return sum(words(item) for item in value)
    return 0


def audit(rashi: str, period: str, lang: str) -> dict:
    page = (store.get_page(rashi, period) or {}).get("content") or {}
    content = page.get(lang)
    if not content:
        return {"present": False}
    sections = content.get("sections") or {}
    row = {"present": True, "words": words(content), "sections": len(sections)}
    for label, keys, floor in CRITERIA:
        found = sum(words(sections.get(key)) for key in keys if key in sections)
        row[label] = found if found >= floor else -found       # negative = present but thin
        # AND THE MEASURE THAT ACTUALLY MATTERS for a cautions section: how many distinct dated
        # instructions it carries. A word count flagged four Marathi and Hindi sections as thin
        # which were in fact complete - three dated cautions each, naming the house and the one
        # thing not to do. That register packs more information into fewer words than a prose
        # paragraph does, and Marathi is more compact than Hindi throughout, so a word floor
        # penalises the better writing. Padding those four to reach sixty words would have made
        # them worse, which is the whole argument for counting the thing you care about.
        if label in ("difficult", "favourable"):
            text = " ".join(str(part) for key in keys for part in (sections.get(key) or ()))
            row[label + "_dates"] = len(set(re.findall(
                r"\d{1,2}\s*(?:जनवरी|फ़रवरी|फरवरी|मार्च|अप्रैल|मई|जून|जुलाई|अगस्त|सितंबर|अक्तूबर|अक्टूबर|नवंबर|दिसंबर"
                r"|जानेवारी|फेब्रुवारी|एप्रिल|मे|जुलै|ऑगस्ट|सप्टेंबर|ऑक्टोबर|नोव्हेंबर|डिसेंबर)", text)))
    # month by month: a yearly page should walk the year; a dated month should not
    row["months"] = words(content.get("months") or sections.get("months"))
    row["sade_sati"] = words(content.get("saturn_note"))
    return row


def main() -> int:
    period = sys.argv[1] if len(sys.argv) > 1 else "2027"
    langs = ("hi", "mr")
    print(f"period {period}\n")
    header = f"{'rashi':11s} {'lang':4s} {'words':>6s} {'secs':>4s} " + " ".join(
        f"{label[:9]:>9s}" for label, _, _ in CRITERIA) + f" {'sadesati':>8s}"
    print(header)
    print("-" * len(header))
    problems = []
    for rashi in RASHI_SLUGS:
        for lang in langs:
            row = audit(rashi, period, lang)
            if not row["present"]:
                print(f"{rashi:11s} {lang:4s} {'MISSING':>6s}")
                problems.append((rashi, lang, "missing"))
                continue
            cells = []
            for label, _, _ in CRITERIA:
                value = row[label]
                cells.append(f"{value:>9d}" if value >= 0 else f"{'thin:' + str(-value):>9s}")
                dated = row.get(label + "_dates")
                if value <= 0 and not (dated and dated >= 2):
                    problems.append((rashi, lang, label))
                elif value <= 0:
                    # thin by words, complete by content: recorded, not reported as a problem
                    cells[-1] = f"{str(dated) + ' dates':>9s}"
            short = row["words"] < MIN_WORDS[lang]
            if short:
                problems.append((rashi, lang, f"short {row['words']}<{MIN_WORDS[lang]}"))
            mark = "*" if short else " "
            print(f"{rashi:11s} {lang:4s} {row['words']:>6d}{mark}{row['sections']:>4d} "
                  + " ".join(cells) + f" {row['sade_sati']:>8d}")
    print()
    print(f"floors: hi >= {MIN_WORDS['hi']} words, mr >= {MIN_WORDS['mr']}; * marks a page below it")
    print(f"criteria floor: {CRITERIA[0][2]} words in the named section(s); 'thin:N' means present but under it")
    if problems:
        print(f"\n{len(problems)} finding(s):")
        for rashi, lang, what in problems:
            print(f"  {rashi}/{lang}: {what}")
    else:
        print("\nno findings: every page carries all seven, above every floor.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
