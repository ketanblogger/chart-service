"""The four paid report products: which sections each has and what the writer is asked to cover.

Slugs match app/web/pages.py. `kind` is the request shape: "single" = one person's birth details,
"pair" = boy + girl (same bodies as POST /api/chart and POST /api/matching).
"""

from dataclasses import dataclass

LANGUAGES = {"en": "English", "hi": "Hindi", "mr": "Marathi"}


@dataclass(frozen=True)
class Product:
    slug: str
    kind: str  # "single" | "pair" | "numerology"
    name: str
    sections: tuple[tuple[str, str], ...]  # (section id, brief for the writer); empty when `book`
    min_remedies: int = 4
    book: bool = False  # True = written part by part (app/ai/book.py), not as a flat section list
    tier: str = "detailed"  # book products only: "detailed" (Parts A-H) or "simple" (a subset)
    #: THE CALENDAR YEAR THIS REPORT IS ABOUT, or None for the products that are about a life rather
    #: than a year. When set, app/ai/report.py casts the chart and the timeline as of 1 January of
    #: that year instead of the purchase date - see the long argument there. The year is part of the
    #: slug for the same reason: a 2028 edition is a different product, and an order placed in 2027
    #: has to keep resolving to the thing that was actually sold.
    year: int | None = None
    #: The section that must carry ONE SUBSECTION PER WINDOW in `year.windows`. Declared rather than
    #: matched out of the brief, because the brief is prose for a model and this is a rule for a
    #: validator. A REAL generation wrote 9 subsections for a chart with 11 windows: the brief said
    #: "ALL of them and only them", the model did not comply, and nothing checked - so two months of
    #: the year the customer paid for were simply absent, with no error anywhere. The tests asserted
    #: that the windows TILE THE YEAR, which is a claim about the DATA; this is the claim about the
    #: PRODUCT, which is the one the buyer actually holds.
    windows_section: str | None = None
    #: THIS PRODUCT WRITES ITS OWN PARTS, so the PDF must not fill in the Kundali book's eight.
    #: app/pdf/book.py prints the engine's data for any of PART_IDS the model did not write, which is
    #: right for a kundali - a part the model skipped still has a chart to show. A year-ahead report
    #: writes "annual" and "months", matches none of the eight, and inherits every flagship part the
    #: engine has data for: a gemstone-and-dosha part it does not sell and an empty life timeline.
    #:
    #: DECLARED HERE, ON THE PRODUCT, and not as a name in a set inside the PDF layer. That set held
    #: "varsh-darpan" while every real order carries the slug "varsh-darpan-2027", so it matched
    #: nothing a customer could buy and the parts were injected anyway. The test that proved the fix
    #: passed because it built its report with the short name by hand. A 2028 edition would have
    #: repeated it. Asking the product removes the second place to remember.
    own_parts: bool = False
    #: THE MODULE THAT WRITES THIS PRODUCT, when the flat section list in `sections` is not how it is
    #: written. None means app/ai/report.py's generic path, which is every product but one.
    #:
    #: "varsh_darpan" routes to app/ai/varsh_darpan_report.py: one call per chapter, because asked for
    #: two Sonnet writes the first and abandons the second; a judge that refuses an empty chapter, a
    #: month naming the wrong month, and a chapter whose dates are not in the facts; and a smaller
    #: schema, because the flagship's compiled grammar already sits at the API's size limit.
    #:
    #: Named here rather than decided in report.py, so the product says how it is written in the same
    #: place it says what it costs and what it contains. `book` is the older, narrower version of this
    #: same idea and is left alone: it selects the flagship's part-by-part writer and nothing else.
    writer: str | None = None


KUNDALI = Product(
    slug="kundali-report",
    kind="single",
    name="Detailed Janam Kundali Report",
    # The flagship Detailed book. Its structure is Parts A-H in app/ai/book.py, built per chart from
    # the engine's facts and written one part at a time (app/ai/book_report.py), so there is no fixed
    # section list here.
    sections=(),
    min_remedies=5,
    book=True,
    tier="detailed",
)

KUNDALI_SIMPLE = Product(
    slug="kundali-report-simple",
    kind="single",
    name="Janam Kundali Report",
    # The cheaper tier. NOT a truncated book - its own product, and deliberately a different promise:
    # who you are, where you stand now, and what the near term asks for. What it does not have is the
    # twenty-year dated timeline, the six life-area deep dives and the year table, which is what the
    # Detailed tier sells and the honest reason to upgrade.
    #
    # Every correctness guarantee is shared, not relaxed: the same engine facts, the same validator
    # with window and near-horizon scoping, the same safety screens, the same "the model never writes
    # a date" rule, and the same historical-defects regression. A wrong cheap report is worse than
    # no cheap report.
    #
    # COSTING: standalone. It reads a byte-identical cached prefix to the Detailed book, but the cache
    # has a 5-minute TTL and almost nobody buys both tiers for one chart inside it - so this tier pays
    # its own cache write plus its three calls, every time. Never quote it as a marginal add-on.
    sections=(),
    min_remedies=3,
    book=True,
    tier="simple",
)

MATCHING = Product(
    slug="matching-report",
    kind="pair",
    name="Kundali Matching Report",
    sections=(
        ("overview", "The ashtakoota result: matching.total out of matching.max_total and what that score band "
                     "means. State clearly that guna milan is one traditional input, not a verdict on the couple."),
        ("koota_analysis", "One subsection per koota, in the order given in matching.kootas, with the koota "
                           "name as heading. State the score out of the maximum exactly as given and explain "
                           "what it says about this couple in daily life."),
        ("strengths", "Where this couple fits naturally, from the high-scoring kootas and from both Moon signs "
                      "and nakshatras."),
        ("growth_areas", "The low-scoring kootas and matching.doshas (nadi, bhakoot), including whether a "
                         "cancellation applies. Frame each as something to understand and work on together, "
                         "with one practical suggestion each."),
        ("mangal_dosha", "Mangal dosha for both charts from matching.mangal_dosha: who has it, the mitigating "
                         "factors, and whether it is mutually balanced (compatible)."),
        ("guidance", "Practical guidance for the couple and their families: communication, shared decisions, "
                     "and what to talk through before marriage. Never tell them to marry or not to marry."),
    ),
)

MANGAL = Product(
    slug="mangal-dosha-remedy",
    kind="single",
    name="Mangal Dosha Remedy Guide",
    sections=(
        ("status", "Mangal dosha status from chart.mangal_dosha: present or not, intensity, and Mars's house "
                   "counted from lagna, Moon and Venus exactly as given."),
        ("meaning", "What Mars in that position means for this person: energy, drive, temper, directness. "
                    "Include the constructive side of a strong Mars."),
        ("mitigating_factors", "The classical mitigating factors in chart.mangal_dosha.mitigating_factors: which "
                               "apply to this chart and which do not, in plain language. They soften a dosha "
                               "that is present; they do not remove it."),
        ("marriage", "What it means for marriage and partnership, including the traditional view on matching "
                     "with a partner who also has the dosha. Reassuring and practical."),
        ("myths_and_facts", "Common fears about Mangal dosha versus what the tradition actually says. "
                            "Dispel the frightening folklore."),
        ("daily_practice", "A simple weekly routine for channelling Mars energy well: exercise, discipline, "
                           "patience in arguments."),
    ),
)

SADE_SATI = Product(
    slug="sade-sati-guide",
    kind="single",
    name="Sade Sati Guide",
    sections=(
        ("status", "Sade-sati status from chart.sade_sati: active or not, current phase, Saturn's sign and its "
                   "house from the Moon, and whether the cycle given is the current or the next one."),
        ("timeline", "The cycle timeline. One subsection per entry of chart.sade_sati.cycle.periods, in order, "
                     "headed by the phase name and its exact dates, with what that stretch asks of the person."),
        ("work_and_money", "What Saturn's passage means for work, responsibility and finances for this Moon "
                           "sign, and how to plan for it sensibly."),
        ("mind_and_relationships", "Its effect on mood, patience and family ties, and how to stay steady."),
        ("myths_and_facts", "Common fears about sade-sati versus the traditional view of Saturn as a teacher "
                            "who rewards effort. Mention that many people do their most solid work in it."),
        ("daily_practice", "A simple routine for the period: discipline, service, rest, saving."),
    ),
)

NUMEROLOGY = Product(
    slug="numerology-report",
    # ITS OWN KIND, because it needs its own request shape. Every other single-person product is a
    # chart and needs a birth time and a place to cast one. Numerology needs a name and a date, and
    # asking somebody for the hour of their birth to add up digits is asking for something we will
    # not use - which costs the order and tells the reader we do not know what we are doing.
    kind="numerology",
    name="Numerology Report",
    # SIX SECTIONS, like the other written guides beside it. Not a book: a numerology reading has a
    # fixed shape and does not need eight parts built per person.
    #
    # THE SPELLING SECTION IS THE ONE PEOPLE PAY FOR, and it is also the one that could most easily
    # become "change your name or else". The brief says what it may and may not be: alternatives
    # OFFERED with their numbers shown, and a plain statement that the name somebody has is not a
    # problem to be fixed. The writer prompt and app/blog/safety.py both refuse the other version.
    sections=(
        ("your_numbers",
         "The reader's mulank, bhagyank and name number, what each one IS, and how they were worked "
         "out. Show the arithmetic. Chaldean only."),
        ("what_they_say",
         "What the tradition associates with these numbers together - tendencies and ways of "
         "working, never predictions and never what will happen to them."),
        ("lo_shu",
         "Their Lo Shu grid: which numbers repeat, which are absent, which planes are complete. A "
         "missing number is an area somebody works at, never a fault and never something to fix."),
        ("name_spelling",
         "LIST THE SPELLINGS IN `name_spellings` FROM THE DATA, every one of them, each with the "
         "exact total and number given there - including the reader's own spelling, named as "
         "theirs. Do NOT invent a spelling, do NOT add up letters yourself, and do NOT describe the "
         "exercise instead of doing it: 'adding or removing a letter can make 1, 6 or 5' is what "
         "the first real report said, and it is not the thing somebody paid for. If "
         "`name_spellings.usable` is false, say plainly that no natural respelling of this name "
         "lands on a different number, and move on. Then say why somebody might prefer one. "
         "OFFERED, never prescribed: say plainly that the name they have is not a problem, that "
         "nobody has to change anything, and that a spelling change is a personal choice and not a "
         "remedy. Never say a name is unlucky or must be corrected."),
        ("numbers_around_you",
         "How their mulank and bhagyank sit with the numbers they deal with daily - a phone, a house, "
         "a vehicle. Strong, good or neutral, and nothing worse. Never tell them to change one."),
        ("working_with_it",
         "Practical, free things somebody can do with what the numbers suggest: how to plan a week, "
         "which kind of work suits the way they already are. Nothing to buy."),
    ),
    min_remedies=0,     # numerology has no remedies to prescribe, and inventing some would be selling
)


VARSH_DARPAN = Product(
    slug="varsh-darpan-2027",
    kind="single",
    name="Varsh Darpan 2027",
    windows_section="through_the_year",
    #: THE YEAR, and the reason this product exists at all. Everything else on the site is about a
    #: life or a question; this is about twelve months, and the thing somebody buying it wants is
    #: DATES - when, not whether.
    year=2027,
    # Writes "annual" and "months" itself; see `own_parts` on Product for what used to happen without
    # this, and why the slug was the wrong place to say it.
    own_parts=True,
    # Decision (42): the dedicated pipeline is the one that ships, and the generic entry routes to it.
    writer="varsh_darpan",
    # NOT A BOOK, because its shape is fixed: a year has twelve months whoever you are, so there is
    # nothing to build per person the way Parts A-H are. `through_the_year` carries ONE SUBSECTION PER
    # WINDOW, which is what `subsections` is for - and "the twelve windows" is what this comment said
    # until the count was actually measured: there are ten to twelve, cut by the sky rather than by the
    # calendar, as the brief four lines below has said since. `windows_section` makes it enforceable.
    sections=(
        ("the_year_in_one_look",
         "What 2027 is, for this chart, in a few sentences: which mahadasha and antardasha run during "
         "it, which houses the year lights up, and the two or three stretches that matter most. Name "
         "the dates from `year.windows` - never 'early in the year'."),
        # NOT "month_by_month", and not twelve of anything. The windows are cut by what the sky
        # actually does - a transit, a dasha change - so there are TEN to TWELVE of them depending on
        # the chart, and they are not calendar months. The first draft of this brief said "twelve of
        # them", which for a ten-window chart is an instruction to invent two stretches of time.
        ("through_the_year",
         # THE COUNT IS IN THE DATA, so this brief can point at a number instead of asking the model
         # to infer one. A real generation wrote nine subsections for eleven windows against the
         # earlier wording ("ALL of them and only them - however many there are"), which is true but
         # is not a number. `year.count` is the number, and the validator counts the same thing.
         "ONE SUBSECTION PER WINDOW IN `year.windows`, in order, ALL of them and only them. There are "
         "EXACTLY `year.count` windows and you must write EXACTLY that many subsections - count them "
         "before you finish, because a missing window is a missing stretch of the reader's year. Each "
         "is HEADED with that "
         "window's own label from `labels` - the dates, exactly as given. In each: which graha is "
         "moving, which house it lights from the lagna and from the moon, the antardasha running then, "
         "and what somebody should actually do with that stretch. This is the section people buy the "
         "report for, so it may not be twelve paraphrases of each other: if two windows say the same "
         "thing, the chart is telling you they are the same and you should say so in one and spend the "
         "words on a window that differs. Do NOT invent a date, a transit or a dasha that is not in "
         "the data, and do NOT add a window because you expected twelve: the windows given ARE the "
         "year, and they already cover it end to end."),
        ("work_and_money",
         "Career and money across 2027 for this chart: which windows favour a move, a negotiation or "
         "patience, read from the houses lit in `year.windows` and the dasha lords. Dates, not moods. "
         "Never a promise of a specific amount, a job or a promotion."),
        ("people_and_home",
         "Relationships, family and home through the year - the windows that ask for care and the ones "
         "that are easy, with their dates. Never a prediction about another person's behaviour, never "
         "about a pregnancy, a death or a divorce."),
        ("health_and_energy",
         "What the year's transits traditionally associate with stamina and attention for this chart, "
         "as care rather than diagnosis. Never name a disease, never a prognosis, and say plainly that "
         "this is not medical advice."),
        ("dates_to_keep",
         # A PARAGRAPH *AND* THE TABLE, and the "and" is load-bearing. `schema.structure_problems`
         # requires every section to carry paragraphs or subsections - a table alone is not a section,
         # and the next clause only relaxes the WORD COUNT for one. This brief asked for a table and
         # nothing else, and a real generation failed on it twice ("section 'dates_to_keep' has no
         # paragraphs or subsections") and would have failed the order. The stubbed end-to-end test
         # could not see it: the stub returns a shape that is valid by construction.
         "First a short paragraph - two or three sentences - saying how to use the list that follows. "
         "THEN a table of the handful of dates in 2027 worth writing down: the window, what happens in "
         "the sky, and what it is good for. Every row's dates must come from `year.windows`; a date "
         "that is not in the data may not appear in this table."),
    ),
    min_remedies=5,
)


PRODUCTS: dict[str, Product] = {p.slug: p for p in (KUNDALI, KUNDALI_SIMPLE, MATCHING, NUMEROLOGY,
                                                   MANGAL, SADE_SATI, VARSH_DARPAN)}
BOOK_TIERS = {p.slug: p.tier for p in PRODUCTS.values() if p.book}
