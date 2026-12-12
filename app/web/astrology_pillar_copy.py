"""/astrology - the pillar page: what astrology is, and every system people mean by the word.

THE RULES THIS PAGE IS WRITTEN UNDER. A 5,000-word page about "is astrology real" is the easiest
thing on this site to make dishonest, and the proprietor's decision of 5 December is explicit about
it, so the rules are here rather than in a reviewer's head:

  "IS IT REAL / IS IT SCIENTIFIC" IS ANSWERED TRUTHFULLY. Astrology is a tradition and a belief
  system used for guidance. The CALCULATIONS are astronomy - positions, transits and returns are
  computed the same way an observatory computes them, and ours come from the Swiss Ephemeris. The
  PREDICTIVE CLAIMS are not scientifically established, and no controlled study has shown them to
  be. The page says that in its own voice, not in a footnote, and it does not hedge it into
  meaninglessness either.

  NO "MOST ACCURATE" WINNER. Not between systems, and not in our favour. "Which astrology is best"
  is answered as what each tradition is USED FOR and what it asks of the reader, because there is no
  measurement that would support a winner, and inventing one is the thing every other page doing
  this does.

  NOTHING ABOUT A NAMED COMPETITOR here. That is app/web/compare_page.py's job and it has its own
  rules; this page is about the subject.

  EVERY SYSTEM IS DESCRIBED AS ITS OWN PRACTITIONERS WOULD RECOGNISE IT. Where a system's own
  authorities disagree, the page says they disagree rather than picking the version that reads best.
  Where we do not offer something (KP sub-lords, Lal Kitab), the page still describes it fairly
  instead of talking it down.

  THE IMAGES ARE OUR OWN. Diagrams are rendered from app/web/pillar_diagrams.py - no traced art, no
  stock photographs of people, nothing that implies a person is an astrologer.

WORD COUNT IS A FLOOR, NOT A TARGET, and padding is the way this kind of page fails. The decision
asks for 5,000+ words because the subject has eleven systems in it, each needing its zodiac, its
tools and its use; a section with less to say is shorter.

THIS MODULE EXTENDS /astrology, IT DOES NOT REPLACE IT, and I nearly got that wrong. The page has
existed since the pillar work in November - app/web/astrology_guide.py, 19 sections and 3,637 words
live - and I had written a whole second page before checking the URL was free. What the 5 December
decision actually asks for is the part that page does NOT have: the other systems people mean by the
word, a comparison across them, the honesty answers stated outright, and figures. So this module
supplies extra Parts, extra FAQs and the figures, and the guide stays the owner of the page.

The guide's own sections are therefore the authority on anything they already cover. Nothing here
re-explains the rashis, the dasha system or where Jyotish came from; two descriptions of one thing on
one page is how a page contradicts itself, and the reader has no way to tell which half to believe.
"""

from __future__ import annotations

#: The anchors this module contributes to the existing guide, in the order they are inserted.
EXTRA_ANCHORS = ("systems", "chart-styles", "comparison", "choosing")


#: One entry per system. `zodiac`, `reads`, `tools` and `used_for` are the four things the decision
#: asks for on every system, so they are FIELDS rather than prose - a field cannot be forgotten for
#: one system the way a paragraph can, and the comparison table is built from these rather than
#: written twice.
SYSTEMS_EN = {
    "vedic": {
        "name": "Vedic astrology (Jyotish)",
        "zodiac_short": "Sidereal",
        "used_short": "Timing",
        "zodiac": "Sidereal - tied to the fixed stars, using an ayanamsa (most commonly Lahiri) to "
                  "convert from the tropical positions an ephemeris gives.",
        "reads": "The whole birth chart: the twelve houses from the rising sign, the nine grahas, "
                 "the nakshatra the Moon occupies, and the dasha periods running from it.",
        "tools": "Rashi chart (D1), divisional charts such as the navamsa (D9), the Vimshottari "
                 "dasha system, gochar (transits), yogas, and remedial measures.",
        "used_for": "Timing. More than any other system here, Jyotish is asked WHEN - which period "
                    "supports a marriage, a move, a venture - and its dasha framework is what makes "
                    "that question answerable in its own terms.",
        "body": [
            "Jyotish is the astrology of the Indian subcontinent, with a continuous written "
            "tradition from the classical Sanskrit texts - the Brihat Parashara Hora Shastra, the "
            "Brihat Jataka, the Phaladeepika - through to the astrologer in a market town today. It "
            "is the system this site computes.",
            "Two things make it feel different from Western astrology at first sight. The first is "
            "the sidereal zodiac: Jyotish measures from the fixed stars rather than from the "
            "equinox, and because the equinox drifts, the two have separated by about 24 degrees. "
            "That is why a person told they are Aries in a newspaper column is often Pisces in a "
            "kundli. Neither is a mistake; they are two different measurements, and each system is "
            "internally consistent with its own.",
            "The second is the dasha. A birth chart is a static picture, and every tradition needs "
            "a way to turn it into a sequence. Jyotish uses planetary periods - in the Vimshottari "
            "scheme, 120 years divided among the nine grahas, beginning at the position of the Moon "
            "in its nakshatra at birth - so a chart yields dated windows rather than a character "
            "sketch. Those windows subdivide: a mahadasha contains antardashas, which contain "
            "pratyantardashas, and a reading usually works at two or three of those levels at once.",
            "The houses are counted from the lagna, the sign rising on the eastern horizon at the "
            "moment of birth, which is why birth TIME matters so much here. An hour's error moves "
            "the lagna by roughly half a sign, and with it every house-based statement in the "
            "reading. Most of Jyotish's reputation for precision, and most of the ways it goes "
            "wrong, come from that one sensitivity.",
        ],
    },
    "western": {
        "name": "Western (tropical) astrology",
        "zodiac_short": "Tropical",
        "used_short": "Character",
        "zodiac": "Tropical - tied to the seasons. 0 degrees Aries is the March equinox, wherever "
                  "the constellations have drifted to.",
        "reads": "The birth chart as a map of character and development: planets, signs, houses and "
                 "the angles between planets.",
        "tools": "Natal chart, aspects, transits, secondary progressions, solar returns, and in "
                 "modern practice the asteroids and points some schools use and others do not.",
        "used_for": "Understanding rather than timing. Twentieth-century Western astrology turned "
                    "largely psychological, and much of it is addressed to who a person is and what "
                    "they are working through rather than to what will happen and when.",
        "body": [
            "Western astrology descends from the same Hellenistic root as much of Jyotish's "
            "technical vocabulary - the two traditions exchanged material in antiquity, which is why "
            "both have twelve signs, seven classical planets and a system of houses - and then "
            "developed separately for fifteen hundred years.",
            "Its zodiac is tied to the seasons. The year begins at the March equinox and the signs "
            "divide the year from there, so the tropical Aries is a season rather than a patch of "
            "sky. Because of precession, that season now begins against the stars of Pisces. "
            "Tropical astrologers are not unaware of this; they hold that the seasonal frame is "
            "what their symbolism means, which is a defensible position once you grant the "
            "symbolism.",
            "The modern Western chart usually includes the three outer planets - Uranus, Neptune, "
            "Pluto - which classical Jyotish does not use, and leans heavily on aspects: the "
            "angular relationships between planets, read as tension or ease. For timing it uses "
            "transits and progressions rather than dasha periods, which tend to give a season of "
            "life rather than a dated window.",
        ],
    },
    "chinese": {
        "name": "Chinese astrology",
        "zodiac_short": "Animal and element cycles",
        "used_short": "Elements and luck pillars",
        "zodiac": "Neither, in the Western sense. A twelve-year animal cycle crossed with five "
                  "elements, giving the sixty-year cycle, and a lunisolar calendar beneath it.",
        "reads": "The year, month, day and hour of birth as eight characters - the BaZi, or Four "
                 "Pillars - each a pair of a heavenly stem and an earthly branch.",
        "tools": "BaZi (Four Pillars), Zi Wei Dou Shu, the five elements and their productive and "
                 "controlling cycles, luck pillars for timing.",
        "used_for": "Character and compatibility in popular use; in serious practice, the balance "
                    "of the five elements in a life and the ten-year luck pillars.",
        "body": [
            "What most people meet as Chinese astrology - the animal of your birth year - is the "
            "surface of a much older calendrical system. The year animal is one of eight characters "
            "in a full reading, and on its own it is roughly as informative as a sun sign.",
            "A BaZi reading converts the birth moment into four pairs of characters and asks which "
            "of the five elements is strong, which is absent, and what the chart therefore needs. "
            "Timing comes from luck pillars, each covering about ten years, and from the annual "
            "stem and branch. There is no zodiac of twelve signs along the ecliptic here at all; the "
            "similarity to the Western twelve is a coincidence of number, not of structure.",
            "The Chinese new year falls on a different date each year, between late January and "
            "mid-February, so somebody born in January may belong to the previous year's animal - "
            "the single most common error in popular Chinese astrology.",
        ],
    },
}

SYSTEMS_EN.update({
    "kp": {
        "name": "Krishnamurti Paddhati (KP)",
        "zodiac_short": "Sidereal, KP ayanamsa",
        "used_short": "Yes-or-no questions",
        "zodiac": "Sidereal, with its own ayanamsa (the KP ayanamsa), which differs from Lahiri by "
                  "a few minutes of arc.",
        "reads": "House CUSPS rather than whole signs, and the sub-lord of each cusp - a division of "
                 "each nakshatra in the proportions of the Vimshottari dasha.",
        "tools": "Placidus cusps, star lords and sub-lords, significators, ruling planets, and "
                 "horary (Prashna) on a number between 1 and 249.",
        "used_for": "Yes-or-no questions and sharp timing. KP was built to answer 'will this "
                    "happen, and when' with less room for the reader's judgement than classical "
                    "Jyotish allows.",
        "body": [
            "KP is a twentieth-century system, set out by K. S. Krishnamurti in Madras, and it is "
            "best understood as a deliberate narrowing of Jyotish rather than a rival to it. Its "
            "argument is that classical readings leave too much to the astrologer, and that a "
            "finer division of the zodiac - each nakshatra split into nine unequal sub-parts - "
            "gives a determinate answer where whole-sign reading gives a discussion.",
            "Two technical choices follow. KP uses Placidus house cusps, so a house is a span of "
            "degrees with a definite boundary rather than a whole sign; and it reads the SUB-LORD "
            "of a cusp as the deciding factor, with the planet's sign lord and star lord behind it. "
            "A KP practitioner will often reach a yes or no in a few minutes, which is the point.",
            "This site does not compute KP. Its chart engine is whole-sign, and a cusp-based reading "
            "is a different calculation rather than a different interpretation - saying so is more "
            "use to somebody who knows KP than an approximation would be.",
        ],
    },
    "lal-kitab": {
        "name": "Lal Kitab",
        "zodiac_short": "Its own framework",
        "used_short": "Remedies",
        "zodiac": "Sidereal in practice, but the system is better described as its own framework "
                  "than as a zodiac - the houses carry the weight and the signs very little.",
        "reads": "A fixed-house chart in which the planets' placements are read against a set of "
                 "rules, with attention to blank houses and to planets considered asleep or "
                 "blinded.",
        "tools": "Its own rule set, its distinctive debt-of-ancestors (pitri rin) readings, and "
                 "remedies that are physical acts rather than mantras.",
        "used_for": "Remedy. Lal Kitab's reputation rests almost entirely on its upay - cheap, "
                    "concrete, often strange-sounding actions prescribed against a specific "
                    "placement.",
        "body": [
            "Lal Kitab is a set of Urdu texts published in the 1930s and 40s in the Punjab, whose "
            "authorship is itself disputed. It uses the planets and houses of Jyotish and then "
            "departs from it: the sign a planet occupies matters far less than the house, several "
            "classical principles are simply not used, and the readings are stated as blunt rules "
            "rather than derived from a model.",
            "Its remedies are what keep it alive. Feeding a particular animal, floating something "
            "in running water, keeping a particular object in the house - these are prescribed "
            "against specific placements, cost little, and ask nothing of a practitioner. Whatever "
            "one makes of the mechanism, this is a tradition that has never charged much.",
            "It is not offered here. Lal Kitab's rules come from its own texts, and a chart engine "
            "built for Parashari Jyotish cannot derive them; producing Lal Kitab readings without "
            "those rules would be inventing them.",
        ],
    },
    "nadi": {
        "name": "Nadi astrology",
        "zodiac_short": "Sidereal, or none at all",
        "used_short": "A life narrative",
        "zodiac": "Sidereal, where a chart is cast at all.",
        "reads": "In the palm-leaf tradition, not the chart: a thumbprint is matched to a bundle of "
                 "leaves said to have been written for that individual. In the Nadi techniques used "
                 "within Jyotish, very fine divisions of the zodiac.",
        "tools": "Palm-leaf bundles and the reader who matches them; or, in the technical sense, "
                 "Nadiamsa divisions of 1/150th of a sign.",
        "used_for": "A narrative of a life, including names and family details, in the palm-leaf "
                    "form; fine timing in the technical form.",
        "body": [
            "Nadi is two different things under one name, and conflating them is how people get "
            "misled. The famous form is the palm-leaf tradition of Tamil Nadu, in which a reader "
            "matches a visitor's thumbprint to a leaf said to have been inscribed centuries ago "
            "with that person's life, parents' names included.",
            "The second is a set of techniques inside Jyotish that divide each sign into 150 parts, "
            "so that a few minutes of birth time change the reading. These are used by some "
            "astrologers for rectification and fine timing, and have nothing to do with palm "
            "leaves.",
            "The palm-leaf form cannot be computed, which is worth stating plainly on a page that "
            "computes things: there is no calculation to check, and what a visitor is told depends "
            "entirely on the reader in front of them.",
        ],
    },
    "jaimini": {
        "name": "Jaimini astrology",
        "zodiac_short": "Sidereal",
        "used_short": "A second reading of one chart",
        "zodiac": "Sidereal, the same as Parashari Jyotish - this is a branch within it, not a "
                  "separate tradition.",
        "reads": "The chara karakas - the seven planets ranked by the degree they occupy within "
                 "their sign, each taking a role such as self, mother or spouse - and sign-based "
                 "aspects rather than planet-based ones.",
        "tools": "Chara karakas, karakamsa, arudha padas, and the chara dasha systems.",
        "used_for": "A second reading of the same chart, often where Parashari technique is "
                    "ambiguous, and for its own dasha schemes.",
        "body": [
            "Jaimini takes its name from the Upadesha Sutras attributed to the sage Jaimini, and "
            "sits inside Jyotish rather than beside it: the same chart, read with a different set "
            "of instruments. Its best-known is the chara karaka scheme, in which the planet at the "
            "highest degree within its sign becomes the atmakaraka, the significator of the self, "
            "and the remaining six take their roles in descending order.",
            "Its aspects work between SIGNS rather than between planets, and its dashas are "
            "sign-based rather than planet-based, so a Jaimini reading of a chart can emphasise "
            "quite different years from a Vimshottari one. Astrologers who use both treat agreement "
            "between them as confirmation.",
            "The chara karakas are computable from a chart this site already casts, and are a "
            "candidate for the detailed report rather than something that needs a new engine.",
        ],
    },
    "tajik": {
        "name": "Tajik and varshphal (the annual chart)",
        "zodiac_short": "Sidereal",
        "used_short": "One year at a time",
        "zodiac": "Sidereal, in Indian practice.",
        "reads": "A chart cast for the moment the Sun returns to its natal longitude each year, "
                 "read for that year alone.",
        "tools": "The solar return chart, the muntha (a point advancing one sign a year), the lord "
                 "of the year, and the sixteen Tajik aspects, which come from Perso-Arabic "
                 "astrology.",
        "used_for": "One year at a time. A varshphal reading is what an Indian astrologer produces "
                    "when asked 'what about this coming year'.",
        "body": [
            "Tajik is the Perso-Arabic layer of Indian astrology, absorbed into Jyotish from the "
            "thirteenth century onward and now so settled inside it that most people meet it simply "
            "as varshphal - the annual reading.",
            "Its method is a solar return: the chart for the instant the Sun comes back to the "
            "degree it held at birth, which falls within a day or two of the birthday but rarely on "
            "it. That chart is read on its own terms, with the natal chart behind it, and carries "
            "its own apparatus - the muntha, the year lord, and aspects defined by orb in a way "
            "closer to Western practice than to Parashari.",
            "A true varshphal is a different calculation from 'the transits of the coming year', "
            "and a report that offers one should do the solar return rather than relabel the other.",
        ],
    },
    "numerology": {
        "name": "Numerology (a related practice, not astrology)",
        "zodiac_short": "None",
        "used_short": "Names and dates",
        "zodiac": "None. It uses the date of birth and the letters of a name, not the sky.",
        "reads": "Numbers derived from the birth date (the mulank and bhagyank in Indian practice) "
                 "and from the name.",
        "tools": "Digit reduction, name-number tables, and in Indian practice a correspondence "
                 "between the nine numbers and the nine grahas.",
        "used_for": "Name choice, spelling changes, and a quick character reading.",
        "body": [
            "Numerology is grouped with astrology because the same practitioners usually offer "
            "both, and because Indian numerology maps its nine numbers onto the nine grahas - but "
            "it is not astrology. Nothing in it is computed from the sky; the inputs are a date "
            "written in a calendar and a name written in an alphabet.",
            "That matters for what it can honestly claim. Two people born the same day anywhere on "
            "earth share every number, where their charts would differ by the whole sky.",
        ],
    },
    "palmistry": {
        "name": "Palmistry (a related practice, not astrology)",
        "zodiac_short": "None",
        "used_short": "Character from the hand",
        "zodiac": "None - the hand is the entire input, and nothing is measured in the sky.",
        "reads": "The lines, mounts and shape of the hand.",
        "tools": "The classical line names, the mounts named after the planets, and hand shape "
                 "classifications.",
        "used_for": "Character reading, and in the Indian tradition a check against the chart.",
        "body": [
            "Palmistry shares astrology's vocabulary - its mounts carry planetary names - and in "
            "India the two are often practised by the same person, with the hand used as a second "
            "opinion on the chart. It is included here because people searching for astrology "
            "frequently mean this, not because it is a branch of it. It cannot be computed, and "
            "this site does not offer it.",
        ],
    },
    "mayan": {
        "name": "Mayan astrology",
        "zodiac_short": "The 260-day Tzolk'in",
        "used_short": "Day-keeping",
        "zodiac": "Its own: the 260-day Tzolk'in of twenty day-signs and thirteen numbers, with the "
                  "365-day Haab' alongside it.",
        "reads": "The day-sign and number of a birth date in the sacred calendar.",
        "tools": "The Tzolk'in, the Haab', and the Long Count for historical dating.",
        "used_for": "Day-keeping and character in the living Maya tradition of highland Guatemala; "
                    "popularly, a day-sign reading.",
        "body": [
            "Mesoamerican day-keeping is a genuine and still-living calendrical tradition, and it "
            "is not built on the planets at all - the 260-day count has no astronomical period "
            "behind it, though the Maya tracked Venus with great care separately. Most of what "
            "circulates online as 'Mayan astrology' is a modern reconstruction.",
        ],
    },
    "celtic": {
        "name": "Celtic tree astrology",
        "zodiac_short": "A 1948 tree calendar",
        "used_short": "Popular readings",
        "zodiac": "A thirteen-month tree calendar, invented in the twentieth century.",
        "reads": "A tree assigned to the birth date.",
        "tools": "The tree list itself.",
        "used_for": "Popular character readings, almost always from the birth date alone.",
        "body": [
            "This one deserves a straight answer: Celtic tree astrology is a twentieth-century "
            "invention, largely traceable to Robert Graves's The White Goddess (1948), which "
            "presented a tree calendar as ancient Druidic lore. Historians of the period do not "
            "support that. It is included here because it is widely searched, and described "
            "accurately because the alternative is repeating a claim we know to be false.",
        ],
    },
})


#: The prose sections, in page order. The eleven systems above sit inside "systems"; everything else
#: is here. Written in English first because the honesty rules bite hardest in the sections that
#: answer "is it real" - those three answers are translated with more care than any other copy on
#: the site, and are checked by hand rather than filled from a template.
COPY_EN = {








    "systems_heading": "The systems, one by one",
    # THE COUNT IS A PLACEHOLDER, FILLED FROM THE DATA. My draft said "eleven of them follow" and
    # there are ten, plus the two related practices - a well-formed sentence with the wrong number
    # in it, which is the kind of error that survives every proofread. Nothing on this page states
    # a quantity it does not derive.
    "systems_intro": [
        "{systems} of them follow, with the {related} related practices people usually mean when "
        "they search for astrology. Each says what zodiac it uses, what it reads, what tools it "
        "works with and what it is used for, so they can be compared on the same four points rather "
        "than on how well each is described.",
    ],
    "comparison_heading": "The systems compared",
    "comparison_intro": [
        "The same four points, side by side. There is no 'best' column, and that is deliberate: see "
        "the FAQ below for why we will not rank them.",
    ],
    "choosing_heading": "Which one should you use?",
    "choosing": [
        "The useful question is not which system is most accurate - nobody can answer that - but "
        "which one answers the question you have, in a tradition you can get a competent reading "
        "in.",
        "If your question is about timing - when to marry, when a difficult stretch ends, which "
        "year favours a move - Vedic astrology is built around that question, and its dasha system "
        "is the most developed timing apparatus of any tradition here. If your question is about "
        "yourself - why you keep repeating a pattern, what you are working through - modern Western "
        "astrology has spent a century on exactly that and has the richer vocabulary for it. If you "
        "want a yes or no on a specific matter, KP was designed for it. If you want a remedy you "
        "can afford, that is what Lal Kitab is known for.",
        "The practical consideration is competence. Every tradition here has careful practitioners "
        "and careless ones, and the difference between them matters far more than the difference "
        "between the traditions.",
    ],


}


#: THE FAQ this module ADDS to the guide's own five. Two of my drafted questions are gone because
#: the guide already asks them - "is Vedic different from Western" and "do I need my exact birth
#: time" - and two near-identical questions in one FAQPage is a worse answer than one.
#:
#: These are the three answers this whole page is judged by. They are marked up as FAQPage schema
#: as well as shown, so the words a search engine quotes are the words on the page - a page whose
#: schema says something softer than its body is a page lying to one of its two audiences.
FAQ_EN = (
    ("Is astrology real?",
     "It is a real tradition, practised continuously for thousands of years, and the calculations "
     "behind it are real astronomy. Whether the planets influence human lives is a different "
     "question, and the honest answer is that it has not been demonstrated. Astrology is a belief "
     "system used for guidance and reflection; people find it genuinely useful for thinking about "
     "their lives, and that is a different claim from it being proven."),
    ("Is astrology scientific?",
     "No, and it is worth being exact about why. The computation is scientific - planetary "
     "positions, transits and returns are astronomy, and ours come from the Swiss Ephemeris, which "
     "derives from NASA's JPL ephemerides. The INTERPRETATION is not: the predictive claims of "
     "astrology have not been established by controlled study, and the studies that have looked "
     "for such effects have not found them. Anyone selling astrology as scientifically proven is "
     "misrepresenting it, and we would rather say so than have you find out later."),
    ("Which astrology is the most accurate?",
     "We will not name one, because there is no measurement that would support the answer. No "
     "controlled comparison of the traditions exists, and a site that declares its own system the "
     "most accurate is advertising, not informing. What can be said is what each system is BUILT "
     "for: Vedic for timing, modern Western for character and development, KP for yes-or-no "
     "questions, Chinese BaZi for the balance of elements across a life. Pick by the question you "
     "have."),
    ("Why is my sign different in Vedic and Western astrology?",
     "Because the two zodiacs are measured from different starting points. The Western tropical "
     "zodiac starts at the March equinox; the Vedic sidereal zodiac starts from a fixed point among "
     "the stars. The equinox drifts against the stars by about one degree every 72 years - this is "
     "precession - and the two have now separated by roughly 24 degrees. So a birthday near the "
     "end of one sign falls in the previous sign in the other system. Neither is wrong; they are "
     "two different measurements, and each is consistent within itself."),
    ("Can a birth chart change?",
     "No. A birth chart is a record of where the sky was at one moment, and that moment does not "
     "change. What changes is the sky NOW - transits - and which dasha period you are in, which is "
     "why the same chart yields different readings at different times. If a chart you were shown "
     "once differs from one you are shown now, the cause is almost always a different birth time, "
     "a different ayanamsa, or a different house system - not a changed chart."),
    ("What is a dasha, and why does Vedic astrology make so much of it?",
     "A dasha is a period of years governed by one planet. In the Vimshottari system - the one most "
     "commonly used - 120 years are divided among the nine grahas, and where you start depends on "
     "the Moon's position in its nakshatra at birth. Each period subdivides into antardashas and "
     "those into pratyantardashas, so the chart produces dated windows rather than a general "
     "character reading. That is the mechanism behind Vedic astrology's reputation for timing."),
    ("Is sade sati as bad as people say?",
     "Sade sati is the roughly seven-and-a-half year span when Saturn transits the sign before the "
     "natal Moon, the Moon's own sign, and the one after. The tradition treats it as demanding "
     "rather than catastrophic, and the texts are more measured about it than popular retellings "
     "are. It is also extremely common - everybody alive gets it about every 30 years - which is "
     "worth remembering when somebody suggests an expensive remedy is urgently required."),
    ("Does astrology work for twins?",
     "This is the classic objection and it deserves a straight answer rather than a deflection. "
     "Twins born minutes apart have nearly identical charts, and traditions handle this "
     "differently - some use very fine divisions such as the Nadiamsa, where a few minutes change "
     "the reading, others accept that the chart describes shared circumstances rather than "
     "identical lives. It remains one of the strongest arguments against the predictive claims, and "
     "pretending otherwise would be dishonest."),
    ("Is it safe to make a decision based on a reading?",
     "Use it the way you would any other counsel: as one input, alongside what you know about your "
     "own situation. No reading on this site - free or paid - predicts illness, death, accident or "
     "loss, and nothing here should be used in place of medical, legal or financial advice. If an "
     "astrologer tells you something frightening and then offers to sell you the fix, that is a "
     "sales technique, not a tradition."),
)


#: THE CHART-STYLE SECTION, which the guide does not have and a reader meeting an unfamiliar
#: diagram needs. My first draft also had a history section; the guide's own "Where it came from"
#: already makes the same point, Greek loanwords and all, so that prose is gone and only its
#: FIGURE remains, attached to the guide's section.
COPY_EN.update({
    "styles_heading": "The three ways an Indian chart is drawn",
    "styles": [
        "The same chart is drawn in three different shapes in India, and a reader meeting an "
        "unfamiliar one often thinks they are looking at a different system. They are not: the "
        "planets, signs and houses are identical, and only the diagram differs.",
        "The NORTH INDIAN chart is a square with its diagonals drawn, giving twelve compartments. "
        "The houses are FIXED in position - the first house is always the diamond at the top "
        "centre - and the sign numbers move. You read it by finding the number written in the "
        "first house to learn the rising sign.",
        "The SOUTH INDIAN chart is a square ring of twelve boxes. Here the SIGNS are fixed - Aries "
        "is always the second box along the top row - and the houses move, so the lagna is marked "
        "with a line across whichever box carries it. Most practitioners in Tamil Nadu, Kerala, "
        "Karnataka and Andhra Pradesh use this.",
        "The EAST INDIAN chart, used mainly in Bengal, Odisha and Assam, is a square divided into "
        "triangular and rectangular compartments, with the houses fixed as in the North Indian "
        "form but arranged differently on the page.",
        "This site draws the North Indian diamond, with the sign number in each house and the "
        "planets placed in it. If you are used to the South Indian form, the contents are the same "
        "information in a different arrangement.",
    ],
})


#: THE DIAGRAMS, with their captions and their alt text. Both are copy, so both get translated and
#: neither can be forgotten: an alt attribute written at template time is an alt attribute written in
#: English on a Marathi page. Every one of these is rendered by app/web/pillar_diagrams.py from our
#: own geometry - the decision forbids traced or stock art, and a repository under AGPL cannot carry
#: somebody else's figure anyway.
#:
#: `section` places the image; `alt` describes what it SHOWS for a reader who cannot see it, which is
#: not the same sentence as the caption - an alt text that repeats the caption tells that reader
#: nothing they did not already have.
IMAGES_EN = (
    {"id": "zodiac-wheel", "section": "rashis",
     "caption": "The twelve signs of the zodiac, in order, with the planet each is ruled by.",
     "alt": "A circle divided into twelve equal segments, each labelled with a sign from Aries to "
            "Pisces and the name of its ruling planet."},
    {"id": "sidereal-vs-tropical", "section": "sidereal",
     "caption": "The same sky, measured two ways. The outer ring is the tropical zodiac, starting at "
                "the March equinox; the inner ring is the sidereal zodiac, starting from a fixed "
                "point among the stars. The gap between them is the ayanamsa, currently about 24 "
                "degrees.",
     "alt": "Two concentric rings of twelve signs, rotated against each other by roughly 24 "
            "degrees, with the offset marked as the ayanamsa."},
    {"id": "precession", "section": "sidereal",
     "caption": "Why the two zodiacs drift apart: the Earth's axis traces a slow circle, one turn "
                "every 25,772 years, so the equinox moves against the stars by about one degree "
                "every 72 years.",
     "alt": "A diagram of the Earth's tilted axis sweeping out a cone, with the equinox point shown "
            "moving along the ecliptic."},
    {"id": "chart-from-birth", "section": "what-it-is",
     "caption": "What a birth chart is made from: a date, a time and a place become planetary "
                "positions, a rising sign and twelve houses.",
     "alt": "A flow from three inputs - date, time, place - to a kundli diagram, with the rising "
            "sign highlighted on the eastern horizon."},
    {"id": "houses-from-lagna", "section": "houses",
     "caption": "The houses are counted from the rising sign, which is why birth time matters: the "
                "lagna moves about one sign every two hours.",
     "alt": "A kundli with the first house marked at the top centre and the remaining houses "
            "numbered anticlockwise from it."},
    {"id": "dasha-timeline", "section": "dasha",
     "caption": "A Vimshottari dasha timeline: 120 years divided among the nine grahas, each period "
                "subdividing into antardashas.",
     "alt": "A horizontal bar of nine coloured segments of unequal length, the current one expanded "
            "below into its sub-periods with dates."},
    {"id": "chart-styles", "section": "chart-styles",
     "caption": "The same chart drawn three ways: North Indian, South Indian and East Indian. The "
                "planets and houses are identical in all three.",
     "alt": "Three square chart diagrams side by side - a diamond with diagonals, a ring of twelve "
            "boxes, and a square of triangular compartments - each holding the same placements."},
    {"id": "transit-over-moon", "section": "transits",
     "caption": "A transit, which is what makes a static chart yield dated events: Saturn crossing "
                "the degree of the natal Moon.",
     "alt": "An arc of the zodiac with the natal Moon fixed at one degree and Saturn's path crossing "
            "it, the crossing dates marked."},
    {"id": "sade-sati", "section": "doshas",
     "caption": "Sade sati: the roughly seven-and-a-half years Saturn spends in the sign before the "
                "natal Moon, the Moon's own sign, and the one after.",
     "alt": "Three adjacent zodiac signs shaded, with the natal Moon in the middle one and Saturn's "
            "path running through all three."},
    {"id": "bazi-pillars", "section": "system:chinese",
     "caption": "The Four Pillars of Chinese BaZi: year, month, day and hour, each a stem and a "
                "branch - the eight characters the reading is built from.",
     "alt": "Four vertical columns, each with two cells, labelled year, month, day and hour, with "
            "an element named beside each."},
    {"id": "tzolkin", "section": "system:mayan",
     "caption": "The Mesoamerican Tzolk'in: thirteen numbers and twenty day-signs turning against "
                "each other, repeating every 260 days.",
     "alt": "Two interlocking cogwheels, one of thirteen teeth and one of twenty, meshing to show "
            "the 260-day cycle."},
    {"id": "aspects", "section": "system:western",
     "caption": "Western aspects: the angles between planets that are read as tension or ease.",
     "alt": "A circle with chords drawn across it at 60, 90, 120 and 180 degrees, each labelled "
            "with its aspect name."},
    {"id": "systems-map", "section": "history",
     "caption": "How the traditions are related: Babylonian records, the Hellenistic synthesis, and "
                "the branches that grew from it.",
     "alt": "A branching diagram from Mesopotamian omen astrology through Hellenistic Egypt to the "
            "Indian, Western and Perso-Arabic lines, with Chinese and Mesoamerican traditions shown "
            "as separate roots."},
)


#: THE WORDS INSIDE THE DIAGRAMS. Keyed exactly as pillar_diagrams.DIAGRAMS declares them, so the
#: test can check all three languages against the renderer rather than against my memory of it. Sign
#: and graha names are NOT here - those come from the engine's own tables, which is what keeps a
#: diagram's labels and the charts on every other page from drifting apart.
FIG_LABELS_EN = {
    "precession": {"cycle": "one turn every 25,772 years",
                   "rate": "about 1 degree every 72 years"},
    "chart-from-birth": {"date": "date of birth", "time": "time of birth",
                         "place": "place of birth", "chart": "birth chart",
                         "lagna": "rising sign"},
    "houses-from-lagna": {"lagna": "1st house"},
    "dasha-timeline": {"maha": "mahadasha (years)", "antar": "antardashas within one period"},
    "chart-styles": {"north": "North Indian", "south": "South Indian", "east": "East Indian"},
    "transit-over-moon": {"moon": "natal Moon", "saturn": "Saturn's path",
                          "crossing": "the crossing"},
    "sade-sati": {"before": "sign before", "moon": "Moon's sign", "after": "sign after",
                  "span": "about 7 1/2 years", "saturn": "Saturn moves this way"},
    "bazi-pillars": {"year": "year", "month": "month", "day": "day", "hour": "hour",
                     "stem": "stem", "branch": "branch", "eight": "eight characters in all"},
    "tzolkin": {"thirteen": "13 numbers", "twenty": "20 day-signs", "cycle": "260 days"},
    "aspects": {"sextile": "sextile", "square": "square", "trine": "trine",
                "opposition": "opposition"},
    "systems-map": {"babylon": "Babylonian omen astrology", "hellenistic": "Hellenistic synthesis",
                    "india": "India", "west": "Greek and Roman world", "arabic": "Perso-Arabic",
                    "tajik": "Tajik / varshphal", "jyotish": "Jyotish", "china": "China",
                    "maya": "Mesoamerica"},
}


#: Where the new sections go among the guide's own. Explicit rather than appended, because a
#: section's neighbours are part of what it means.
#:
#: ANCHORED ON SECTIONS EVERY LANGUAGE HAS, which is the bug this replaced. The first version put
#: the systems block after "transits" - an anchor the ENGLISH guide has and the Hindi one does not,
#: so the entire systems section, the comparison and the table silently never appeared on
#: /hi/jyotish. The page still rendered, still gained its FAQ, and still looked longer, which is
#: exactly why nobody would have caught it by reading the word count. "honest" and "houses" exist in
#: both, and a test now asserts every extra section reaches every published language.
INSERT_AFTER = {"houses": ("chart-styles",)}
INSERT_BEFORE = {"honest": ("systems", "comparison", "choosing")}

#: A figure's home per language, where the language's guide has no section of that name. The Hindi
#: guide has ten sections to the English nineteen, so three figures had nowhere to go and were
#: dropped without a word.
_TEN_SECTION_HOMES = {"zodiac-wheel": "what-it-is", "transit-over-moon": "dasha",
                      "systems-map": "systems"}
HOME_OVERRIDES = {"hi": _TEN_SECTION_HOMES, "mr": _TEN_SECTION_HOMES}


#: The two entries on the page that are NOT astrology, named here so the count in the prose is
#: derived from the same list the sections are built from.
RELATED_PRACTICES = ("numerology", "palmistry")

_NUMBER_WORDS = {2: "Two", 3: "Three", 8: "Eight", 9: "Nine", 10: "Ten", 11: "Eleven", 12: "Twelve",
                 13: "Thirteen"}


def _count_words(text: str, lang: str = "en") -> str:
    """Fill {systems} and {related} from the data, in words rather than digits."""
    systems = len(SYSTEMS_EN) - len(RELATED_PRACTICES)
    related = len(RELATED_PRACTICES)
    words = _NUMBER_WORDS_BY_LANG.get(lang, _NUMBER_WORDS)
    return text.format(systems=words.get(systems, str(systems)),
                       related=words.get(related, str(related)).lower()
                       if lang == "en" else words.get(related, str(related)))


def extra_parts(lang: str = "en") -> dict[str, dict]:
    """anchor -> {heading, paragraphs} for the sections this module adds to the guide.

    Returns plain dicts shaped like the guide's own rendered parts rather than Part objects, because
    the guide's route turns its Parts into exactly this shape before the template sees them, and a
    second shape would mean a second branch in the template.
    """
    copy = _copy_for(lang)
    if not copy:
        return {}
    return {
        "chart-styles": {"heading": copy["styles_heading"], "paragraphs": tuple(copy["styles"])},
        "systems": {"heading": copy["systems_heading"],
                    "paragraphs": tuple(_count_words(p, lang) for p in copy["systems_intro"])},
        "comparison": {"heading": copy["comparison_heading"],
                       "paragraphs": tuple(copy["comparison_intro"])},
        "choosing": {"heading": copy["choosing_heading"], "paragraphs": tuple(copy["choosing"])},
    }


def systems_for(lang: str = "en") -> list[dict]:
    """The systems and the related practices, in page order, each with any figure that is its own."""
    table = _systems_for_lang(lang)
    drawn = figures_by_anchor(lang)
    return [{"key": key, "figures": drawn.get(f"system:{key}", []), **system}
            for key, system in table.items()]


def extra_faqs(lang: str = "en") -> tuple:
    entry = _by_lang().get(lang)
    return entry[2] if entry else ()


def figures_by_anchor(lang: str = "en") -> dict[str, list[dict]]:
    """anchor -> the drawn figures that belong in that section.

    The SVG is built here rather than in the template: an inline SVG assembled with Jinja string
    concatenation is unreadable and untestable, and the renderer needs the engine's own sign names.
    """
    from app.web import pillar_diagrams

    entry = _by_lang().get(lang)
    labels_by_figure = entry[3] if entry else {}
    images = IMAGES_EN if lang in languages() else ()
    out: dict[str, list[dict]] = {}
    captions = {i["id"]: i for i in images}
    for image in images:
        caption, alt = _figure_text(image, lang)
        svg = pillar_diagrams.render(image["id"], lang, caption, alt,
                                     labels_by_figure.get(image["id"], {}))
        home = HOME_OVERRIDES.get(lang, {}).get(image["id"], image["section"])
        out.setdefault(home, []).append({"id": image["id"], "svg": svg, "caption": caption})
    assert captions                      # every figure came from the declared list, not from here
    return out


def _figure_text(image: dict, lang: str) -> tuple[str, str]:
    """The caption and alt text in the reader's language, falling back to English only if a
    translation is genuinely missing - and the test says it must not be."""
    translated = FIG_TEXT.get(lang, {}).get(image["id"])
    if translated:
        return translated
    return image["caption"], image["alt"]




#: THE HINDI SYSTEMS. Shorter bodies than the English, deliberately and in line with the guide's own
#: proportions - /hi/jyotish has ten sections where the English has nineteen, because the Hindi page
#: was written for a reader who wants the answer rather than the essay. What does NOT shrink is the
#: four fields: every system answers all four in Hindi exactly as in English, because that is what
#: makes them comparable, and a language that gets three fields is a language being short-changed.
SYSTEMS_HI = {
    "vedic": {
        "name": "वैदिक ज्योतिष (ज्योतिष शास्त्र)",
        "zodiac_short": "निरयन", "used_short": "समय",
        "zodiac": "निरयन - स्थिर नक्षत्रों से मापा जाने वाला, जिसमें अयनांश (आमतौर पर लाहिड़ी) घटाया जाता है।",
        "reads": "पूरी जन्मकुंडली: लग्न से गिने गए बारह भाव, नौ ग्रह, चंद्रमा का नक्षत्र और उससे चलने वाली दशाएँ।",
        "tools": "राशि चक्र (डी1), नवांश जैसे वर्ग, विंशोत्तरी दशा, गोचर, योग और उपाय।",
        "used_for": "समय बताना। इस पृष्ठ की किसी भी अन्य पद्धति से अधिक, ज्योतिष से यही पूछा जाता है कि कब - और दशा "
                    "पद्धति ही वह ढाँचा है जो इस प्रश्न का उत्तर देने योग्य बनाती है।",
        "body": [
            "ज्योतिष भारतीय उपमहाद्वीप की ज्योतिष पद्धति है, जिसकी लिखित परंपरा बृहत् पराशर होरा शास्त्र, "
            "बृहज्जातक और फलदीपिका जैसे संस्कृत ग्रंथों से आज तक अटूट चली आ रही है। यही पद्धति इस साइट पर "
            "गणना की जाती है।",
            "पश्चिमी ज्योतिष से इसके दो बड़े अंतर हैं। पहला निरयन राशिचक्र: जहाँ पश्चिमी पद्धति संपात बिंदु से "
            "मापती है, जो खिसकता रहता है, वहीं ज्योतिष स्थिर नक्षत्रों से मापता है - और यही कारण है कि "
            "अख़बार में मेष बताया गया व्यक्ति कुंडली में अक्सर मीन निकलता है। दोनों में कोई ग़लत नहीं; वे दो "
            "अलग माप हैं।",
            "दूसरा अंतर दशा है। कुंडली एक स्थिर चित्र है, और उसे समय की शृंखला में बदलने के लिए हर परंपरा को "
            "कोई साधन चाहिए। जन्म के समय चंद्रमा जिस नक्षत्र में होता है, वहीं से विंशोत्तरी के 120 वर्ष नौ "
            "ग्रहों में बँटते हैं - इसलिए कुंडली से तिथियों वाली अवधियाँ निकलती हैं, केवल स्वभाव का वर्णन नहीं। "
            "ये अवधियाँ आगे अंतर्दशा और प्रत्यंतर्दशा में बँटती हैं।",
            "भाव लग्न से गिने जाते हैं - अर्थात् जन्म के समय पूर्व क्षितिज पर उदित राशि से - इसीलिए जन्म का "
            "समय इतना महत्वपूर्ण है। एक घंटे की चूक लग्न को लगभग आधी राशि खिसका देती है, और उसके साथ भाव पर "
            "आधारित हर कथन बदल जाता है।",
        ],
    },
    "western": {
        "name": "पश्चिमी (सायन) ज्योतिष",
        "zodiac_short": "सायन", "used_short": "स्वभाव",
        "zodiac": "सायन - ऋतुओं से बँधा हुआ। मेष का शून्य अंश मार्च का संपात है, चाहे नक्षत्र कहीं भी खिसक गए हों।",
        "reads": "जन्मकुंडली को स्वभाव और विकास के नक्शे की तरह: ग्रह, राशियाँ, भाव और ग्रहों के बीच के कोण।",
        "tools": "जन्मकुंडली, दृष्टि-कोण (aspects), गोचर, प्रोग्रेशन और सूर्य-वापसी कुंडली।",
        "used_for": "समझना, समय बताना नहीं। बीसवीं सदी में यह पद्धति बहुत हद तक मनोवैज्ञानिक हो गई और अधिकतर यह "
                    "बताती है कि व्यक्ति कौन है, न कि कब क्या होगा।",
        "body": [
            "पश्चिमी ज्योतिष और ज्योतिष की तकनीकी शब्दावली की जड़ एक ही हेलेनिस्टिक परंपरा में है - दोनों में "
            "बारह राशियाँ, सात शास्त्रीय ग्रह और भाव पद्धति इसी साझी विरासत से हैं - और फिर दोनों पंद्रह सौ "
            "वर्षों तक अलग-अलग विकसित हुईं।",
            "इसका राशिचक्र ऋतुओं से बँधा है: वर्ष मार्च संपात से आरंभ होता है, इसलिए सायन मेष एक ऋतु है, "
            "आकाश का कोई टुकड़ा नहीं। अयन चलन के कारण वह ऋतु अब मीन के तारों के सामने पड़ती है। पश्चिमी "
            "ज्योतिषी इससे अनजान नहीं हैं; उनका तर्क है कि उनके प्रतीकों का अर्थ ऋतु-चक्र से ही है।",
            "आधुनिक पश्चिमी कुंडली में तीन बाहरी ग्रह - यूरेनस, नेप्च्यून, प्लूटो - भी होते हैं, जिनका "
            "शास्त्रीय ज्योतिष में प्रयोग नहीं होता, और समय के लिए वह दशा के बजाय गोचर और प्रोग्रेशन पर "
            "निर्भर करती है, जिससे तिथि-विशेष के बजाय जीवन का एक दौर मिलता है।",
        ],
    },
    "chinese": {
        "name": "चीनी ज्योतिष",
        "zodiac_short": "पशु और तत्व चक्र", "used_short": "तत्व और दस-वर्षीय स्तंभ",
        "zodiac": "पश्चिमी अर्थ में कोई राशिचक्र नहीं। बारह पशुओं का चक्र, पाँच तत्वों के साथ मिलकर साठ वर्ष का चक्र।",
        "reads": "जन्म के वर्ष, मास, दिन और घंटे को आठ अक्षरों (बाज़ी, या चार स्तंभ) के रूप में।",
        "tools": "बाज़ी (चार स्तंभ), ज़ी वेई दोउ शू, पाँच तत्वों के उत्पादक और नियंत्रक चक्र, और समय के लिए भाग्य-स्तंभ।",
        "used_for": "लोकप्रिय प्रयोग में स्वभाव और मेल; गंभीर अभ्यास में जीवन में पाँच तत्वों का संतुलन और लगभग "
                    "दस वर्ष के भाग्य-स्तंभ।",
        "body": [
            "जिसे अधिकतर लोग चीनी ज्योतिष समझते हैं - आपके जन्म वर्ष का पशु - वह एक कहीं पुरानी पंचांग "
            "पद्धति की ऊपरी सतह है। पूरे पाठ में वर्ष का पशु आठ अक्षरों में से केवल एक है, और अकेले उसका "
            "उतना ही अर्थ है जितना सूर्य राशि का।",
            "बाज़ी पाठ जन्म के क्षण को चार जोड़ों में बदलता है और पूछता है कि पाँच तत्वों में कौन प्रबल है, "
            "कौन अनुपस्थित, और कुंडली को किसकी आवश्यकता है। यहाँ क्रांतिवृत्त पर बारह राशियों वाला कोई "
            "चक्र है ही नहीं; बारह की समानता संयोग है, संरचना की नहीं।",
            "चीनी नववर्ष हर साल अलग तिथि को - जनवरी के अंत से फ़रवरी के मध्य के बीच - पड़ता है, इसलिए जनवरी "
            "में जन्मा व्यक्ति अक्सर पिछले वर्ष के पशु का होता है। यही इस पद्धति की सबसे आम भूल है।",
        ],
    },
}

SYSTEMS_HI.update({
    "kp": {
        "name": "कृष्णमूर्ति पद्धति (केपी)",
        "zodiac_short": "निरयन, केपी अयनांश", "used_short": "हाँ या ना वाले प्रश्न",
        "zodiac": "निरयन, पर अपने ही अयनांश के साथ, जो लाहिड़ी से कुछ कलाएँ भिन्न है।",
        "reads": "पूरी राशि के बजाय भाव-संधि (cusp), और हर संधि का उप-स्वामी - नक्षत्र का विंशोत्तरी अनुपात में विभाजन।",
        "tools": "प्लेसिडस संधियाँ, नक्षत्र स्वामी और उप-स्वामी, कारक ग्रह, रूलिंग प्लैनेट्स, और 1 से 249 तक की "
                 "संख्या पर प्रश्न कुंडली।",
        "used_for": "हाँ या ना और सटीक समय। केपी इसी के लिए बनाई गई थी कि उत्तर में ज्योतिषी के विवेक की "
                    "गुंजाइश कम रहे।",
        "body": [
            "केपी बीसवीं सदी की पद्धति है, जिसे मद्रास में के. एस. कृष्णमूर्ति ने प्रस्तुत किया, और इसे ज्योतिष "
            "की प्रतिद्वंद्वी नहीं बल्कि उसका जानबूझकर किया गया संकुचन समझना चाहिए। इसका तर्क यह है कि "
            "शास्त्रीय पाठ में ज्योतिषी पर बहुत कुछ छोड़ दिया जाता है, और राशिचक्र का बारीक विभाजन - हर "
            "नक्षत्र के नौ असमान उप-भाग - वहाँ निश्चित उत्तर देता है जहाँ पूर्ण-राशि पद्धति चर्चा देती है।",
            "इसी से दो तकनीकी निर्णय निकलते हैं: भाव अब पूरी राशि नहीं बल्कि अंशों का निश्चित विस्तार है, और "
            "निर्णायक तत्व संधि का उप-स्वामी है। यह साइट केपी की गणना नहीं करती - इसका इंजन पूर्ण-राशि पर "
            "आधारित है, और संधि-आधारित पाठ अलग व्याख्या नहीं, अलग गणना है। जो केपी जानता है, उसके लिए यह "
            "कहना अनुमान परोसने से बेहतर है।",
        ],
    },
    "lal-kitab": {
        "name": "लाल किताब",
        "zodiac_short": "अपना ही ढाँचा", "used_short": "उपाय",
        "zodiac": "व्यवहार में निरयन, पर इसे राशिचक्र से अधिक अपना अलग ढाँचा कहना ठीक है - यहाँ भार भावों पर है, राशियों पर बहुत कम।",
        "reads": "स्थिर भावों वाली कुंडली, जिसमें ग्रहों की स्थिति अपने ही नियमों से पढ़ी जाती है, और खाली भावों "
                 "तथा सोए या अंधे माने गए ग्रहों पर विशेष ध्यान रहता है।",
        "tools": "अपना नियम-संग्रह, पितृ ऋण का विचार, और ऐसे उपाय जो मंत्र नहीं बल्कि ठोस क्रियाएँ हैं।",
        "used_for": "उपाय। लाल किताब की प्रसिद्धि लगभग पूरी तरह उसके सस्ते, ठोस और अक्सर अनोखे लगने वाले उपायों पर टिकी है।",
        "body": [
            "लाल किताब 1930 और 40 के दशक में पंजाब में प्रकाशित उर्दू ग्रंथों का समूह है, जिसके लेखक को लेकर "
            "स्वयं मतभेद है। यह ज्योतिष के ग्रह और भाव लेती है और फिर अलग राह पकड़ती है: ग्रह की राशि से कहीं "
            "अधिक उसका भाव मायने रखता है, और पाठ किसी मॉडल से निकाले जाने के बजाय सीधे नियम की तरह कहे जाते हैं।",
            "इसे जीवित इसके उपाय रखते हैं - किसी पशु को खिलाना, बहते जल में कुछ प्रवाहित करना, घर में कोई वस्तु "
            "रखना। कारण पर जो भी राय हो, यह ऐसी परंपरा है जिसने कभी अधिक पैसा नहीं माँगा। यहाँ इसकी गणना नहीं "
            "होती: इसके नियम इसके अपने ग्रंथों से आते हैं, और पराशरी ज्योतिष के लिए बना इंजन उन्हें निकाल नहीं "
            "सकता - बिना उन नियमों के लाल किताब का पाठ देना उसे गढ़ना होगा।",
        ],
    },
    "nadi": {
        "name": "नाड़ी ज्योतिष",
        "zodiac_short": "निरयन, या कोई नहीं", "used_short": "जीवन का वृत्तांत",
        "zodiac": "जहाँ कुंडली बनती है वहाँ निरयन; ताड़पत्र परंपरा में कोई राशिचक्र नहीं।",
        "reads": "ताड़पत्र परंपरा में कुंडली नहीं, बल्कि अंगूठे की छाप, जिससे उस व्यक्ति के लिए लिखे बताए गए "
                 "पत्तों का गट्ठर मिलाया जाता है। तकनीकी नाड़ी में राशि के बहुत बारीक विभाजन।",
        "tools": "ताड़पत्रों के गट्ठर और उन्हें मिलाने वाला पाठक; अथवा तकनीकी अर्थ में राशि के 150वें भाग वाले नाड़ी अंश।",
        "used_for": "ताड़पत्र रूप में नाम और पारिवारिक विवरण सहित जीवन का वृत्तांत; तकनीकी रूप में सूक्ष्म समय-निर्धारण।",
        "body": [
            "एक ही नाम के नीचे दो अलग चीज़ें हैं, और इन्हें मिला देना ही लोगों को भटकाता है। प्रसिद्ध रूप "
            "तमिलनाडु की ताड़पत्र परंपरा है, जिसमें पाठक आगंतुक के अंगूठे की छाप को सदियों पुराने बताए गए "
            "पत्ते से मिलाता है, जिसमें माता-पिता के नाम तक लिखे बताए जाते हैं।",
            "दूसरा रूप ज्योतिष के भीतर की वे विधियाँ हैं जो हर राशि को 150 भागों में बाँटती हैं, जहाँ जन्म समय "
            "के कुछ मिनट पाठ बदल देते हैं। गणना करने वाले पृष्ठ पर यह कहना आवश्यक है कि ताड़पत्र रूप की कोई "
            "गणना संभव नहीं - जाँचने को कुछ है ही नहीं, और जो बताया जाता है वह पूरी तरह सामने बैठे पाठक पर निर्भर है।",
        ],
    },
    "jaimini": {
        "name": "जैमिनी ज्योतिष",
        "zodiac_short": "निरयन", "used_short": "उसी कुंडली का दूसरा पाठ",
        "zodiac": "निरयन, पराशरी ज्योतिष जैसा ही - यह उसी के भीतर की शाखा है, अलग परंपरा नहीं।",
        "reads": "चर कारक - राशि के भीतर अंशों के क्रम से सात ग्रहों का क्रम, जिनमें से प्रत्येक आत्मा, माता या "
                 "जीवनसाथी जैसी भूमिका लेता है - और ग्रह के बजाय राशि आधारित दृष्टि।",
        "tools": "चर कारक, कारकांश, अरुढ़ पद और चर दशा पद्धतियाँ।",
        "used_for": "उसी कुंडली का दूसरा पाठ, प्रायः वहाँ जहाँ पराशरी विधि अस्पष्ट हो, और अपनी दशा पद्धतियों के लिए।",
        "body": [
            "जैमिनी का नाम जैमिनि ऋषि को समर्पित उपदेश सूत्रों से है, और यह ज्योतिष के बराबर नहीं बल्कि उसके "
            "भीतर बैठती है: वही कुंडली, अलग औज़ारों से पढ़ी हुई। सबसे प्रसिद्ध है चर कारक - अपनी राशि में सबसे "
            "अधिक अंश वाला ग्रह आत्मकारक बनता है, और शेष छह घटते क्रम में अपनी भूमिकाएँ लेते हैं।",
            "इसकी दृष्टि ग्रहों के बजाय राशियों के बीच चलती है और दशाएँ ग्रह के बजाय राशि आधारित हैं, इसलिए "
            "एक ही कुंडली के जैमिनी और विंशोत्तरी पाठ अलग वर्षों पर ज़ोर दे सकते हैं। दोनों का प्रयोग करने "
            "वाले उनके मेल को पुष्टि मानते हैं। चर कारक इस साइट की बनाई कुंडली से निकाले जा सकते हैं।",
        ],
    },
    "tajik": {
        "name": "ताजिक और वर्षफल (वार्षिक कुंडली)",
        "zodiac_short": "निरयन", "used_short": "एक वर्ष",
        "zodiac": "भारतीय अभ्यास में निरयन।",
        "reads": "वह कुंडली जो हर वर्ष सूर्य के जन्म-अंश पर लौटने के क्षण की होती है, और केवल उसी वर्ष के लिए पढ़ी जाती है।",
        "tools": "वर्ष कुंडली, मुंथा (जो वर्ष में एक राशि आगे बढ़ती है), वर्षेश, और ताजिक की सोलह दृष्टियाँ, जो "
                 "फ़ारसी-अरबी ज्योतिष से आई हैं।",
        "used_for": "एक बार में एक वर्ष। 'इस आने वाले वर्ष का क्या' पूछे जाने पर भारतीय ज्योतिषी यही बनाता है।",
        "body": [
            "ताजिक भारतीय ज्योतिष की फ़ारसी-अरबी परत है, जो तेरहवीं सदी से ज्योतिष में समाती गई और अब उसमें "
            "इतनी घुल चुकी है कि अधिकतर लोग इसे केवल वर्षफल के रूप में जानते हैं।",
            "इसकी विधि सूर्य-वापसी है: वह क्षण जब सूर्य जन्म के अंश पर लौटता है, जो जन्मदिन के एक-दो दिन के "
            "भीतर पड़ता है पर उसी दिन शायद ही। सच्चा वर्षफल 'आने वाले वर्ष के गोचर' से अलग गणना है, और जो "
            "रिपोर्ट वर्षफल कहे उसे सूर्य-वापसी करनी चाहिए, दूसरी चीज़ पर नया नाम नहीं लगाना चाहिए।",
        ],
    },
    "numerology": {
        "name": "अंक ज्योतिष (संबंधित विद्या, ज्योतिष नहीं)",
        "zodiac_short": "कोई नहीं", "used_short": "नाम और तिथियाँ",
        "zodiac": "कोई नहीं। यह जन्म तिथि और नाम के अक्षरों का प्रयोग करती है, आकाश का नहीं।",
        "reads": "जन्म तिथि से निकले अंक (मूलांक और भाग्यांक) और नाम से निकला अंक।",
        "tools": "अंकों का योग, नाम-अंक तालिकाएँ, और भारतीय परंपरा में नौ अंकों तथा नौ ग्रहों का संबंध।",
        "used_for": "नाम चुनना, वर्तनी बदलना, और स्वभाव का संक्षिप्त पाठ।",
        "body": [
            "अंक ज्योतिष को ज्योतिष के साथ इसलिए गिना जाता है कि प्रायः एक ही व्यक्ति दोनों करता है, और "
            "भारतीय अंक ज्योतिष अपने नौ अंकों को नौ ग्रहों से जोड़ती है - पर यह ज्योतिष नहीं है। इसमें कुछ भी "
            "आकाश से नहीं निकलता; इनपुट एक पंचांग में लिखी तिथि और एक लिपि में लिखा नाम है।",
            "यह बात इसके दावों की सीमा तय करती है: एक ही दिन पृथ्वी पर कहीं भी जन्मे दो व्यक्तियों के सभी अंक "
            "एक होंगे, जबकि उनकी कुंडलियाँ पूरे आकाश जितनी भिन्न होंगी।",
        ],
    },
    "palmistry": {
        "name": "हस्तरेखा (संबंधित विद्या, ज्योतिष नहीं)",
        "zodiac_short": "कोई नहीं", "used_short": "हाथ से स्वभाव",
        "zodiac": "कोई नहीं - पूरा इनपुट हाथ है, और आकाश में कुछ नहीं मापा जाता।",
        "reads": "हाथ की रेखाएँ, पर्वत और आकार।",
        "tools": "शास्त्रीय रेखाओं के नाम, ग्रहों के नाम वाले पर्वत, और हाथ के आकार का वर्गीकरण।",
        "used_for": "स्वभाव का पाठ, और भारतीय परंपरा में कुंडली के विरुद्ध एक जाँच।",
        "body": [
            "हस्तरेखा ज्योतिष की शब्दावली साझा करती है - इसके पर्वत ग्रहों के नाम पर हैं - और भारत में अक्सर "
            "दोनों एक ही व्यक्ति करता है, जहाँ हाथ को कुंडली पर दूसरी राय की तरह देखा जाता है। इसे यहाँ इसलिए "
            "रखा गया है कि ज्योतिष खोजने वाले प्रायः यही चाहते हैं, इसलिए नहीं कि यह उसकी शाखा है। इसकी गणना "
            "संभव नहीं और यह साइट इसे नहीं देती।",
        ],
    },
    "mayan": {
        "name": "माया ज्योतिष",
        "zodiac_short": "260 दिन का त्सोल्किन", "used_short": "दिन-गणना",
        "zodiac": "अपना ही: बीस दिन-चिह्नों और तेरह अंकों का 260 दिन का त्सोल्किन, और साथ में 365 दिन का हाब।",
        "reads": "पवित्र पंचांग में जन्म तिथि का दिन-चिह्न और अंक।",
        "tools": "त्सोल्किन, हाब, और ऐतिहासिक तिथियों के लिए लॉन्ग काउंट।",
        "used_for": "ग्वाटेमाला की जीवित माया परंपरा में दिन-गणना और स्वभाव; लोकप्रिय रूप में दिन-चिह्न का पाठ।",
        "body": [
            "मध्य अमेरिका की दिन-गणना एक वास्तविक और आज भी जीवित पंचांग परंपरा है, और यह ग्रहों पर आधारित है "
            "ही नहीं - 260 दिन के चक्र के पीछे कोई खगोलीय अवधि नहीं है, यद्यपि माया शुक्र का हिसाब अलग से बड़े "
            "ध्यान से रखते थे। इंटरनेट पर 'माया ज्योतिष' के नाम से जो चलता है, वह अधिकतर आधुनिक पुनर्रचना है।",
        ],
    },
    "celtic": {
        "name": "सेल्टिक वृक्ष ज्योतिष",
        "zodiac_short": "1948 का वृक्ष पंचांग", "used_short": "लोकप्रिय पाठ",
        "zodiac": "तेरह मास का वृक्ष पंचांग, जिसकी रचना बीसवीं सदी में हुई।",
        "reads": "जन्म तिथि को दिया गया एक वृक्ष।",
        "tools": "वृक्षों की वह सूची स्वयं।",
        "used_for": "लोकप्रिय स्वभाव-पाठ, लगभग हमेशा केवल जन्म तिथि से।",
        "body": [
            "इसका सीधा उत्तर बनता है: सेल्टिक वृक्ष ज्योतिष बीसवीं सदी की रचना है, जिसका स्रोत मुख्यतः रॉबर्ट "
            "ग्रेव्स की पुस्तक द व्हाइट गॉडेस (1948) है, जिसने एक वृक्ष पंचांग को प्राचीन ड्रुइड विद्या बताकर "
            "प्रस्तुत किया। उस काल के इतिहासकार इसका समर्थन नहीं करते। इसे यहाँ इसलिए रखा है कि इसे बहुत खोजा "
            "जाता है, और सही बताया है क्योंकि विकल्प उस दावे को दोहराना है जिसे हम ग़लत जानते हैं।",
        ],
    },
})


#: The Hindi sections and FAQ. The three honesty answers are translated with more care than anything
#: else here: "not scientifically established" must not soften into "विज्ञान अभी समझ नहीं पाया",
#: which is a different and dishonest claim - it implies the finding is pending rather than absent.
COPY_HI = {
    "systems_heading": "एक-एक करके, सभी पद्धतियाँ",
    "systems_intro": [
        "{systems} पद्धतियाँ आगे हैं, और साथ में वे {related} संबंधित विद्याएँ जिन्हें ज्योतिष खोजते समय लोग "
        "प्रायः इसी में गिनते हैं। हर एक बताती है कि वह कौन-सा राशिचक्र लेती है, क्या पढ़ती है, किन साधनों से "
        "काम करती है और किस लिए प्रयोग होती है - ताकि तुलना एक ही चार बिंदुओं पर हो, इस पर नहीं कि किसका "
        "वर्णन कितना अच्छा लिखा गया है।",
    ],
    "comparison_heading": "पद्धतियों की तुलना",
    "comparison_intro": [
        "वही चार बिंदु, आमने-सामने। इसमें 'सर्वश्रेष्ठ' नाम का कोई स्तंभ नहीं है, और यह जानबूझकर है - कारण "
        "नीचे प्रश्नोत्तर में दिया है।",
    ],
    "styles_heading": "भारतीय कुंडली के तीन रूप",
    "styles": [
        "भारत में एक ही कुंडली तीन अलग आकारों में बनाई जाती है, और अपरिचित रूप देखकर पाठक अक्सर समझता है कि "
        "यह कोई दूसरी पद्धति है। ऐसा नहीं है: ग्रह, राशियाँ और भाव वही रहते हैं, केवल आरेख बदलता है।",
        "उत्तर भारतीय कुंडली एक वर्ग है जिसमें विकर्ण खींचे होते हैं, जिससे बारह खाने बनते हैं। इसमें भाव "
        "स्थिर रहते हैं - पहला भाव सदा ऊपर बीच का खाना है - और राशि के अंक बदलते हैं। पहले भाव में लिखा अंक "
        "देखकर लग्न पता चलता है।",
        "दक्षिण भारतीय कुंडली बारह खानों की चौकोर पट्टी है। यहाँ राशियाँ स्थिर हैं - मेष सदा ऊपर की पंक्ति का "
        "दूसरा खाना - और भाव बदलते हैं, इसलिए लग्न वाले खाने पर एक रेखा खींच दी जाती है। तमिलनाडु, केरल, "
        "कर्नाटक और आंध्र में अधिकतर यही चलती है।",
        "पूर्व भारतीय कुंडली, जो मुख्यतः बंगाल, ओडिशा और असम में चलती है, वर्ग को त्रिकोण और आयत खानों में "
        "बाँटती है, जिसमें भाव उत्तर भारतीय रूप की तरह स्थिर रहते हैं पर पृष्ठ पर क्रम अलग होता है।",
        "यह साइट उत्तर भारतीय कुंडली बनाती है, हर भाव में राशि का अंक और उसमें बैठे ग्रहों के साथ। यदि आप "
        "दक्षिण भारतीय रूप के अभ्यस्त हैं, तो उसमें वही सूचना दूसरे क्रम में रखी होती है।",
    ],
    "choosing_heading": "आपको कौन-सी देखनी चाहिए?",
    "choosing": [
        "काम का प्रश्न यह नहीं है कि कौन-सी पद्धति सबसे सटीक है - यह कोई नहीं बता सकता - बल्कि यह कि आपके "
        "प्रश्न का उत्तर कौन देती है, और किसमें आपको कोई योग्य व्यक्ति मिल सकता है।",
        "यदि प्रश्न समय का है - विवाह कब, कठिन दौर कब तक, कौन-सा वर्ष अनुकूल - तो वैदिक ज्योतिष इसी प्रश्न पर "
        "बना है, और इस पृष्ठ की किसी भी पद्धति से उसकी दशा व्यवस्था अधिक विकसित है। यदि प्रश्न स्वयं के बारे "
        "में है - कोई बात बार-बार क्यों दोहराती है - तो आधुनिक पश्चिमी ज्योतिष ने पूरी सदी इसी पर लगाई है। "
        "किसी एक बात पर हाँ या ना चाहिए तो केपी इसी के लिए बनी, और सस्ता उपाय चाहिए तो लाल किताब इसी के लिए "
        "जानी जाती है।",
        "व्यावहारिक बात योग्यता की है। हर परंपरा में ध्यान से काम करने वाले भी हैं और लापरवाह भी, और उन दोनों "
        "का अंतर परंपराओं के आपसी अंतर से कहीं बड़ा है।",
    ],
}

FAQ_HI = (
    ("क्या ज्योतिष सच है?",
     "यह एक वास्तविक परंपरा है, जो हज़ारों वर्षों से निरंतर चली आ रही है, और इसके पीछे की गणनाएँ वास्तविक "
     "खगोल विज्ञान हैं। ग्रह मनुष्य के जीवन को प्रभावित करते हैं या नहीं, यह अलग प्रश्न है, और सच्चा उत्तर यह "
     "है कि यह सिद्ध नहीं हुआ है। ज्योतिष मार्गदर्शन और आत्मचिंतन के लिए प्रयोग होने वाली आस्था की पद्धति है; "
     "लोगों को यह अपने जीवन के बारे में सोचने में सचमुच उपयोगी लगती है, और यह दावा उसके प्रमाणित होने से अलग है।"),
    ("क्या ज्योतिष वैज्ञानिक है?",
     "नहीं, और यह ठीक-ठीक बताना ज़रूरी है कि क्यों। गणना वैज्ञानिक है - ग्रहों की स्थिति, गोचर और वापसी "
     "खगोल विज्ञान हैं, और हमारी गणनाएँ स्विस एफ़ेमेरिस से आती हैं, जो नासा के जेपीएल आँकड़ों पर आधारित है। "
     "व्याख्या वैज्ञानिक नहीं है: ज्योतिष के भविष्यकथन संबंधी दावे नियंत्रित अध्ययनों से सिद्ध नहीं हुए हैं, "
     "और जिन अध्ययनों ने ऐसा प्रभाव खोजा, उन्हें वह नहीं मिला। जो कोई ज्योतिष को वैज्ञानिक रूप से प्रमाणित "
     "बताकर बेचे, वह उसे ग़लत ढंग से पेश कर रहा है - हम यह पहले ही कह देना बेहतर समझते हैं।"),
    ("सबसे सटीक ज्योतिष कौन-सी है?",
     "हम किसी एक का नाम नहीं लेंगे, क्योंकि ऐसा कोई माप है ही नहीं जो उस उत्तर को सही ठहराए। परंपराओं की कोई "
     "नियंत्रित तुलना उपलब्ध नहीं है, और जो साइट अपनी ही पद्धति को सबसे सटीक घोषित करे वह सूचना नहीं, "
     "विज्ञापन दे रही है। इतना कहा जा सकता है कि कौन किस काम के लिए बनी: वैदिक समय के लिए, आधुनिक पश्चिमी "
     "स्वभाव और विकास के लिए, केपी हाँ-ना के प्रश्नों के लिए, चीनी बाज़ी जीवन में तत्वों के संतुलन के लिए। "
     "अपने प्रश्न के अनुसार चुनिए।"),
    ("वैदिक और पश्चिमी में मेरी राशि अलग क्यों आती है?",
     "क्योंकि दोनों राशिचक्र अलग बिंदु से मापे जाते हैं। पश्चिमी सायन राशिचक्र मार्च के संपात से आरंभ होता है; "
     "वैदिक निरयन राशिचक्र नक्षत्रों के बीच एक स्थिर बिंदु से। संपात नक्षत्रों के सापेक्ष हर 72 वर्ष में लगभग "
     "एक अंश खिसकता है - इसे अयन चलन कहते हैं - और अब दोनों के बीच लगभग 24 अंश का अंतर है। इसलिए किसी राशि के "
     "अंत के पास पड़ने वाला जन्मदिन दूसरी पद्धति में पिछली राशि में चला जाता है। कोई ग़लत नहीं है; ये दो अलग "
     "माप हैं और अपने-अपने भीतर संगत हैं।"),
    ("क्या जन्मकुंडली बदल सकती है?",
     "नहीं। जन्मकुंडली एक क्षण के आकाश का अभिलेख है, और वह क्षण बदलता नहीं। जो बदलता है वह आज का आकाश है - "
     "गोचर - और आप किस दशा में चल रहे हैं, इसीलिए एक ही कुंडली अलग-अलग समय पर अलग पाठ देती है। यदि पहले दिखाई "
     "गई कुंडली अब दिखाई गई से भिन्न है, तो कारण लगभग हमेशा जन्म समय, अयनांश या भाव पद्धति का अंतर होता है - "
     "कुंडली का बदलना नहीं।"),
    ("दशा क्या है, और वैदिक ज्योतिष उसे इतना महत्व क्यों देता है?",
     "दशा एक ग्रह के अधीन वर्षों की अवधि है। सबसे प्रचलित विंशोत्तरी पद्धति में 120 वर्ष नौ ग्रहों में बँटते "
     "हैं, और आरंभ कहाँ से हो यह जन्म के समय चंद्रमा के नक्षत्र से तय होता है। हर अवधि अंतर्दशा में और वह "
     "प्रत्यंतर्दशा में बँटती है, इसलिए कुंडली से सामान्य स्वभाव-वर्णन के बजाय तिथियों वाली अवधियाँ निकलती "
     "हैं। वैदिक ज्योतिष की समय बताने की प्रसिद्धि इसी व्यवस्था पर टिकी है।"),
    ("क्या साढ़े साती उतनी ही बुरी है जितनी बताई जाती है?",
     "साढ़े साती वह लगभग साढ़े सात वर्ष की अवधि है जब शनि जन्म चंद्र से पहले वाली राशि, चंद्र की अपनी राशि और "
     "उसके बाद वाली राशि से गुज़रता है। परंपरा इसे विनाशकारी नहीं, माँग करने वाला काल मानती है, और ग्रंथ "
     "लोकप्रिय कथनों से कहीं अधिक संयत हैं। यह अत्यंत सामान्य भी है - हर व्यक्ति को लगभग हर 30 वर्ष में आती "
     "है - और यह याद रखना तब काम आता है जब कोई महँगा उपाय तुरंत आवश्यक बताए।"),
    ("जुड़वाँ बच्चों के लिए ज्योतिष कैसे काम करता है?",
     "यह सबसे पुराना और सबसे मज़बूत प्रश्न है, और इसे टालने के बजाय सीधा उत्तर मिलना चाहिए। कुछ मिनटों के "
     "अंतर से जन्मे जुड़वाँ बच्चों की कुंडलियाँ लगभग एक जैसी होती हैं। परंपराएँ इसे अलग-अलग ढंग से लेती हैं - "
     "कुछ नाड़ी अंश जैसे बहुत बारीक विभाजन का सहारा लेती हैं, जहाँ कुछ मिनट पाठ बदल देते हैं, तो कुछ यह मानती "
     "हैं कि कुंडली साझी परिस्थितियाँ बताती है, एक जैसा जीवन नहीं। यह भविष्यकथन के दावों के विरुद्ध सबसे "
     "मज़बूत तर्कों में है, और इसे छिपाना बेईमानी होगी।"),
    ("क्या किसी पाठ के आधार पर निर्णय लेना ठीक है?",
     "इसे किसी भी अन्य सलाह की तरह लीजिए: अपनी परिस्थिति की अपनी समझ के साथ एक और विचार के रूप में। इस साइट "
     "का कोई पाठ - मुफ़्त हो या सशुल्क - बीमारी, मृत्यु, दुर्घटना या हानि का भविष्यकथन नहीं करता, और यहाँ "
     "कुछ भी चिकित्सीय, कानूनी या आर्थिक सलाह का विकल्प नहीं है। यदि कोई ज्योतिषी पहले डराए और फिर उसका "
     "निवारण बेचे, तो वह परंपरा नहीं, बिक्री की तरकीब है।"),
)

#: The figure labels in Hindi. Sign and graha names are NOT here - the renderer reads those from the
#: engine's Devanagari column, which is also what the charts on every other page print.
FIG_LABELS_HI = {
    "precession": {"cycle": "25,772 वर्ष में एक चक्कर", "rate": "लगभग 72 वर्ष में एक अंश"},
    "chart-from-birth": {"date": "जन्म तिथि", "time": "जन्म समय", "place": "जन्म स्थान",
                         "chart": "जन्मकुंडली", "lagna": "लग्न"},
    "houses-from-lagna": {"lagna": "प्रथम भाव"},
    "dasha-timeline": {"maha": "महादशा (वर्ष)", "antar": "एक अवधि के भीतर अंतर्दशाएँ"},
    "chart-styles": {"north": "उत्तर भारतीय", "south": "दक्षिण भारतीय", "east": "पूर्व भारतीय"},
    "transit-over-moon": {"moon": "जन्म चंद्र", "saturn": "शनि का मार्ग", "crossing": "संक्रमण"},
    "sade-sati": {"before": "पहले वाली राशि", "moon": "चंद्र की राशि", "after": "बाद वाली राशि",
                  "span": "लगभग साढ़े सात वर्ष", "saturn": "शनि इस दिशा में चलता है"},
    "bazi-pillars": {"year": "वर्ष", "month": "मास", "day": "दिन", "hour": "घंटा",
                     "stem": "स्तंभ", "branch": "शाखा", "eight": "कुल आठ अक्षर"},
    "tzolkin": {"thirteen": "13 अंक", "twenty": "20 दिन-चिह्न", "cycle": "260 दिन"},
    "aspects": {"sextile": "षष्ठांश", "square": "केंद्र दृष्टि", "trine": "त्रिकोण",
                "opposition": "सम्मुख"},
    "systems-map": {"babylon": "बेबिलोनियन शकुन ज्योतिष", "hellenistic": "हेलेनिस्टिक संश्लेषण",
                    "india": "भारत", "west": "यूनानी-रोमन जगत", "arabic": "फ़ारसी-अरबी",
                    "tajik": "ताजिक / वर्षफल", "jyotish": "ज्योतिष", "china": "चीन",
                    "maya": "मध्य अमेरिका"},
}




#: CAPTIONS AND ALT TEXT PER LANGUAGE, as (caption, alt). IMAGES_EN carries the English pair and the
#: section; this carries the translations. Without it the Hindi page would have drawn Devanagari
#: labels inside each figure and then captioned it in English - the exact half-translated page the
#: language gate exists to prevent, and one that no word count would have caught.
FIG_TEXT = {
    "hi": {
        "zodiac-wheel": (
            "बारह राशियाँ, क्रम में, और हर राशि का स्वामी ग्रह।",
            "एक वृत्त बारह बराबर भागों में बँटा है, हर भाग पर मेष से मीन तक एक राशि और उसके स्वामी ग्रह का नाम।"),
        "sidereal-vs-tropical": (
            "वही आकाश, दो तरह से मापा हुआ। बाहरी वलय सायन राशिचक्र है, जो मार्च के संपात से आरंभ होता है; "
            "भीतरी वलय निरयन राशिचक्र है, जो नक्षत्रों के बीच एक स्थिर बिंदु से आरंभ होता है। दोनों के बीच का "
            "अंतर अयनांश है, इस समय लगभग 24 अंश।",
            "बारह राशियों के दो संकेंद्रित वलय, एक-दूसरे से लगभग 24 अंश घुमे हुए, और यह अंतर अयनांश के रूप में अंकित।"),
        "precession": (
            "दोनों राशिचक्र अलग क्यों होते जाते हैं: पृथ्वी का अक्ष 25,772 वर्ष में एक धीमा चक्कर पूरा करता "
            "है, इसलिए संपात नक्षत्रों के सापेक्ष हर 72 वर्ष में लगभग एक अंश खिसक जाता है।",
            "पृथ्वी के झुके हुए अक्ष का एक शंकु बनाता हुआ चित्र, जिसमें संपात बिंदु क्रांतिवृत्त पर खिसकता दिखाया गया है।"),
        "chart-from-birth": (
            "जन्मकुंडली किससे बनती है: तिथि, समय और स्थान से ग्रहों की स्थिति, लग्न और बारह भाव निकलते हैं।",
            "तीन इनपुट - तिथि, समय, स्थान - से कुंडली तक जाता प्रवाह, जिसमें पूर्व क्षितिज पर उदित लग्न अंकित है।"),
        "houses-from-lagna": (
            "भाव लग्न से गिने जाते हैं, इसीलिए जन्म समय मायने रखता है: लग्न लगभग हर दो घंटे में एक राशि बदलता है।",
            "एक कुंडली जिसमें प्रथम भाव ऊपर बीच में अंकित है और शेष भाव उससे आगे क्रम में गिने गए हैं।"),
        "dasha-timeline": (
            "विंशोत्तरी दशा की समय-रेखा: 120 वर्ष नौ ग्रहों में बँटे हुए, और हर अवधि आगे अंतर्दशाओं में।",
            "नौ रंगीन खंडों की एक आड़ी पट्टी, जिनकी लंबाई असमान है, और वर्तमान खंड नीचे अपनी उप-अवधियों में खुला हुआ।"),
        "chart-styles": (
            "एक ही कुंडली तीन रूपों में: उत्तर भारतीय, दक्षिण भारतीय और पूर्व भारतीय। तीनों में ग्रह और भाव एक ही हैं।",
            "तीन चौकोर कुंडली आरेख साथ-साथ - विकर्णों वाला वर्ग, बारह खानों की पट्टी, और त्रिकोण खानों वाला वर्ग - "
            "तीनों में वही स्थितियाँ।"),
        "transit-over-moon": (
            "गोचर, जिससे स्थिर कुंडली से तिथियाँ निकलती हैं: शनि का जन्म चंद्र के अंश से गुज़रना।",
            "राशिचक्र का एक चाप जिसमें जन्म चंद्र एक अंश पर स्थिर है और शनि का मार्ग उसे काटता है, काटने की तिथियाँ अंकित।"),
        "sade-sati": (
            "साढ़े साती: शनि जन्म चंद्र से पहले वाली राशि, चंद्र की अपनी राशि और उसके बाद वाली राशि में लगभग "
            "साढ़े सात वर्ष बिताता है।",
            "तीन सटी हुई राशियाँ छायांकित, बीच वाली में जन्म चंद्र, और शनि का मार्ग तीनों से होकर जाता हुआ।"),
        "bazi-pillars": (
            "चीनी बाज़ी के चार स्तंभ: वर्ष, मास, दिन और घंटा, हर एक में एक स्तंभ और एक शाखा - वही आठ अक्षर "
            "जिन पर पाठ टिका है।",
            "चार खड़े स्तंभ, हर एक में दो खाने, वर्ष, मास, दिन और घंटा नाम के, और हर एक के पास एक तत्व अंकित।"),
        "tzolkin": (
            "मध्य अमेरिका का त्सोल्किन: तेरह अंक और बीस दिन-चिह्न एक-दूसरे के सामने घूमते हुए, हर 260 दिन में दोहराव।",
            "दो जुड़े हुए दंतचक्र, एक में तेरह दाँत और दूसरे में बीस, जो मिलकर 260 दिन का चक्र बनाते हैं।"),
        "aspects": (
            "पश्चिमी दृष्टि-कोण: ग्रहों के बीच वे कोण जिन्हें तनाव या सहजता के रूप में पढ़ा जाता है।",
            "एक वृत्त जिसमें 60, 90, 120 और 180 अंश पर जीवाएँ खिंची हैं, हर एक पर उसके कोण का नाम अंकित।"),
        "systems-map": (
            "परंपराएँ आपस में कैसे जुड़ी हैं: बेबिलोनियन अभिलेख, हेलेनिस्टिक संश्लेषण, और उससे निकली शाखाएँ।",
            "मेसोपोटामिया के शकुन ज्योतिष से हेलेनिस्टिक मिस्र होते हुए भारतीय, पश्चिमी और फ़ारसी-अरबी धाराओं तक "
            "जाता एक शाखा-चित्र, जिसमें चीनी और मध्य अमेरिकी परंपराएँ अलग मूल के रूप में दिखाई गई हैं।"),
    },
}


#: THE MARATHI SYSTEMS. Written as Marathi rather than as Hindi in the same script - the verb forms,
#: the postpositions and several terms differ, and a Marathi reader can tell within a sentence. The
#: proprietor has raised Marathi quality before, and the cause that time was our own data rather
#: than the model, so this is written out rather than transliterated.
SYSTEMS_MR = {
    "vedic": {
        "name": "वैदिक ज्योतिष (ज्योतिषशास्त्र)",
        "zodiac_short": "निरयन", "used_short": "काळ",
        "zodiac": "निरयन - स्थिर नक्षत्रांवरून मोजले जाणारे, ज्यात अयनांश (सामान्यतः लाहिरी) वजा केला जातो.",
        "reads": "संपूर्ण जन्मकुंडली: लग्नापासून मोजलेली बारा भावे, नऊ ग्रह, चंद्राचे नक्षत्र आणि त्यापासून चालणाऱ्या दशा.",
        "tools": "राशी कुंडली (डी१), नवांशासारख्या वर्गकुंडल्या, विंशोत्तरी दशा, गोचर, योग आणि उपाय.",
        "used_for": "काळ सांगणे. या पानावरील कोणत्याही पद्धतीपेक्षा ज्योतिषाला हाच प्रश्न विचारला जातो की "
                    "केव्हा - आणि दशापद्धती हीच ती चौकट आहे जी या प्रश्नाचे उत्तर देणे शक्य करते.",
        "body": [
            "ज्योतिष ही भारतीय उपखंडातील ज्योतिषपद्धती आहे, जिची लिखित परंपरा बृहत्पराशर होराशास्त्र, "
            "बृहज्जातक आणि फलदीपिका या संस्कृत ग्रंथांपासून आजपर्यंत अखंड चालत आली आहे. याच पद्धतीची गणना "
            "या संकेतस्थळावर होते.",
            "पाश्चात्त्य ज्योतिषापेक्षा याचे दोन मोठे फरक आहेत. पहिला निरयन राशिचक्र: पाश्चात्त्य पद्धत "
            "संपातबिंदूपासून मोजते, जो सरकत राहतो, तर ज्योतिष स्थिर नक्षत्रांपासून मोजते - म्हणूनच "
            "वर्तमानपत्रात मेष सांगितलेली व्यक्ती कुंडलीत बहुधा मीन निघते. दोन्हींपैकी कोणतीही चुकीची नाही; "
            "त्या दोन वेगळ्या मोजमापी आहेत.",
            "दुसरा फरक दशेचा. कुंडली हे स्थिर चित्र आहे, आणि ते काळाच्या साखळीत बदलण्यासाठी प्रत्येक "
            "परंपरेला काहीतरी साधन लागते. जन्माच्या वेळी चंद्र ज्या नक्षत्रात असतो तेथूनच विंशोत्तरीची १२० "
            "वर्षे नऊ ग्रहांत वाटली जातात - त्यामुळे कुंडलीतून तारखांसह कालखंड मिळतात, केवळ स्वभावाचे वर्णन "
            "नाही. हे कालखंड पुढे अंतर्दशा व प्रत्यंतर्दशांत विभागले जातात.",
            "भावे लग्नापासून मोजली जातात - म्हणजे जन्माच्या वेळी पूर्व क्षितिजावर उगवलेल्या राशीपासून - "
            "म्हणूनच जन्मवेळ इतकी महत्त्वाची आहे. एका तासाची चूक लग्न जवळपास अर्धी रास सरकवते, आणि त्यासोबत "
            "भावांवर आधारित प्रत्येक विधान बदलते.",
        ],
    },
    "western": {
        "name": "पाश्चात्त्य (सायन) ज्योतिष",
        "zodiac_short": "सायन", "used_short": "स्वभाव",
        "zodiac": "सायन - ऋतूंशी बांधलेले. मेषेचा शून्य अंश म्हणजे मार्चमधील संपात, नक्षत्रे कुठेही सरकली असली तरी.",
        "reads": "जन्मकुंडलीला स्वभाव आणि वाटचालीचा नकाशा म्हणून: ग्रह, राशी, भावे आणि ग्रहांमधील कोन.",
        "tools": "जन्मकुंडली, कोनदृष्टी (aspects), गोचर, प्रोग्रेशन आणि सूर्यपरतीची कुंडली.",
        "used_for": "समजून घेणे, काळ सांगणे नव्हे. विसाव्या शतकात ही पद्धत बरीचशी मानसशास्त्रीय झाली आणि "
                    "व्यक्ती कोण आहे हे सांगते, केव्हा काय होईल हे नाही.",
        "body": [
            "पाश्चात्त्य ज्योतिष आणि ज्योतिषाच्या तांत्रिक शब्दसंग्रहाचे मूळ एकाच हेलेनिस्टिक परंपरेत आहे - "
            "दोन्हींत बारा राशी, सात शास्त्रीय ग्रह आणि भावपद्धती याच सामायिक वारशातून आली आहे - आणि नंतर "
            "दोन्ही पंधराशे वर्षे स्वतंत्रपणे वाढल्या.",
            "याचे राशिचक्र ऋतूंशी बांधलेले आहे: वर्ष मार्चमधील संपातापासून सुरू होते, त्यामुळे सायन मेष हा "
            "एक ऋतू आहे, आकाशाचा तुकडा नव्हे. अयनचलनामुळे तो ऋतू आता मीनेच्या ताऱ्यांसमोर येतो. पाश्चात्त्य "
            "ज्योतिषी याबाबत अनभिज्ञ नाहीत; त्यांचे म्हणणे असे की त्यांच्या प्रतीकांचा अर्थ ऋतुचक्रातूनच येतो.",
            "आधुनिक पाश्चात्त्य कुंडलीत युरेनस, नेपच्यून आणि प्लूटो हे तीन बाह्य ग्रहही असतात, जे शास्त्रीय "
            "ज्योतिषात वापरले जात नाहीत; आणि काळासाठी ती दशेऐवजी गोचर व प्रोग्रेशनवर अवलंबून असते, त्यामुळे "
            "विशिष्ट तारखेऐवजी आयुष्याचा एक टप्पा मिळतो.",
        ],
    },
    "chinese": {
        "name": "चिनी ज्योतिष",
        "zodiac_short": "प्राणी व तत्त्वचक्र", "used_short": "तत्त्वे व दशवार्षिक स्तंभ",
        "zodiac": "पाश्चात्त्य अर्थाने राशिचक्र नाहीच. बारा प्राण्यांचे चक्र, पाच तत्त्वांसह मिळून साठ वर्षांचे चक्र.",
        "reads": "जन्माचे वर्ष, महिना, दिवस आणि तास आठ अक्षरांच्या (बाझी, म्हणजे चार स्तंभ) रूपात.",
        "tools": "बाझी (चार स्तंभ), झी वेई दोउ शू, पाच तत्त्वांची उत्पादक व नियंत्रक चक्रे, आणि काळासाठी भाग्यस्तंभ.",
        "used_for": "लोकप्रिय वापरात स्वभाव व जुळणी; गंभीर अभ्यासात आयुष्यातील पाच तत्त्वांचा समतोल आणि "
                    "सुमारे दहा वर्षांचे भाग्यस्तंभ.",
        "body": [
            "बहुतेकांना चिनी ज्योतिष म्हणजे जन्मवर्षाचा प्राणी एवढेच माहीत असते - ती एका कितीतरी जुन्या "
            "पंचांगपद्धतीची वरची पातळी आहे. संपूर्ण वाचनात वर्षाचा प्राणी आठ अक्षरांपैकी केवळ एक असतो, आणि "
            "एकट्याने त्याचा अर्थ सूर्यराशीइतकाच.",
            "बाझी वाचन जन्माचा क्षण चार जोड्यांत बदलते आणि विचारते की पाच तत्त्वांपैकी कोणते प्रबळ आहे, कोणते "
            "अनुपस्थित, आणि कुंडलीला कशाची गरज आहे. इथे क्रांतिवृत्तावर बारा राशींचे चक्र मुळातच नाही; बाराची "
            "समानता हा योगायोग आहे, रचनेचा नाही.",
            "चिनी नववर्ष दरवर्षी वेगळ्या तारखेला - जानेवारीच्या शेवटापासून फेब्रुवारीच्या मध्यापर्यंत - येते, "
            "त्यामुळे जानेवारीत जन्मलेली व्यक्ती बहुधा मागील वर्षाच्या प्राण्याची असते. हीच या पद्धतीतील "
            "सर्वात सामान्य चूक आहे.",
        ],
    },
}

SYSTEMS_MR.update({
    "kp": {
        "name": "कृष्णमूर्ती पद्धती (केपी)",
        "zodiac_short": "निरयन, केपी अयनांश", "used_short": "होय-नाही प्रश्न",
        "zodiac": "निरयन, पण स्वतःच्या अयनांशासह, जो लाहिरीपेक्षा काही कला वेगळा आहे.",
        "reads": "संपूर्ण राशीऐवजी भावसंधी (cusp), आणि प्रत्येक संधीचा उपस्वामी - नक्षत्राची विंशोत्तरी "
                 "प्रमाणातील विभागणी.",
        "tools": "प्लासिडस संधी, नक्षत्रस्वामी व उपस्वामी, कारक ग्रह, रूलिंग प्लॅनेट्स, आणि १ ते २४९ मधील "
                 "संख्येवर प्रश्नकुंडली.",
        "used_for": "होय किंवा नाही, आणि नेमका काळ. ज्योतिषाच्या विवेकावर कमीत कमी सोडावे म्हणूनच केपी बनवली गेली.",
        "body": [
            "केपी ही विसाव्या शतकातील पद्धत असून ती मद्रासमध्ये के. एस. कृष्णमूर्ती यांनी मांडली. तिला "
            "ज्योतिषाची प्रतिस्पर्धी न मानता ज्योतिषाचे मुद्दाम केलेले संकुचन मानणे योग्य ठरते. तिचा युक्तिवाद "
            "असा की शास्त्रीय वाचनात ज्योतिषावर खूप काही सोडले जाते, आणि राशिचक्राची बारीक विभागणी - प्रत्येक "
            "नक्षत्राचे नऊ असमान उपभाग - जिथे पूर्णराशी पद्धत चर्चा देते तिथे निश्चित उत्तर देते.",
            "यातून दोन तांत्रिक निर्णय निघतात: भाव आता पूर्ण रास नसून अंशांचा ठरावीक विस्तार असतो, आणि "
            "निर्णायक घटक संधीचा उपस्वामी असतो. हे संकेतस्थळ केपीची गणना करत नाही - याचे इंजिन पूर्णराशीवर "
            "आधारित आहे, आणि संधीवर आधारित वाचन ही वेगळी व्याख्या नसून वेगळी गणना आहे. ज्याला केपी माहीत आहे "
            "त्याच्यासाठी हे स्पष्ट सांगणे अंदाज देण्यापेक्षा उपयोगी आहे.",
        ],
    },
    "lal-kitab": {
        "name": "लाल किताब",
        "zodiac_short": "स्वतःची चौकट", "used_short": "उपाय",
        "zodiac": "व्यवहारात निरयन, पण हिला राशिचक्रापेक्षा स्वतंत्र चौकट म्हणणे अधिक योग्य - इथे भार भावांवर आहे, राशींवर फार कमी.",
        "reads": "स्थिर भावांची कुंडली, जिच्यात ग्रहांची स्थिती स्वतःच्या नियमांनी वाचली जाते, आणि रिकाम्या "
                 "भावांकडे व झोपलेल्या किंवा आंधळ्या मानलेल्या ग्रहांकडे विशेष लक्ष दिले जाते.",
        "tools": "स्वतःचा नियमसंग्रह, पितृऋणाची मांडणी, आणि मंत्र नसून ठोस कृती असणारे उपाय.",
        "used_for": "उपाय. लाल किताबची कीर्ती जवळपास पूर्णपणे तिच्या स्वस्त, ठोस आणि अनेकदा विचित्र वाटणाऱ्या उपायांवर आहे.",
        "body": [
            "लाल किताब म्हणजे १९३० आणि ४० च्या दशकांत पंजाबमध्ये प्रसिद्ध झालेले उर्दू ग्रंथ, ज्यांच्या "
            "लेखकाबद्दलच मतभेद आहेत. ती ज्योतिषातील ग्रह व भावे घेते आणि नंतर वेगळी वाट धरते: ग्रहाच्या "
            "राशीपेक्षा त्याचे भाव कितीतरी अधिक महत्त्वाचे ठरते, आणि वाचने एखाद्या प्रतिमानातून काढण्याऐवजी "
            "थेट नियमासारखी सांगितली जातात.",
            "तिला जिवंत ठेवतात ते तिचे उपाय - एखाद्या प्राण्याला खाऊ घालणे, वाहत्या पाण्यात काहीतरी सोडणे, "
            "घरात एखादी वस्तू ठेवणे. कारणाबद्दल कोणतेही मत असो, ही परंपरा कधीही फारसे पैसे मागत नाही. इथे "
            "तिची गणना होत नाही: तिचे नियम तिच्याच ग्रंथांतून येतात, आणि पराशरी ज्योतिषासाठी बनलेले इंजिन ते "
            "काढू शकत नाही - त्या नियमांशिवाय लाल किताबचे वाचन देणे म्हणजे ते रचणे.",
        ],
    },
    "nadi": {
        "name": "नाडी ज्योतिष",
        "zodiac_short": "निरयन, किंवा काहीच नाही", "used_short": "आयुष्याची कहाणी",
        "zodiac": "जिथे कुंडली मांडली जाते तिथे निरयन; ताडपत्र परंपरेत राशिचक्र नाहीच.",
        "reads": "ताडपत्र परंपरेत कुंडली नव्हे, तर अंगठ्याचा ठसा, ज्यावरून त्या व्यक्तीसाठी लिहिलेला सांगितला "
                 "जाणारा पानांचा गठ्ठा जुळवला जातो. तांत्रिक नाडीत राशीची अतिशय बारीक विभागणी.",
        "tools": "ताडपत्रांचे गठ्ठे आणि ते जुळवणारा वाचक; किंवा तांत्रिक अर्थाने राशीच्या १५०व्या भागाचे नाडीअंश.",
        "used_for": "ताडपत्र रूपात नावांसह व कौटुंबिक तपशिलांसह आयुष्याची कहाणी; तांत्रिक रूपात सूक्ष्म काळनिर्णय.",
        "body": [
            "एकाच नावाखाली दोन वेगळ्या गोष्टी आहेत, आणि त्यांची गल्लत होणे हेच लोकांची दिशाभूल करते. प्रसिद्ध "
            "रूप म्हणजे तमिळनाडूची ताडपत्र परंपरा, जिच्यात वाचक येणाऱ्याच्या अंगठ्याचा ठसा शतकांपूर्वी "
            "लिहिलेल्या सांगितल्या जाणाऱ्या पानाशी जुळवतो, ज्यात आईवडिलांची नावेही लिहिलेली असल्याचे सांगितले जाते.",
            "दुसरे रूप म्हणजे ज्योतिषातीलच त्या पद्धती ज्या प्रत्येक राशीचे १५० भाग करतात, जिथे जन्मवेळेची काही "
            "मिनिटे वाचन बदलतात. गणना करणाऱ्या पानावर हे स्पष्ट सांगणे आवश्यक आहे की ताडपत्र रूपाची गणना "
            "करताच येत नाही - तपासण्यासारखे काहीच नसते, आणि जे सांगितले जाते ते पूर्णपणे समोरच्या वाचकावर अवलंबून असते.",
        ],
    },
    "jaimini": {
        "name": "जैमिनी ज्योतिष",
        "zodiac_short": "निरयन", "used_short": "त्याच कुंडलीचे दुसरे वाचन",
        "zodiac": "निरयन, पराशरी ज्योतिषासारखेच - ही त्याच्यातीलच एक शाखा आहे, वेगळी परंपरा नव्हे.",
        "reads": "चर कारक - राशीतील अंशांच्या क्रमाने सात ग्रहांची मांडणी, ज्यात प्रत्येकाला आत्मा, माता किंवा "
                 "जोडीदार अशी भूमिका मिळते - आणि ग्रहांऐवजी राशींमधील दृष्टी.",
        "tools": "चर कारक, कारकांश, आरूढ पदे आणि चर दशापद्धती.",
        "used_for": "त्याच कुंडलीचे दुसरे वाचन, विशेषतः जिथे पराशरी पद्धत संदिग्ध असते, आणि स्वतःच्या दशापद्धतींसाठी.",
        "body": [
            "जैमिनीचे नाव जैमिनी ऋषींना समर्पित उपदेशसूत्रांवरून आले आहे, आणि ती ज्योतिषाच्या बरोबरीने नव्हे "
            "तर त्याच्या आतच बसते: तीच कुंडली, वेगळ्या साधनांनी वाचलेली. सर्वात प्रसिद्ध म्हणजे चर कारक - "
            "स्वतःच्या राशीत सर्वाधिक अंश असलेला ग्रह आत्मकारक होतो, आणि उरलेले सहा उतरत्या क्रमाने आपापल्या "
            "भूमिका घेतात.",
            "तिची दृष्टी ग्रहांऐवजी राशींमध्ये चालते आणि दशा ग्रहाऐवजी राशीवर आधारित असतात, त्यामुळे एकाच "
            "कुंडलीची जैमिनी व विंशोत्तरी वाचने वेगळ्या वर्षांवर भर देऊ शकतात. दोन्ही वापरणारे त्यांच्या "
            "जुळणीला पुष्टी मानतात. चर कारक या संकेतस्थळाने मांडलेल्या कुंडलीतून काढता येतात.",
        ],
    },
    "tajik": {
        "name": "ताजिक आणि वर्षफल (वार्षिक कुंडली)",
        "zodiac_short": "निरयन", "used_short": "एक वर्ष",
        "zodiac": "भारतीय वापरात निरयन.",
        "reads": "दरवर्षी सूर्य जन्मअंशावर परत येतो त्या क्षणाची कुंडली, जी केवळ त्याच वर्षासाठी वाचली जाते.",
        "tools": "वर्षकुंडली, मुंथा (जी वर्षाला एक रास पुढे सरकते), वर्षेश, आणि ताजिकच्या सोळा दृष्टी, ज्या "
                 "पर्शियन-अरबी ज्योतिषातून आल्या आहेत.",
        "used_for": "एका वेळी एक वर्ष. 'या येणाऱ्या वर्षाचे काय' असे विचारल्यावर भारतीय ज्योतिषी हेच मांडतो.",
        "body": [
            "ताजिक हा भारतीय ज्योतिषाचा पर्शियन-अरबी थर आहे, जो तेराव्या शतकापासून ज्योतिषात मिसळत गेला आणि "
            "आता इतका एकरूप झाला आहे की बहुतेकांना तो केवळ वर्षफल म्हणूनच माहीत आहे.",
            "तिची पद्धत सूर्यपरती आहे: सूर्य जन्माच्या अंशावर परत येतो तो क्षण, जो वाढदिवसाच्या एक-दोन "
            "दिवसांत येतो पण त्याच दिवशी क्वचितच. खरे वर्षफल हे 'येणाऱ्या वर्षाचे गोचर' यापेक्षा वेगळी गणना "
            "आहे, आणि जो अहवाल वर्षफल म्हणतो त्याने सूर्यपरती मांडली पाहिजे, दुसऱ्याच गोष्टीला नवे नाव देऊ नये.",
        ],
    },
    "numerology": {
        "name": "अंकज्योतिष (संबंधित विद्या, ज्योतिष नव्हे)",
        "zodiac_short": "काहीच नाही", "used_short": "नावे व तारखा",
        "zodiac": "काहीच नाही. ती जन्मतारीख आणि नावाची अक्षरे वापरते, आकाश नव्हे.",
        "reads": "जन्मतारखेतून निघणारे अंक (मूलांक व भाग्यांक) आणि नावातून निघणारा अंक.",
        "tools": "अंकांची बेरीज, नाव-अंक तक्ते, आणि भारतीय परंपरेत नऊ अंक व नऊ ग्रह यांतील संबंध.",
        "used_for": "नाव निवडणे, स्पेलिंग बदलणे, आणि स्वभावाचे थोडक्यात वाचन.",
        "body": [
            "अंकज्योतिष ज्योतिषासोबत मोजले जाते कारण बहुधा एकच व्यक्ती दोन्ही करते, आणि भारतीय अंकज्योतिष "
            "आपले नऊ अंक नऊ ग्रहांशी जोडते - पण ते ज्योतिष नव्हे. त्यात काहीही आकाशातून येत नाही; इनपुट "
            "म्हणजे पंचांगात लिहिलेली तारीख आणि लिपीत लिहिलेले नाव.",
            "यावरून तिच्या दाव्यांची मर्यादा ठरते: एकाच दिवशी पृथ्वीवर कुठेही जन्मलेल्या दोघांचे सर्व अंक "
            "सारखेच असतील, तर त्यांच्या कुंडल्या संपूर्ण आकाशाइतक्या वेगळ्या असतील.",
        ],
    },
    "palmistry": {
        "name": "हस्तसामुद्रिक (संबंधित विद्या, ज्योतिष नव्हे)",
        "zodiac_short": "काहीच नाही", "used_short": "हातावरून स्वभाव",
        "zodiac": "काहीच नाही - संपूर्ण इनपुट हात आहे, आणि आकाशात काहीच मोजले जात नाही.",
        "reads": "हातावरील रेषा, पर्वत आणि हाताचा आकार.",
        "tools": "शास्त्रीय रेषांची नावे, ग्रहांच्या नावांचे पर्वत, आणि हाताच्या आकाराचे वर्गीकरण.",
        "used_for": "स्वभावाचे वाचन, आणि भारतीय परंपरेत कुंडलीविरुद्ध एक तपासणी.",
        "body": [
            "हस्तसामुद्रिक ज्योतिषाचा शब्दसंग्रह वापरते - तिचे पर्वत ग्रहांच्या नावांचे आहेत - आणि भारतात "
            "अनेकदा दोन्ही एकच व्यक्ती करते, जिथे हाताकडे कुंडलीवरील दुसरे मत म्हणून पाहिले जाते. ती इथे "
            "दिली आहे कारण ज्योतिष शोधणाऱ्यांना अनेकदा हेच अभिप्रेत असते, ती ज्योतिषाची शाखा आहे म्हणून "
            "नव्हे. तिची गणना शक्य नाही आणि हे संकेतस्थळ ती देत नाही.",
        ],
    },
    "mayan": {
        "name": "माया ज्योतिष",
        "zodiac_short": "२६० दिवसांचे त्सोल्किन", "used_short": "दिवसगणना",
        "zodiac": "स्वतःचेच: वीस दिवसचिन्हे व तेरा अंकांचे २६० दिवसांचे त्सोल्किन, आणि सोबत ३६५ दिवसांचे हाब.",
        "reads": "पवित्र पंचांगातील जन्मतारखेचे दिवसचिन्ह आणि अंक.",
        "tools": "त्सोल्किन, हाब, आणि ऐतिहासिक तारखांसाठी लाँग काउंट.",
        "used_for": "ग्वातेमालातील जिवंत माया परंपरेत दिवसगणना व स्वभाव; लोकप्रिय रूपात दिवसचिन्हाचे वाचन.",
        "body": [
            "मध्य अमेरिकेतील दिवसगणना ही खरीखुरी आणि आजही जिवंत असलेली पंचांगपरंपरा आहे, आणि ती ग्रहांवर "
            "आधारितच नाही - २६० दिवसांच्या चक्रामागे कोणताही खगोलीय कालावधी नाही, जरी माया लोक शुक्राचा हिशेब "
            "स्वतंत्रपणे मोठ्या काळजीने ठेवत. इंटरनेटवर 'माया ज्योतिष' म्हणून जे फिरते ते बहुतांशी आधुनिक पुनर्रचना आहे.",
        ],
    },
    "celtic": {
        "name": "सेल्टिक वृक्ष ज्योतिष",
        "zodiac_short": "१९४८ चे वृक्षपंचांग", "used_short": "लोकप्रिय वाचन",
        "zodiac": "तेरा महिन्यांचे वृक्षपंचांग, ज्याची रचना विसाव्या शतकात झाली.",
        "reads": "जन्मतारखेला दिलेला एक वृक्ष.",
        "tools": "वृक्षांची तीच यादी.",
        "used_for": "लोकप्रिय स्वभाववाचन, जवळपास नेहमी केवळ जन्मतारखेवरून.",
        "body": [
            "याचे थेट उत्तर द्यायला हवे: सेल्टिक वृक्ष ज्योतिष ही विसाव्या शतकातील रचना आहे, जिचा स्रोत "
            "मुख्यतः रॉबर्ट ग्रेव्ह्ज यांचे द व्हाइट गॉडेस (१९४८) हे पुस्तक आहे, ज्याने एका वृक्षपंचांगाला "
            "प्राचीन ड्रुइड विद्या म्हणून मांडले. त्या काळाचे इतिहासकार याला दुजोरा देत नाहीत. ती इथे आहे "
            "कारण तिचा शोध खूप घेतला जातो, आणि ती खरी काय आहे ते सांगितले आहे कारण पर्याय म्हणजे आपल्याला "
            "चुकीचा माहीत असलेला दावा पुन्हा सांगणे.",
        ],
    },
})


COPY_MR = {
    "systems_heading": "एकेक करून, सर्व पद्धती",
    "systems_intro": [
        "{systems} पद्धती पुढे आहेत, आणि सोबत त्या {related} संबंधित विद्या ज्यांना ज्योतिष शोधताना लोक "
        "बहुधा यातच धरतात. प्रत्येक सांगते की ती कोणते राशिचक्र वापरते, काय वाचते, कोणत्या साधनांनी काम "
        "करते आणि कशासाठी वापरली जाते - म्हणजे तुलना एकाच चार मुद्द्यांवर होईल, कोणाचे वर्णन किती चांगले "
        "लिहिले आहे यावर नाही.",
    ],
    "comparison_heading": "पद्धतींची तुलना",
    "comparison_intro": [
        "तेच चार मुद्दे, समोरासमोर. यात 'सर्वोत्तम' नावाचा स्तंभ नाही, आणि ते मुद्दाम आहे - कारण खाली "
        "प्रश्नोत्तरांत दिले आहे.",
    ],
    "styles_heading": "भारतीय कुंडलीची तीन रूपे",
    "styles": [
        "भारतात एकच कुंडली तीन वेगळ्या आकारांत मांडली जाते, आणि अपरिचित रूप पाहून वाचकाला अनेकदा वाटते की "
        "ही दुसरीच पद्धत आहे. तसे नाही: ग्रह, राशी आणि भावे तीच राहतात, फक्त आकृती बदलते.",
        "उत्तर भारतीय कुंडली म्हणजे कर्ण काढलेला चौरस, ज्यातून बारा खाने तयार होतात. यात भावे स्थिर असतात - "
        "पहिले भाव नेहमी वरच्या मधल्या खान्यात - आणि राशींचे आकडे बदलतात. पहिल्या भावातील आकडा पाहून लग्न कळते.",
        "दक्षिण भारतीय कुंडली म्हणजे बारा खान्यांची चौकोनी चौकट. इथे राशी स्थिर असतात - मेष नेहमी वरच्या "
        "ओळीतले दुसरे खाने - आणि भावे बदलतात, म्हणून लग्नाच्या खान्यावर एक रेषा ओढली जाते. तमिळनाडू, केरळ, "
        "कर्नाटक आणि आंध्रमध्ये बहुतांशी हीच वापरली जाते.",
        "पूर्व भारतीय कुंडली, जी मुख्यतः बंगाल, ओडिशा आणि आसाममध्ये वापरली जाते, चौरसाचे त्रिकोणी व आयताकृती "
        "खाने करते, ज्यात भावे उत्तर भारतीय रूपाप्रमाणे स्थिर राहतात पण पानावरील मांडणी वेगळी असते.",
        "हे संकेतस्थळ उत्तर भारतीय कुंडली मांडते, प्रत्येक भावात राशीचा आकडा आणि त्यात बसलेले ग्रह. तुम्हाला "
        "दक्षिण भारतीय रूपाची सवय असेल, तर त्यात तीच माहिती वेगळ्या मांडणीत असते.",
    ],
    "choosing_heading": "तुम्ही कोणती पाहावी?",
    "choosing": [
        "उपयोगाचा प्रश्न कोणती पद्धत सर्वात अचूक आहे हा नाही - ते कोणीच सांगू शकत नाही - तर तुमच्या "
        "प्रश्नाचे उत्तर कोणती देते, आणि कोणतीत तुम्हाला जाणकार व्यक्ती मिळू शकेल हा आहे.",
        "प्रश्न काळाचा असेल - लग्न केव्हा, कठीण काळ कधी संपेल, कोणते वर्ष अनुकूल - तर वैदिक ज्योतिष याच "
        "प्रश्नावर उभे आहे, आणि या पानावरील कोणत्याही पद्धतीपेक्षा तिची दशाव्यवस्था अधिक विकसित आहे. प्रश्न "
        "स्वतःबद्दल असेल - एखादी गोष्ट पुन्हापुन्हा का घडते - तर आधुनिक पाश्चात्त्य ज्योतिषाने संपूर्ण शतक "
        "यावरच घालवले आहे. एखाद्या गोष्टीवर होय-नाही हवे असेल तर केपी त्यासाठीच बनली, आणि स्वस्त उपाय हवा "
        "असेल तर लाल किताब त्यासाठीच ओळखली जाते.",
        "व्यावहारिक मुद्दा पात्रतेचा आहे. प्रत्येक परंपरेत काळजीपूर्वक काम करणारेही आहेत आणि निष्काळजीही, "
        "आणि त्या दोघांमधील फरक परंपरांमधील फरकापेक्षा कितीतरी मोठा आहे.",
    ],
}

FAQ_MR = (
    ("ज्योतिष खरे आहे का?",
     "ही खरीखुरी परंपरा आहे, जी हजारो वर्षे अखंड चालत आली आहे, आणि तिच्यामागची गणिते खरेखुरे खगोलशास्त्र "
     "आहेत. ग्रह माणसाच्या आयुष्यावर परिणाम करतात की नाही हा वेगळा प्रश्न आहे, आणि प्रामाणिक उत्तर असे की "
     "ते सिद्ध झालेले नाही. ज्योतिष ही मार्गदर्शन व आत्मचिंतनासाठी वापरली जाणारी श्रद्धेची पद्धत आहे; "
     "लोकांना ती आपल्या आयुष्याचा विचार करताना खरोखर उपयोगी वाटते, आणि तो दावा ती सिद्ध असण्यापेक्षा वेगळा आहे."),
    ("ज्योतिष शास्त्रीय आहे का?",
     "नाही, आणि का ते नेमके सांगणे गरजेचे आहे. गणना शास्त्रीय आहे - ग्रहांची स्थिती, गोचर आणि परती हे "
     "खगोलशास्त्र आहे, आणि आमची गणिते स्विस एफेमेरिसमधून येतात, जी नासाच्या जेपीएल आकडेवारीवर आधारित आहे. "
     "व्याख्या शास्त्रीय नाही: ज्योतिषाचे भविष्यकथनाचे दावे नियंत्रित अभ्यासांतून सिद्ध झालेले नाहीत, आणि "
     "ज्या अभ्यासांनी असा परिणाम शोधला त्यांना तो आढळला नाही. जो कोणी ज्योतिष शास्त्रीयदृष्ट्या सिद्ध "
     "म्हणून विकतो, तो ते चुकीच्या पद्धतीने मांडतो - हे आधीच सांगणे आम्हाला योग्य वाटते."),
    ("सर्वात अचूक ज्योतिष कोणते?",
     "आम्ही कोणाचेही नाव घेणार नाही, कारण असे कोणतेही मोजमाप अस्तित्वातच नाही जे ते उत्तर योग्य ठरवेल. "
     "परंपरांची कोणतीही नियंत्रित तुलना उपलब्ध नाही, आणि जे संकेतस्थळ स्वतःचीच पद्धत सर्वात अचूक घोषित "
     "करते ते माहिती नव्हे, जाहिरात देते. एवढे सांगता येते की कोणती कशासाठी बनली: वैदिक काळासाठी, आधुनिक "
     "पाश्चात्त्य स्वभाव व वाटचालीसाठी, केपी होय-नाही प्रश्नांसाठी, चिनी बाझी आयुष्यातील तत्त्वांच्या "
     "समतोलासाठी. आपल्या प्रश्नानुसार निवडा."),
    ("वैदिक आणि पाश्चात्त्यात माझी रास वेगळी का येते?",
     "कारण दोन्ही राशिचक्रे वेगळ्या बिंदूपासून मोजली जातात. पाश्चात्त्य सायन राशिचक्र मार्चमधील "
     "संपातापासून सुरू होते; वैदिक निरयन राशिचक्र नक्षत्रांमधील एका स्थिर बिंदूपासून. संपात नक्षत्रांच्या "
     "तुलनेत दर ७२ वर्षांत सुमारे एक अंश सरकतो - याला अयनचलन म्हणतात - आणि आता दोन्हींत सुमारे २४ अंशांचे "
     "अंतर आहे. त्यामुळे राशीच्या शेवटाजवळ येणारा वाढदिवस दुसऱ्या पद्धतीत मागच्या राशीत जातो. कोणतीही "
     "चुकीची नाही; ती दोन वेगळी मोजमापे आहेत आणि आपापल्या आत सुसंगत आहेत."),
    ("जन्मकुंडली बदलू शकते का?",
     "नाही. जन्मकुंडली ही एका क्षणाच्या आकाशाची नोंद आहे, आणि तो क्षण बदलत नाही. बदलते ते आजचे आकाश - "
     "गोचर - आणि तुम्ही कोणत्या दशेत आहात, म्हणूनच एकच कुंडली वेगवेगळ्या वेळी वेगळे वाचन देते. आधी "
     "दाखवलेली कुंडली आता दाखवलेल्यापेक्षा वेगळी असेल, तर कारण जवळपास नेहमी जन्मवेळ, अयनांश किंवा "
     "भावपद्धतीतील फरक असते - कुंडली बदलणे नव्हे."),
    ("दशा म्हणजे काय, आणि वैदिक ज्योतिष तिला इतके महत्त्व का देते?",
     "दशा म्हणजे एका ग्रहाच्या अधिपत्याखालील वर्षांचा कालखंड. सर्वाधिक वापरल्या जाणाऱ्या विंशोत्तरी "
     "पद्धतीत १२० वर्षे नऊ ग्रहांत वाटली जातात, आणि सुरुवात कुठून होईल हे जन्माच्या वेळी चंद्र कोणत्या "
     "नक्षत्रात आहे यावर ठरते. प्रत्येक कालखंड अंतर्दशांत आणि त्या प्रत्यंतर्दशांत विभागतात, त्यामुळे "
     "कुंडलीतून सर्वसाधारण स्वभाववर्णनाऐवजी तारखांसह कालखंड मिळतात. वैदिक ज्योतिषाची काळ सांगण्याची कीर्ती "
     "याच व्यवस्थेवर उभी आहे."),
    ("साडेसाती खरेच इतकी वाईट असते का?",
     "साडेसाती म्हणजे तो सुमारे साडेसात वर्षांचा काळ जेव्हा शनी जन्मचंद्राच्या आधीची रास, चंद्राची स्वतःची "
     "रास आणि नंतरची रास यांतून जातो. परंपरा त्याला विनाशकारी नव्हे तर कसोटी पाहणारा काळ मानते, आणि ग्रंथ "
     "लोकप्रिय सांगण्यापेक्षा कितीतरी संयत आहेत. तो अतिशय सामान्यही आहे - प्रत्येकाला साधारण दर ३० वर्षांनी "
     "येतो - आणि कोणी महागडा उपाय तातडीने आवश्यक असल्याचे सांगत असेल तेव्हा हे लक्षात ठेवणे उपयोगी पडते."),
    ("जुळ्या मुलांच्या बाबतीत ज्योतिष कसे चालते?",
     "हा सर्वात जुना आणि सर्वात बळकट आक्षेप आहे, आणि तो टाळण्याऐवजी त्याचे थेट उत्तर मिळायला हवे. काही "
     "मिनिटांच्या अंतराने जन्मलेल्या जुळ्यांच्या कुंडल्या जवळपास सारख्याच असतात. परंपरा याला वेगवेगळ्या "
     "प्रकारे सामोऱ्या जातात - काही नाडीअंशासारख्या अतिशय बारीक विभागणीचा आधार घेतात, जिथे काही मिनिटे "
     "वाचन बदलतात, तर काही मानतात की कुंडली सामायिक परिस्थिती सांगते, सारखे आयुष्य नव्हे. भविष्यकथनाच्या "
     "दाव्यांविरुद्धच्या सर्वात बळकट युक्तिवादांत हा आहे, आणि तसे नसल्याचे भासवणे अप्रामाणिक ठरेल."),
    ("एखाद्या वाचनावरून निर्णय घेणे सुरक्षित आहे का?",
     "इतर कोणत्याही सल्ल्यासारखेच घ्या: आपल्या परिस्थितीच्या आपल्या समजेसोबत आणखी एक विचार म्हणून. या "
     "संकेतस्थळावरील कोणतेही वाचन - मोफत असो वा सशुल्क - आजार, मृत्यू, अपघात किंवा हानीचे भविष्य सांगत "
     "नाही, आणि इथले काहीही वैद्यकीय, कायदेशीर किंवा आर्थिक सल्ल्याचा पर्याय नाही. एखादा ज्योतिषी आधी "
     "घाबरवत असेल आणि मग त्यावरचा उपाय विकत असेल, तर ती परंपरा नव्हे, विक्रीची युक्ती आहे."),
)

FIG_LABELS_MR = {
    "precession": {"cycle": "२५,७७२ वर्षांत एक फेरा", "rate": "सुमारे ७२ वर्षांत एक अंश"},
    "chart-from-birth": {"date": "जन्मतारीख", "time": "जन्मवेळ", "place": "जन्मस्थान",
                         "chart": "जन्मकुंडली", "lagna": "लग्न"},
    "houses-from-lagna": {"lagna": "पहिले भाव"},
    "dasha-timeline": {"maha": "महादशा (वर्षे)", "antar": "एका कालखंडातील अंतर्दशा"},
    "chart-styles": {"north": "उत्तर भारतीय", "south": "दक्षिण भारतीय", "east": "पूर्व भारतीय"},
    "transit-over-moon": {"moon": "जन्मचंद्र", "saturn": "शनीचा मार्ग", "crossing": "ओलांडणे"},
    "sade-sati": {"before": "आधीची रास", "moon": "चंद्राची रास", "after": "नंतरची रास",
                  "span": "सुमारे साडेसात वर्षे", "saturn": "शनी या दिशेने जातो"},
    "bazi-pillars": {"year": "वर्ष", "month": "महिना", "day": "दिवस", "hour": "तास",
                     "stem": "स्तंभ", "branch": "शाखा", "eight": "एकूण आठ अक्षरे"},
    "tzolkin": {"thirteen": "१३ अंक", "twenty": "२० दिवसचिन्हे", "cycle": "२६० दिवस"},
    "aspects": {"sextile": "षष्ठांश", "square": "केंद्रदृष्टी", "trine": "त्रिकोण", "opposition": "समोरासमोर"},
    "systems-map": {"babylon": "बॅबिलोनियन शकुनज्योतिष", "hellenistic": "हेलेनिस्टिक संश्लेषण",
                    "india": "भारत", "west": "ग्रीक-रोमन जग", "arabic": "पर्शियन-अरबी",
                    "tajik": "ताजिक / वर्षफल", "jyotish": "ज्योतिष", "china": "चीन",
                    "maya": "मध्य अमेरिका"},
}


FIG_TEXT["mr"] = {
    "zodiac-wheel": (
        "बारा राशी, क्रमाने, आणि प्रत्येक राशीचा स्वामी ग्रह.",
        "एक वर्तुळ बारा समान भागांत विभागले आहे, प्रत्येक भागावर मेषेपासून मीनेपर्यंत एक रास आणि तिच्या "
        "स्वामी ग्रहाचे नाव."),
    "sidereal-vs-tropical": (
        "तेच आकाश, दोन प्रकारे मोजलेले. बाहेरचे वलय सायन राशिचक्र आहे, जे मार्चमधील संपातापासून सुरू होते; "
        "आतले वलय निरयन राशिचक्र आहे, जे नक्षत्रांमधील स्थिर बिंदूपासून सुरू होते. दोहोंमधील अंतर म्हणजे "
        "अयनांश, सध्या सुमारे २४ अंश.",
        "बारा राशींची दोन समकेंद्री वलये, एकमेकांपासून सुमारे २४ अंश फिरवलेली, आणि ते अंतर अयनांश म्हणून नोंदवलेले."),
    "precession": (
        "दोन्ही राशिचक्रे वेगळी का होत जातात: पृथ्वीचा अक्ष २५,७७२ वर्षांत एक संथ फेरा पूर्ण करतो, त्यामुळे "
        "संपात नक्षत्रांच्या तुलनेत दर ७२ वर्षांत सुमारे एक अंश सरकतो.",
        "पृथ्वीच्या कललेल्या अक्षाचा शंकू दाखवणारी आकृती, ज्यात संपातबिंदू क्रांतिवृत्तावर सरकताना दाखवला आहे."),
    "chart-from-birth": (
        "जन्मकुंडली कशापासून तयार होते: तारीख, वेळ आणि स्थान यांतून ग्रहांची स्थिती, लग्न आणि बारा भावे निघतात.",
        "तीन इनपुट - तारीख, वेळ, स्थान - पासून कुंडलीपर्यंतचा प्रवाह, ज्यात पूर्व क्षितिजावरील लग्न नोंदवलेले आहे."),
    "houses-from-lagna": (
        "भावे लग्नापासून मोजली जातात, म्हणूनच जन्मवेळ महत्त्वाची आहे: लग्न जवळपास दर दोन तासांनी एक रास बदलते.",
        "एक कुंडली ज्यात पहिले भाव वर मध्यभागी नोंदवले आहे आणि उरलेली भावे त्यापासून क्रमाने मोजली आहेत."),
    "dasha-timeline": (
        "विंशोत्तरी दशेची कालरेषा: १२० वर्षे नऊ ग्रहांत वाटलेली, आणि प्रत्येक कालखंड पुढे अंतर्दशांत.",
        "नऊ रंगीत खंडांची आडवी पट्टी, ज्यांची लांबी असमान आहे, आणि चालू खंड खाली त्याच्या उपकालखंडांत उघडलेला."),
    "chart-styles": (
        "एकच कुंडली तीन रूपांत: उत्तर भारतीय, दक्षिण भारतीय आणि पूर्व भारतीय. तिन्हींत ग्रह आणि भावे तीच आहेत.",
        "तीन चौकोनी कुंडली आकृत्या शेजारी शेजारी - कर्ण असलेला चौरस, बारा खान्यांची चौकट, आणि त्रिकोणी खाने "
        "असलेला चौरस - तिन्हींत त्याच स्थिती."),
    "transit-over-moon": (
        "गोचर, ज्यामुळे स्थिर कुंडलीतून तारखा निघतात: शनी जन्मचंद्राच्या अंशावरून जाताना.",
        "राशिचक्राचा एक चाप ज्यात जन्मचंद्र एका अंशावर स्थिर आहे आणि शनीचा मार्ग त्याला ओलांडतो, ओलांडण्याच्या "
        "तारखा नोंदवलेल्या."),
    "sade-sati": (
        "साडेसाती: शनी जन्मचंद्राच्या आधीची रास, चंद्राची स्वतःची रास आणि नंतरची रास यांत सुमारे साडेसात वर्षे घालवतो.",
        "तीन लागून असलेल्या राशी छायांकित, मधल्या राशीत जन्मचंद्र, आणि शनीचा मार्ग तिन्हींतून जाणारा."),
    "bazi-pillars": (
        "चिनी बाझीचे चार स्तंभ: वर्ष, महिना, दिवस आणि तास, प्रत्येकात एक स्तंभ आणि एक शाखा - तीच आठ अक्षरे "
        "ज्यांवर वाचन उभे आहे.",
        "चार उभे स्तंभ, प्रत्येकात दोन खाने, वर्ष, महिना, दिवस आणि तास अशी नावे, आणि प्रत्येकाशेजारी एक तत्त्व नोंदवलेले."),
    "tzolkin": (
        "मध्य अमेरिकेचे त्सोल्किन: तेरा अंक आणि वीस दिवसचिन्हे एकमेकांसमोर फिरत, दर २६० दिवसांनी पुनरावृत्ती.",
        "दोन एकमेकांत अडकलेली दंतचक्रे, एकात तेरा दात आणि दुसऱ्यात वीस, जी मिळून २६० दिवसांचे चक्र तयार करतात."),
    "aspects": (
        "पाश्चात्त्य कोनदृष्टी: ग्रहांमधील ते कोन जे ताण किंवा सहजता म्हणून वाचले जातात.",
        "एक वर्तुळ ज्यात ६०, ९०, १२० आणि १८० अंशांवर जीवा काढल्या आहेत, प्रत्येकावर तिच्या कोनाचे नाव नोंदवलेले."),
    "systems-map": (
        "परंपरा एकमेकींशी कशा जोडलेल्या आहेत: बॅबिलोनियन नोंदी, हेलेनिस्टिक संश्लेषण, आणि त्यातून निघालेल्या शाखा.",
        "मेसोपोटेमियाच्या शकुनज्योतिषापासून हेलेनिस्टिक इजिप्तमार्गे भारतीय, पाश्चात्त्य आणि पर्शियन-अरबी "
        "धारांपर्यंत जाणारी शाखा-आकृती, ज्यात चिनी आणि मध्य अमेरिकी परंपरा स्वतंत्र मुळे म्हणून दाखवल्या आहेत."),
}


#: Per language: the systems table, the sections, the FAQ and the figure labels. A language appears
#: here ONLY when all four exist for it - a page that switches language halfway tells its reader
#: what we think they are worth.
#:
#: BUILT ON CALL, NOT AT IMPORT, and that is not a style preference. As a module-level dict it has
#: to sit below every table it names, so adding a language at the foot of the file broke the import
#: with a NameError - twice, once for Hindi and once for Marathi. A function is read when it is
#: called, by which time the whole module exists, so where the tables sit stops mattering.
def _by_lang() -> dict:
    return {
        "en": (SYSTEMS_EN, COPY_EN, FAQ_EN, FIG_LABELS_EN),
        "hi": (SYSTEMS_HI, COPY_HI, FAQ_HI, FIG_LABELS_HI),
        "mr": (SYSTEMS_MR, COPY_MR, FAQ_MR, FIG_LABELS_MR),
    }


#: The counts in the prose, in each language's own words rather than digits.
_NUMBER_WORDS_BY_LANG = {
    "en": _NUMBER_WORDS,
    "hi": {2: "दो", 3: "तीन", 8: "आठ", 9: "नौ", 10: "दस", 11: "ग्यारह", 12: "बारह", 13: "तेरह"},
    "mr": {2: "दोन", 3: "तीन", 8: "आठ", 9: "नऊ", 10: "दहा", 11: "अकरा", 12: "बारा", 13: "तेरा"},
}


def _systems_for_lang(lang: str) -> dict:
    entry = _by_lang().get(lang)
    return entry[0] if entry else {}


def _copy_for(lang: str) -> dict:
    entry = _by_lang().get(lang)
    return entry[1] if entry else {}


def languages() -> tuple[str, ...]:
    """The languages these additions are published in - those with a complete set, nothing else."""
    return tuple(_by_lang())
