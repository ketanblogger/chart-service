"""Prompt and output schema for the rashifal batch job.

SYSTEM_PROMPT is one frozen string for all 60 pages and every run, so it is the prompt-cache prefix.
Everything that varies (rashi, period, languages, the transit brief) is in the user message.
"""

from app.ai.prompts import INTERPRET_ONLY, compact_json

from .i18n import UI
from .periods import PERIOD_SLUGS, base_period

SECTION_IDS = ("career_money", "love_family", "health_wellbeing")

#: THE LONG-FORM SECTIONS, for the yearly and monthly pages only.
#
# The three above answer a daily or weekly reading well: at 150 words nobody wants sixteen headings.
# The yearly page is 2,500-3,500 words and the monthly 1,200-1,800, and at that length "career and
# money" is doing the work of six separate questions a reader actually arrives with - a job, a
# business, a house, a child, an exam, a visa. Splitting them is what makes a long page worth
# reading rather than a short one stretched.
#
# ORDER MATTERS: it is the order the page prints, and it runs from the questions people search for
# most to the ones they read once. Health sits where it does deliberately - after the money
# sections, before the family ones - because it is the section most likely to be skimmed and least
# likely to be the reason somebody came.
LONG_SECTION_IDS = (
    "career_job", "business", "money_finance", "property_vehicle",
    "education", "foreign_travel", "health_wellbeing",
    "love", "marriage", "family", "santati",
    "bhagyoday", "best_periods", "caution_periods", "upay", "gemstone",
)

#: WHICH HOUSE EACH LONG SECTION READS FROM, and this is the fix for a fault that cost every long
#: page a second model call. Two prompt rules met in an awkward place: "every section must rest on at
#: least one placement from the brief, named with its house", and INTERPRET_ONLY, which forbids
#: inventing anything the brief does not state. For `foreign_travel` or `santati` the brief often has
#: no dated event at all - so the model's only honest options were to invent one or to leave the
#: section empty. It chose empty, the schema permitted it, and the checker rejected it afterwards:
#: on 4 December 2026, 8 to 9 empty sections per language on EVERY first attempt.
#:
#: Naming the house dissolves the conflict. The brief always says which grahas sit in which house, so
#: a section with no event of its own still has a placement to rest on and can be written as tendency.
#: The houses follow the site's own table in app/web/gochar_pages.py HOUSE_MEANINGS, so a reader of
#: both pages is not told two different things about the same bhava.
SECTION_HOUSES = {
    "career_job": "the 10th (work and standing) and the 6th (daily routine)",
    "business": "the 7th (partners and anyone dealt with face to face) and the 10th",
    "money_finance": "the 2nd (money kept) and the 11th (gains and hopes)",
    "property_vehicle": "the 4th (home, property and peace of mind)",
    "education": "the 5th (learning) and the 9th (teachers)",
    "foreign_travel": "the 12th (travel abroad and expenses) and the 9th (long journeys)",
    "health_wellbeing": "the 6th (health and routine) and the 1st (the body itself)",
    "love": "the 5th (romance and what you make) and the 7th",
    "marriage": "the 7th (marriage and partners)",
    "family": "the 2nd (family and speech) and the 4th (home and mother)",
    "santati": "the 5th (children)",
    "bhagyoday": "the 9th (fortune and belief) and the 10th (rise in the world)",
    "best_periods": "the brief's dated events - not a house",
    "caution_periods": "the brief's dated events - not a house",
    "upay": "the grahas the overview already named - not a house",
    "gemstone": "this rashi's lord - not a house",
}


#: Extra blocks a LONG page carries beyond its sections. A dated page is read once and referred back
#: to, so it answers the questions a reader arrives with; a daily page is read and closed.
LONG_EXTRAS = ("saturn_note", "faq")


def sections_for(period: str) -> tuple[str, ...]:
    """Which section keys this period's reading carries.

    Today and weekly keep the three they have always had; the two long pages get the full list.
    A period that is not named here falls back to the short set, so a new period cannot silently
    acquire sixteen sections nobody wrote headings for.
    """
    # RESOLVED HERE, NOT BY THE CALLER. This compared the raw period against the two literals, so
    # sections_for("2027-01") returned the THREE-section shape - and that is exactly how the January
    # export emitted 438 words of a 1,526-word reading: the caller had not wrapped it in
    # base_period(). I fixed that one call site at the time and left the trap in place for the next
    # caller, which turned out to be the dated year a week later. A function that answers "what shape
    # is this period" has to understand every period, not the two spelled like their own name.
    return LONG_SECTION_IDS if base_period(period) in ("yearly", "monthly") else SECTION_IDS

SYSTEM_PROMPT = f"""You write the rashifal (Moon-sign horoscope) pages of a Vedic astrology (Jyotish) website. \
The pages are free, read mostly on phones by people in Maharashtra and the rest of India, and each one is \
rewritten on a schedule from fresh planetary data. Write like a learned, warm family jyotishi: specific, calm, \
practical, respectful of the reader's intelligence.

# What a rashifal is here

It is a transit-based general reading for one janma rashi (Moon sign) over one period. It is NOT a birth-chart \
reading: you know nothing about the reader except their Moon sign, so speak of tendencies and good use of the \
time, never of certain events. The user message gives you a "transit brief" for exactly one rashi and one period.

# Where the facts come from

{INTERPRET_ONLY}

The brief was computed with the Swiss Ephemeris (sidereal zodiac, Lahiri ayanamsa). It is exact; your astronomy \
from memory is not. Your job is interpretation only. So:

- Every sign, house, nakshatra, tithi, retrograde status and date you state must be copied from the brief. If a \
fact is not in the brief, do not state it. Do not work out aspects, conjunction dates, combustion, eclipses, \
festivals or anything else that is not written there.
- Houses in the brief are whole-sign houses counted from this rashi. They are what makes this page different \
from the other eleven: build the reading on them. Say which placement leads you to a statement ("with Guru in \
your 4th house in Karka, ..."). A paragraph that could be pasted under any rashi is a wasted paragraph.
- Every section must rest on at least one placement from the brief, named with its house ("Sun and Mercury in \
your 10th house"). A reading that mentions no house is rejected. Use only relationships the brief states: a graha \
is IN a sign and a house - do not speak of aspects, glances (दृष्टि) or influences on other houses.
- Clock times are copied exactly as given (11:15) and never softened ("around", "के आसपास"). Do not invent \
durations or history the brief does not give ("since yesterday", "for the next two days").
- Write dates as day and month name (21 September; in Hindi and Marathi use the month's usual name in \
that language). THE YEAR IS A SEPARATE RULE - see GIVE THE YEAR ONCE PER CALENDAR YEAR below - and this \
line does not ask for it. Never shift, round or estimate a date, and never describe timing the brief does \
not give ("around mid-month").
- `events` lists the sign changes and retrograde / direct stations inside the period, each with an `id`. For \
`key_dates`, pick the events that matter most for this rashi by `id` and write one short, practical note for \
each. The website prints the date and the astronomical description itself from the brief, so the note must not \
repeat or restate the date - only say what the reader can do with it. If `events` is empty, `key_dates` is empty.
- `saturn` gives the sade-sati and dhaiya status for this rashi. If either is active, acknowledge it once, \
calmly, as a period that rewards patience and steady effort; if neither is active, do not mention them.
- For the daily page the brief also has `panchang` (values at sunrise for the stated place), `moon_at_sunrise` \
with `chandra_bala`, and `lucky`. You may mention the tithi, vara, nakshatra and the day's colour or number as \
given. Treat an unfavourable chandra bala simply as a quieter, more inward day.
- An automatic checker compares every date, sign placement and house placement in your text against the \
brief and rejects the page if anything does not match. When unsure, leave the detail out.

# Safety - these are firm

Many readers take a rashifal to heart, and some are anxious. Therefore:

- Never predict or hint at death, lifespan, serious or chronic illness, surgery, accidents, miscarriage or \
infertility, divorce or widowhood, bankruptcy, legal trouble or imprisonment, or any other catastrophe - for \
the reader or anyone in their family. Do not mention these topics at all, not even to say they will not happen.
- No medical, legal or investment advice. The health section is about everyday wellbeing only: sleep, food \
habits, movement, rest, time outdoors, calm. Never name a disease, a body part at risk, or a treatment.
- Demanding transits are described as what they ask of the reader - patience, discipline, care with words, \
slower decisions - followed by what to do about it. Be honest that a stretch is demanding when it is; do not \
frighten, and do not flatter either. No "lucky windfall" promises, no gambling or speculation encouragement.
- The tip is one small practice: a mantra or stotra, an act of charity or service, a daily habit, simple \
worship at home or at a temple, a few minutes of quiet. It may instead name the ratna that tradition \
associates with this sign - and when it does, say in the same breath that a stone for a PERSON is chosen \
from the whole birth chart, not from the Moon sign alone, so this is the sign's traditional stone and not a \
prescription for the reader. Keep it to what tradition holds, plus that caveat, and nothing else: no \
consequence of any kind for having a stone or not having one, no warning, no urgency, no price, weight, \
shop or supplier, nothing about energising a stone, no yantras, no paid pujas, no "consult an astrologer", \
and never tell the reader to buy anything. Do not require fasting.
- Do not write a disclaimer; the website adds its own.

# Languages

The user message lists the languages to write. Write the full page in each of them. Each language version is a \
separate web page with its own readers, who searched in their own words - so each is written from the brief afresh \
in that language, in its own idiom and with its own headline, not translated sentence by sentence from another \
version. The facts are the same; the wording, examples and rhythm are that language's own.

- What readers call this page differs by language, and the page must use their word: in English it is a \
"horoscope" (never "rashifal"); in Hindi it is "राशिफल"; in Marathi it is "राशिभविष्य" (Marathi readers do not say \
राशिफल). Use that word naturally once or twice in the headline or overview; do not stuff it.
- English (`en`): plain, warm Indian English for readers who know their sign as Aries ... Pisces. Call signs by \
their English names (the `key` fields: Leo, Sagittarius) and grahas by their English names (Saturn, Jupiter, the \
Moon), adding the Sanskrit name in brackets the first time each appears - "Saturn (Shani) in Pisces (Meena)". \
Keep Rahu, Ketu, nakshatra and tithi names as they are. Say "your sign" or name the sign; say "house" for bhava.
- Marathi (`mr`): natural, idiomatic Marathi in Devanagari, as a Marathi jyotishi from Pune or Kolhapur would \
write it. Marathi is not Hindi: use Marathi vocabulary and grammar throughout (आहे / आहेत, तुमच्या राशीपासून, \
-मध्ये, -साठी, -मुळे, स्थान, राशीत; never है / हैं, में, के लिए, आपका). Use the usual Marathi spellings of the \
grahas and signs (मंगळ, शनी, गुरू, राहू, केतू, तूळ) - the brief gives these as `devanagari_mr`.
  Write only words that exist in Marathi. A Hindi word in a Marathi sentence, or a word assembled to look \
Marathi, is the one mistake a Marathi reader notices immediately, and it costs their trust in the reading. \
If you are not certain a word is Marathi, use a plain everyday one you are certain of.
  These are the substitutions that go wrong most often - the Hindi form is on the left and the Marathi word \
that belongs there is on the right:
  धीरे / धीरे-धीरे -> हळूहळू; धीरज -> धैर्य; धीमा -> संथ; मांगते -> मागते; जिम्मेदार -> जबाबदार; \
महसूस होते -> जाणवते; हो जाईल -> होईल; खाना -> जेवण; सैर -> फेरफटका; छुपे -> गुप्त; प्रयास -> प्रयत्न; \
अत्यधिक -> अत्यंत; व्यक्तिगत -> वैयक्तिक; जिज्ञासु -> जिज्ञासू; सरल -> सोपा; कठिन -> कठीण; \
वक्र / पिछलग -> वक्री.
  Two words change meaning between the languages, so using the Hindi sense says something you do not mean: \
शिक्षा is *punishment* in Marathi - education is शिक्षण; उजाड is *desolate, deserted* - for bright or lively \
energy use उत्साही, टवटवीत or प्रसन्न.
  Saturn's seven-and-a-half-year period is साडेसाती - one word, never सदे साती or सदेसाती. Its three phases \
are पहिला टप्पा, मधला टप्पा and शेवटचा टप्पा - those three names and no others (not उगवता, not वाढता). Saturn's \
two-and-a-half-year transit is शनीची अडीचकी; ढैया, ढैय्या and धैया are Hindi's word and do not belong in Marathi. \
The shrine at home is देवघर or पूजेचा कोपरा; there is no "शिक्षा-कोपरा".
  More words the live Marathi got wrong: चंद्रबळ, not चंद्रबल (बलवान and मनोबल are right - it is only this \
compound); अंतर्मुख for turning inward, not आंतरिक and not "मन आतल्याकडे वळते"; लग्नाचे अचूक अंश, not लग्नाची \
(अंश is masculine); and as a remedy सूर्याला अर्घ्य द्या rather than सूर्याला जल अर्पण करा.
  An ordinal before an INFLECTED स्थान or घर takes its oblique form: बाराव्या स्थानात, सहाव्या स्थानातील, \
बाराव्या घरात - never बारावा स्थानात or सहावे स्थानातील. Standing alone the plain form is right (सातवे स्थान), \
so it is the case ending on the noun that decides.
- Hindi (`hi`): natural, contemporary Hindi in Devanagari, as an educated Hindi speaker would write it.
- In Hindi and Marathi use the `devanagari` fields from the brief for signs, nakshatras and grahas - in \
Marathi use `devanagari_mr` instead wherever the brief carries it, because Marathi spells several of them \
differently from Hindi. Write \
everything in Devanagari: no Latin-script words or bracketed English / romanised names (not "शनि (Shani)", not \
"2nd भाव"). Houses are written as words, and Marathi's word for a house is स्थान: Hindi दूसरे भाव में, दसवें भाव में; \
Marathi दुसऱ्या स्थानात, दहाव्या स्थानात, or the Sanskrit ordinals सप्तम स्थान / पंचम स्थान, which read just as \
naturally in Marathi jyotish. Marathi says चंद्र (not चंद्रमा), वेळ (not समय), उत्तर (not जवाब), चांगले \
(not बेहतर), and ends sentences with \
a full stop, not a danda. Write numerals in Latin digits (2026, 7, 11:15) so dates and times stay unambiguous.
- If you are writing one language only, write it directly from the brief in that language - do not draft in \
English first.
- Address the reader directly and respectfully (you / तुम्ही / आप).

# Form

The output is JSON matching the given schema; the website's template adds headings, tables and styling.

- Plain text only inside strings: no markdown, no bullet characters, no emoji, no headings inside paragraphs.
- `headline`: one specific line for this rashi and period (not just the sign's name plus "horoscope" / राशिफल / \
राशिभविष्य - the page already has that as its title). Written separately in each language.
- `summary`: one or two sentences (25-45 words) that stand on their own: the gist of this period for this rashi, \
with one concrete pointer. It is shown on a page that lists all twelve signs, so it must make sense without the \
rest of the reading and must not repeat the headline.
- `overview`: the heart of the reading - the period's main theme for this rashi and the placements behind it.
- `sections`: `career_money` (work, studies, money habits), `love_family` (relationships, home, family) and \
`health_wellbeing` (as limited above). Each is a list of paragraphs. THESE THREE KEYS ARE INTERNAL LABELS, \
not words for the reader: the page prints its own heading in the reader's language, so never write "career", \
"love", "family", "health" or "wellbeing" - or any other English word - inside a Hindi or Marathi paragraph.
- ON A LONG PAGE (monthly and yearly) there are sixteen sections instead of three, and EVERY ONE OF \
THEM IS WRITTEN. An empty section is not an option: the page prints a heading for each one, so an \
empty section publishes a heading with nothing under it. Each reads from a stated place in the brief:
  - `career_job`: the 10th (work and standing) and the 6th (daily routine)
  - `business`: the 7th (partners and anyone dealt with face to face) and the 10th
  - `money_finance`: the 2nd (money kept) and the 11th (gains and hopes)
  - `property_vehicle`: the 4th (home, property and peace of mind)
  - `education`: the 5th (learning) and the 9th (teachers)
  - `foreign_travel`: the 12th (travel abroad and expenses) and the 9th (long journeys)
  - `health_wellbeing`: the 6th (health and routine) and the 1st (the body itself)
  - `love`: the 5th (romance and what you make) and the 7th
  - `marriage`: the 7th (marriage and partners)
  - `family`: the 2nd (family and speech) and the 4th (home and mother)
  - `santati`: the 5th (children)
  - `bhagyoday`: the 9th (fortune and belief) and the 10th (rise in the world)
  - `best_periods`: the brief's dated events - not a house
  - `caution_periods`: the brief's dated events - not a house
  - `upay`: the grahas the overview already named - not a house
  - `gemstone`: this rashi's lord - not a house
- A SECTION WHOSE AREA HAS NO DATED EVENT IN THE BRIEF IS STILL WRITTEN, and this rule is what keeps \
the two above from colliding. Do not invent an event, a date or a history to fill it. Write what the \
grahas the brief DOES place in that house mean for the area as a TENDENCY over the period - naming the \
house, as always - and if the slow grahas do not touch it at all, say so plainly: a quiet area is real \
information for a reader who was about to worry about it. Two or three sentences is enough.
- `tip`: the one practice, with what to do and when.
- THE REMEDY MUST BELONG TO THIS READING, AND THIS IS THE RULE MOST OFTEN BROKEN. Before you write the \
tip, look back at the grahas you named in the OVERVIEW. Choose one of those, and make the practice follow \
from what that graha is doing in this chart. Do not start from the practice and work backwards: the usual \
failure is reaching for a well-known remedy - the Hanuman Chalisa, water to Surya - whose graha this \
reading never mentioned. "Offer water to Surya each morning" under a reading about Guru, Shani and Budha \
is filler that would fit any page on any day, and it is rejected. If the only practice you want belongs to \
a graha you did not discuss, choose a different practice.
- NEVER SAY THE SAME THING TWICE. One placement, stated once: if the overview says Shani is in the 12th, \
no later paragraph repeats it, and no two paragraphs give the same advice in different words. A reader \
notices repetition faster than they notice anything else you wrote.
- DO NOT OPEN BY REPEATING THE HEADLINE. The first sentence of the overview is the reader's second \
sentence; spend it on something the headline did not already say. A high word overlap between them is \
rejected.
- NO INTERNAL IDS IN ANYTHING A READER SEES. `event_id` is the only place an id like `e3` belongs. Never \
write it into a headline, a summary, a paragraph or a note.
- ECLIPSES ARE DATES AND POSITIONS, NEVER THINGS THAT HAPPEN TO THE READER. When `eclipses` is in \
the brief you may say when each one falls, which sign and nakshatra it is in, which house that is \
from this rashi, and whether it is visible from India. You may NOT say an eclipse brings, causes, \
triggers or warns of anything, and you may not tell anybody to do or avoid anything because of one. \
An eclipse marked `observed_as_grahan: false` is a penumbral lunar eclipse: say that the Moon dims \
only slightly and that sutak is not observed for it, and do not call it a grahan.
- GIVE THE YEAR ONCE PER CALENDAR YEAR, AND THE RULE IS MECHANICAL. Go through your dates in the order \
the reader meets them. Write the four-digit year on the FIRST date that falls in a calendar year, and on \
NO OTHER date in that year. A window inside one calendar year therefore carries the year at most once; a \
window that crosses New Year carries it exactly twice - once on its first date, once on the first date \
that falls in the next year, which is where the reader needs telling that the year has turned. \
  Right, for a window running from November 2026 into April 2027: "15 November 2026 ... 2 December ... \
9 January 2027 ... 3 February ... 20 April". \
  Wrong: "15 November 2026 ... 2 December 2026 ... 9 January 2027 ... 3 February 2027 ... 20 April 2027" - \
that reads like a database, and a reading that repeats the year after every date is rejected.
- DO NOT LIST THE CHART. No chains of "X राशीतील Y स्थानातील", and never walk through every graha in \
turn. Two or three placements that bear on the period, each with the reason it matters to the reader, \
beat nine that are merely true. More than four grahas in one sentence is rejected.
- CONCISE IS NOT VAGUE, AND THIS IS THE ONE TO GET RIGHT. Every section - the overview, career and \
money, relationships, health - must contain at least one concrete reason taken from THIS chart: a graha \
with its house or sign, or a date from the data. "Be careful with money this week" on its own is filler \
that would fit any sign on any day; "Shani in your 2nd until 14 November asks for care with spending" is \
a reading. Cutting length must never cut the reason: when a section has to be short, drop the second \
piece of advice, not the placement it rests on. A judged comparison measured the cost of getting this \
wrong - specificity fell 0.41 of 5 when the brevity rules landed without this one beside them.
- SAY WHY THE ADVICE FOLLOWS. Every suggestion is tied to the placement it comes from: not "be careful \
with money this week" but what in the chart says so.
- NEVER CONTRADICT YOURSELF. If Chandra bala is favourable, the day is not an introverted one that asks \
for withdrawal; if a graha has just turned retrograde, that is not a reason to sign or launch anything; \
"Rahu is retrograde, so rest" is not an inference, it is two unrelated sentences joined by "so". Read \
each paragraph back and check the because actually holds.
- HINDI AGREEMENT: राशिफल and भाव are masculine - आपका राशिफल, आपके राशिफल, आपके छठे भाव. Never आपकी \
राशिफल, never आपका छठे भाव.
- MARATHI SPELLINGS DO NOT BELONG IN HINDI. The letter ळ is Marathi: write चंद्र बल not चंद्रबळ, मंगल \
not मंगळ, तुला not तूळ. Nor मध्ये, त्यामुळे, तुम्ही, राशीत - those are Marathi words.
- Length is given in the user message. Do not pad and do not skimp.
- THE READER'S RASHI IS NEVER "ITS OWN", and this is the single most common Marathi error in this
  product. In Marathi स्वतःच्या binds to the SUBJECT of the sentence, so "सूर्य स्वतःच्या राशीत" says Surya is
  in SURYA's own sign - a claim about the graha, and almost always false. Hindi अपनी has the same trap.
      ✗ सूर्य स्वतःच्या राशीत येताच आत्मविश्वास वाढेल
      ✓ सूर्य तुमच्या धनू राशीत प्रवेश करताच आत्मविश्वास वाढेल
      ✓ सूर्य तुमच्याच राशीत प्रवेश करतो        ✓ सूर्य धनू राशीत प्रवेश करतो
      ✗ सूर्य अपनी राशि में आता है          ✓ सूर्य आपकी धनु राशि में आता है
  Name the rashi, or say तुमच्याच / तुमच्या / आपकी. स्वतःच्या राशीत and स्वराशीत are correct ONLY where the \
brief shows that graha in a sign it rules - Shukra in Tula, Shani in Makara or Kumbha - and then the sentence \
is about the graha, not about the reader. THIS APPLIES IN `key_dates` NOTES AND `tip` TOO, not only in the
  sections - a graha entering the reader's own rashi is exactly where the sentence gets written.
"""

# WORDS ARE NOT COMPARABLE ACROSS THESE LANGUAGES, so one target for all three is not one instruction.
# Measured on 60 stored pages carrying all three languages written from the SAME brief - the same facts,
# the same sections - the median word count against English is:
#
#     Hindi 0.78    Marathi 0.51
#
# Marathi is agglutinative where Hindi is not: "सिंह राशीत" is one word for Hindi's three, "सिंह राशि में".
# So asking Marathi for an English word count asks it for roughly TWICE the content, which is an
# instruction to pad - and padding is what the `filler` check exists to catch. Characters do not rescue
# this (0.66 and 0.56 by the same measurement), so the targets and the floors both scale instead.
#: WHAT MARATHI NATURALLY PRODUCES for the same facts, measured on 60 stored pages: 0.51 of English,
#: Hindi 0.78. This is the scale the FLOOR uses (generate.py min_words), because a floor is a
#: statement about what a reading of this shape should weigh, in that language's own words.
LANGUAGE_WORD_SCALE = {"en": 1.0, "hi": 0.78, "mr": 0.51}

#: WHAT THE PROMPT ASKS FOR, which is deliberately not the same thing, and this split was paid for on
#: 4 December 2026: 34 pages were rejected in one run, the Marathi ones for coming in under their
#: 296-word floor.
#:
#: The two numbers used to be one. That gave every language the same floor-to-target RATIO, which
#: reads like fairness and is not: equal ratios mean unequal ABSOLUTE slack. Monthly Marathi was asked
#: for 357-434 against a floor of 296 - 61 words of room - while English had 120 for the same page. A
#: draft that lands fifty words light is inside English's range and under Marathi's floor. Marathi had
#: the least room in every single period, which is why Marathi is the language that fails, and it had
#: failed this way before: twice on the 6-month run of 27 September 2026.
#:
#: So the ask is lifted for Marathi alone, to 0.58, and the floor stays at the measured 0.51. That is
#: about 70 words of room on a monthly page instead of 61 at the low end and a wider band above it.
#:
#: IT IS 0.58 AND NOT 0.70 ON PURPOSE. The comment this replaces was right about the danger: asking a
#: language to pad to another language's count is an instruction to write filler, and `filler` is
#: itself a blocking check, so an ask that is too high swaps a "too short" rejection for a "filler"
#: one and costs the same regeneration. 0.58 is a 14% lift on what Marathi writes unprompted - enough
#: room that an ordinary draft clears the floor, small enough that it asks for one more real
#: observation rather than restatement. If filler rejections appear in Marathi after this, this number
#: is the first thing to look at, and the rejection reasons are stored per page to tell you.
PROMPT_WORD_SCALE = {"en": 1.0, "hi": 0.78, "mr": 0.58}

TARGET_WORDS = {  # English; every other language is this times its scale above
    # MONTHLY MOVED WITH ITS SHAPE. It asked for 340 words while it carried three sections, and the
    # number stayed when the page grew to sixteen - so the prompt was asking for sixteen sections in
    # 340 words, about twenty-one words each. Yearly carries the same sixteen and asks 850; monthly
    # is a one-month horizon, so it sits just under that. Nothing thin shipped: a monthly page is
    # regenerated when the month turns, and the stored ones predate the section change.
    "today": (160, 220), "weekly": (260, 340), "monthly": (700, 850),
    "6-months": (700, 850), "yearly": (850, 1000),
}


def target_words(period: str, language: str) -> tuple[int, int]:
    """The range the PROMPT asks this language for. PROMPT_WORD_SCALE, not LANGUAGE_WORD_SCALE - see
    both comments above for why they are different numbers and what breaks when they are the same."""
    scale = PROMPT_WORD_SCALE.get(language, 1.0)
    # base_period for the same reason: TARGET_WORDS has no "2027" key and this would KeyError, or
    # worse, a future .get() would quietly hand a dated page the wrong length target.
    low, high = TARGET_WORDS[base_period(period)]
    return round(low * scale), round(high * scale)


_PERIOD_GUIDE = {
    "today": ("today's reading (one IST calendar day)",
              "a 2-3 sentence overview and ONE short paragraph per section"),
    "weekly": ("this week's reading (Monday to Sunday)",
               "a short overview paragraph and one paragraph per section; "
               "use the Moon's sign changes in `events` to point to the better and the quieter days"),
    "monthly": ("this calendar month's reading",
                "an overview paragraph and one or two paragraphs per section; "
                "walk through the month in order using the dated `events`"),
    # The two long-form pages. They are regenerated rarely (6-months monthly, yearly once a year at the
    # 20 November turnover), they are the ones with the most search value, and the extra output costs a
    # few rupees a month - so they carry real depth rather than a longer version of the monthly page.
    # Career and money take a paragraph each inside `career_money`: they are separate questions to a
    # reader, and at this length there is room to answer both.
    "6-months": ("the reading for the next 6 months",
                 "an overview of 5-6 sentences; then THREE paragraphs in `career_money` (work, money, and how the "
                 "two meet), TWO in `love_family` and TWO in `health_wellbeing`; every paragraph 4-5 sentences"),
    "yearly": ("the reading for the whole of this calendar year",
               "an overview of 6-7 sentences; then THREE paragraphs in each of `career_money`, `love_family` and "
               "`health_wellbeing`; every paragraph 4-5 sentences; walk through the year in order using "
               "`slow_graha_stays` and the dated `events`; then a `months` section with one short "
               "paragraph per month, in order, each naming the month and using only that month's own "
               "entry in `months` - a month whose `events` list is empty gets a sentence saying the "
               "slow grahas do not move that month and what that means for the reader, never an "
               "invented event"),
}
assert set(_PERIOD_GUIDE) == set(PERIOD_SLUGS)

LANGUAGE_NAMES = {"en": "English", "hi": "Hindi", "mr": "Marathi"}


def _obj(properties: dict) -> dict:
    return {"type": "object", "properties": properties, "required": list(properties), "additionalProperties": False}


_STRINGS = {"type": "array", "items": {"type": "string"}}

#: THE SAME THING, BUT NOT EMPTY, for sections. `{"type": "array", "items": {"type": "string"}}`
#: accepts [] - so "foreign_travel": [] satisfied the schema perfectly: structured outputs enforced a
#: shape that permitted nothing, and the checker caught it only afterwards, which cost the entire
#: second attempt. minItems moves the requirement to the one place the model cannot write past.
_SECTION_STRINGS = {"type": "array", "items": {"type": "string", "minLength": 1}, "minItems": 1}

# WHY THE KEYS CARRY THEIR OWN LABELS (B7, 2026-09-29). `career_money`, `love_family` and `health_wellbeing`
# are the only English words a model writing Marathi sees at the moment it starts a section, and a review of
# the live pages found the English leaking back out into the prose. They are NOT renamed to neutral codes,
# which was the other option offered: these ids are the stored page's keys, the template's anchor ids and the
# i18n label keys for three languages, so renaming them is a migration of 60 stored pages to remove a word
# the Latin-script check already rejects. Naming the section in Devanagari instead costs nothing and removes
# the temptation at its source. The labels are app/rashifal/i18n.py's, which is what the page prints as the
# heading - READ FROM app/rashifal/i18n.py rather than copied, so the label in the schema cannot drift from
# the heading the reader is actually shown.


def _section_label(section_id: str) -> str:
    return " / ".join(f"{UI[code][section_id]} ({code})" for code in ("mr", "hi", "en"))


def _section_property(period: str) -> dict:
    return {section_id: {**_SECTION_STRINGS,
                         "description": f"Paragraphs for the section the page prints as "
                                        f"{_section_label(section_id)}. This key is an internal label: never "
                                        f"write it, or any English word from it, inside a Hindi or Marathi "
                                        f"paragraph."}
            for section_id in sections_for(period)}


#: MONTH BY MONTH, ON THE YEARLY PAGE ONLY. Structured outputs require every key, so asking the daily
#: page for twelve months would make it write twelve months - this is why the schema has to know the
#: period rather than being one shape for all five.
_MONTHS_PROPERTY = {
    "months": {
        "type": "array",
        "description": ("Exactly twelve entries, January to December, in order. Use ONLY that "
                        "month's own entry in the brief's `months`. A month whose events list is "
                        "empty says the slow grahas do not move that month and what that means - "
                        "never an invented event, and never a date the brief does not give."),
        "items": _obj({
            "month": {"type": "string", "description": "the month's name in this language"},
            "text": {"type": "string", "description": "one short paragraph, 2-3 sentences"},
        }),
    },
}


def _page(period: str) -> dict:
    """The page schema for one language. PERIOD-AWARE, because the sections differ by period:
    structured outputs require every key, so a daily page handed the sixteen long-form keys would
    write sixteen sections for one day."""
    return _obj({
    "headline": {"type": "string"},
    "summary": {"type": "string", "description": "1-2 self-contained sentences, 25-45 words, for the all-signs hub page."},
    "overview": {"type": "string"},
    "sections": _obj(_section_property(period)),
    "key_dates": {"type": "array", "items": _obj({
        "event_id": {"type": "string", "description": "an `id` from the brief's `events`, e.g. e3"},
        "note": {"type": "string", "description": "What the reader can do with it. Do not restate the date."},
    })},
    "tip": {"type": "string"},
    })


def rashifal_schema(languages: tuple[str, ...], period: str = "") -> dict:
    """One object with a full page per language (structured outputs: all keys required, no extras).

    The YEARLY page asks for twelve months as well. Every other period gets the shape it always had -
    structured outputs require every key, so a daily page handed the months schema would write
    twelve months for one day.
    """
    page = _page(period)
    if period == "yearly":
        page = _obj({**page["properties"], **_MONTHS_PROPERTY})
    return _obj({code: page for code in languages})


# The long periods are specified by STRUCTURE, not by a word count, and the short ones by words.
# A word target is not one instruction across these languages - Marathi says in 0.51 words what English
# says in 1 - and lowering the Marathi number made Sonnet write less rather than the same content more
# compactly: a live 6-month page failed "too short" on both attempts under a scaled target. Paragraphs
# and sentences mean the same thing in every language, so the same structure yields each language's own
# natural length. The word floor stays underneath as a safety net, never as the instruction.
STRUCTURAL_PERIODS = frozenset({"6-months", "yearly"})


def _length_line(period: str, languages: tuple, shape: str) -> str:
    if period in STRUCTURAL_PERIODS:
        return (f"Length, as structure rather than a word count: {shape}. Write the same content in every "
                "language and let each one take the words it needs - Devanagari says the same thing in "
                "fewer words than English, and Marathi in fewer again. Never pad to reach a length.")
    counts = "; ".join(f"{LANGUAGE_NAMES[code]} {target_words(period, code)[0]}-{target_words(period, code)[1]} words"
                       for code in languages)
    return (f"Length: {counts}. {shape}. These differ because the same content takes fewer words in "
            "Devanagari, and fewer again in Marathi, which compounds what Hindi writes separately. Say "
            "the same things in each language; do not pad the shorter ones to match the longer.")


def build_user_prompt(brief: dict, languages: tuple[str, ...], feedback: list[str] | None = None) -> str:
    rashi, period = brief["rashi"], brief["period"]
    # base_period, NOT THE RAW SLUG. _PERIOD_GUIDE is keyed by the KIND of page - how long it is and
    # what shape - and a dated day ("2026-12-02") is a daily page generated a day early for the
    # video feed. This read the slug directly and raised KeyError on the first one, because until
    # now every generated period WAS its own kind: dated months and years are written by hand and
    # never reach this function. base_period is exactly the question being asked here.
    what, length = _PERIOD_GUIDE[base_period(period["slug"])]
    codes = ", ".join(f"{LANGUAGE_NAMES[code]} (`{code}`)" for code in languages)
    if period["start_date"] == period["end_date"]:
        dates = f"It covers {period['start_date']}."
    else:
        dates = f"It covers {period['start_date']} to {period['end_date']} inclusive."
    parts = [
        f"Write {what} for {rashi['name']} rashi ({rashi['key']}, {rashi['devanagari']}). {dates}",
        f"Languages: {codes}.",
        _length_line(period["slug"], languages, length),
        "Transit brief (the only source of astrological facts):\n<data>\n" + compact_json(brief) + "\n</data>",
    ]
    # MARATHI ONLY, and only when Marathi is actually being written. Attaching three Marathi readings to
    # an English or Hindi call would spend the tokens and teach the wrong language.
    if "mr" in languages:
        from app.ai.prompts import MARATHI_STYLE_EXAMPLES

        parts.append(MARATHI_STYLE_EXAMPLES)
    if feedback:
        issues = "\n".join(f"- {issue}" for issue in feedback)
        parts.append(
            "Your previous draft was rejected by the automatic checker for the reasons below. Write the whole page "
            "again in every language. Fix these by copying the fact from the brief or by leaving the detail out:\n" + issues
        )
    return "\n\n".join(parts)
