"""Every Indian place with a thousand people or more, for the birth-place field.

WHY THIS EXISTS BESIDE cities.py. The hand-kept list in that module has 137 entries. It is the right
size for the panchang and festival dropdowns, which ask "which city do you want this FOR" and are
better for being short. It is the wrong list for a required birth-place field: Bhiwandi has 874,000
people and Dewas 290,000, and neither was in it, so for anybody born there the form simply ended.

7,206 places, from GeoNames cities1000 (CC BY 4.0 - see docs/CREDITS.md). Built by
scripts/build_places.py and shipped with the site: NO EXTERNAL CALL IS MADE FOR A PLACE, at request
time or ever. A birth chart has to be computable on a phone with a bad connection, and a reader's
birth place is not something to hand to somebody else's geocoder.

VILLAGES ARE NOT IN IT, and the form says so plainly rather than pretending. A place a few tens of
kilometres away changes a chart by a minute or two of arc - well below anything a reading reports -
so the honest instruction is "pick the nearest town", said in those words with the reason attached.
"""

from __future__ import annotations

import json
import unicodedata
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).with_name("places_in.json")
TIMEZONE = "Asia/Kolkata"


@lru_cache(maxsize=1)
def _raw() -> dict:
    return json.loads(DATA.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def places() -> list[dict]:
    """[{"name", "state", "lat", "lon", "tz", "deva"}], biggest place first."""
    data = _raw()
    states = data["states"]
    return [{"name": row[0], "state": states[row[1]], "lat": row[2], "lon": row[3],
             "tz": TIMEZONE, "deva": row[4] if len(row) > 4 else ""}
            for row in data["places"]]


def payload() -> dict:
    """Exactly what ships to the browser: the compact form, unexpanded.

    248 KB as it stands and 104 KB over the wire. Expanded into one object per place it is 656 KB,
    and the key names were three quarters of those bytes.
    """
    data = _raw()
    # THE ALIASES TRAVEL WITH THE PLACES, so the browser matches "Bombay" too. The reader's
    # suggestion list is filterCities() in render.js, not search() here - fixing only the Python
    # would have left every visitor still being told Bombay does not exist while the tests passed.
    # Appended as a sixth field on the ~33 rows that have one, which is a few hundred bytes on a
    # 248 KB payload.
    rows = []
    for row in data.get("places", []):
        extra = aliases_for(row[0])
        rows.append([*row, " ".join(extra)] if extra else row)
    return {**data, "places": rows}



#: THE NAME SOMEBODY ACTUALLY TYPES FOR THEIR BIRTHPLACE. Nineteen of the twenty-two best-known
#: renamings found NOTHING before this: Bombay, Bangalore, Calcutta, Madras, Gurgaon, Allahabad,
#: Cochin, Trivandrum - while the official name was present in the data every time.
#:
#: This matters more here than on most sites. A birthplace is where somebody was born, decades ago,
#: and the person filling in a sade sati or marriage form is often older than the renaming. Telling
#: them Bombay does not exist is both wrong and the exact moment they leave.
#:
#: NOT FUZZY MATCHING, which is what was proposed and what I nearly argued against building at all.
#: A rename is a known fact with a known answer, so it is a table; a misspelling is a guess, and a
#: guess that silently picks the wrong town puts a chart in the wrong place. Those are separate
#: problems and this is only the first.
#:
#: Keyed by the name as the dataset spells it, so a row that is missing from the data simply has no
#: aliases rather than inventing a place.
_ALIASES = {
    "Mumbai": ("Bombay",),
    "Bengaluru": ("Bangalore",),
    "Kolkata": ("Calcutta",),
    "Chennai": ("Madras",),
    "Pune": ("Poona",),
    "Mysuru": ("Mysore",),
    "Gurugram": ("Gurgaon",),
    "Hubballi": ("Hubli",),
    "Vadodara": ("Baroda",),
    "Thiruvananthapuram": ("Trivandrum",),
    "Kochi": ("Cochin",),
    "Puducherry": ("Pondicherry", "Pondy"),
    "Shimla": ("Simla",),
    "Prayagraj": ("Allahabad",),
    "Guwahati": ("Gauhati",),
    "Varanasi": ("Benares", "Banaras", "Kashi"),
    "Kanpur": ("Cawnpore",),
    "Mangaluru": ("Mangalore",),
    "Belagavi": ("Belgaum",),
    "Kalaburagi": ("Gulbarga",),
    "Ballari": ("Bellary",),
    "Thane": ("Thana",),
    "Vasai-Virar": ("Vasai", "Virar", "Bassein"),
    "Navi Mumbai": ("New Bombay",),
    "Ahmedabad": ("Amdavad",),
    "Vijayawada": ("Bezawada",),
    "Kozhikode": ("Calicut",),
    "Thrissur": ("Trichur",),
    "Tiruchirappalli": ("Trichy", "Trichinopoly"),
    "Visakhapatnam": ("Vizag", "Waltair"),
    "Shivamogga": ("Shimoga",),
    # NOT HERE: Tumakuru, which is simply absent from the dataset, so an alias for it would point at
    # nothing - that is a missing-town problem, not a renaming one. And not Odisha, which is a
    # state: this table is places, and a state entry would offer a state as a birthplace.
}


def aliases_for(name: str) -> tuple[str, ...]:
    """Former or colloquial names for this place, or an empty tuple."""
    return _ALIASES.get(name, ())

# ---- matching ---------------------------------------------------------------------------------------

#: Devanagari to Latin, letter by letter. NOT a transliteration scheme anybody would publish - it is a
#: SEARCH KEY, and it only has to put "पुणे" and "Pune" in the same place.
#:
#: Only 797 of the 7,206 places carry a Hindi or Marathi name in GeoNames, so a reader typing their own
#: town in their own script matches by this path far more often than by a stored name. That is why it
#: exists at all.
_DEVA = {
    "अ": "a", "आ": "a", "इ": "i", "ई": "i", "उ": "u", "ऊ": "u", "ऋ": "ri", "ए": "e", "ऐ": "ai",
    "ओ": "o", "औ": "au", "ा": "a", "ि": "i", "ी": "i", "ु": "u", "ू": "u", "ृ": "ri", "े": "e",
    "ै": "ai", "ो": "o", "ौ": "au",
    "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "n", "च": "ch", "छ": "chh", "ज": "j", "झ": "jh",
    "ञ": "n", "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n", "त": "t", "थ": "th", "द": "d",
    "ध": "dh", "न": "n", "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m", "य": "y", "र": "r",
    "ल": "l", "ळ": "l", "व": "v", "श": "sh", "ष": "sh", "स": "s", "ह": "h",
    "ः": "h", "ँ": "n", "्": "", "़": "",
    "०": "0", "१": "1", "२": "2", "३": "3", "४": "4", "५": "5", "६": "6", "७": "7", "८": "8", "९": "9",
}

#: The anusvara takes the sound of what follows it: मुंबई is Mumbai, not Munbai. Before a labial it is
#: an m, otherwise an n - which is the whole of the rule for place names.
_LABIALS = "पफबभम"


#: The vowel LETTERS, as opposed to the matras that hang off a consonant.
_VOWELS = "अआइईउऊऋएऐओऔ"
_CONSONANTS = "कखगघङचछजझञटठडढणतथदधनपफबभमयरलळवशषसह"


def transliterate(text: str) -> str:
    """Devanagari to a Latin search key. Latin text passes through unchanged.

    THE INHERENT VOWEL IS THE WHOLE DIFFICULTY. Every Devanagari consonant carries an unwritten "a",
    and Hindi then deletes most of them: नागपूर is Nagpur, not Nagapura. Writing them all in gives
    nonsense, and leaving them all out turns मुंबई into "mumbi" - which is how this first shipped and
    why Mumbai came second to Navi Mumbai in its own search.

    The rule that covers place names: sound the inherent "a" ONLY before a standalone vowel letter,
    where it is always pronounced, and leave it out everywhere else, where it usually is not. That is
    not Hindi phonology; it is the approximation that puts the most place names in the right bucket,
    and `key` below is tolerant enough to absorb the rest.
    """
    out = []
    for position, char in enumerate(text):
        following = text[position + 1] if position + 1 < len(text) else ""
        if char == "ं":
            out.append("m" if following in _LABIALS else "n")
            continue
        out.append(_DEVA.get(char, char))
        if char in _CONSONANTS and following in _VOWELS:
            out.append("a")
    return "".join(out)


def key(text: str) -> str:
    """The form two spellings of one place have in common.

    WHAT IT FLATTENS, and why each one earns its place:
      - case, accents, spaces, hyphens and apostrophes       (Pimpri-Chinchwad / pimpri chinchwad)
      - Devanagari, through `transliterate`                   (पुणे -> pune)
      - m and n, which the anusvara rule cannot always settle (Mumbai / Munbai)
      - a trailing 'a', which Hindi drops and English keeps   (Satara / Satar)

    IT DOES NOT COLLAPSE DOUBLED LETTERS, though an earlier version did, on the theory that it would
    absorb Alleppey/Alepey. Measured, it did the opposite: matching got WORSE (99.2% to 99.6% of the
    Devanagari names finding their own place) and "zzzz" collapsed to "z", which then matched every
    city with a z in it. A tolerance nobody measured, costing accuracy and precision at once.
    It is deliberately lossy. Two different places can share a key, and that is fine: this decides
    what to OFFER somebody, never what to compute a chart from.
    """
    text = transliterate(text).lower()
    text = unicodedata.normalize("NFKD", text)
    text = "".join(char for char in text if not unicodedata.combining(char))
    text = "".join(char for char in text if char.isalnum())
    # m/n: the anusvara rule cannot always settle which one a speller chose.
    # v/w: Devanagari has one letter for both, English spellings of Indian places use either, and
    #      देवास is written Dewas.
    settled = text.replace("m", "n").replace("w", "v")
    return settled[:-1] if len(settled) > 3 and settled.endswith("a") else settled


@lru_cache(maxsize=1)
def _index() -> dict[str, dict]:
    found: dict[str, dict] = {}
    for place in places():
        for spelling in (place["name"], place["deva"]):
            if spelling:
                found.setdefault(key(spelling), place)
        # "Belagavi (Belgaum)" is findable by either half, the way the curated list already allowed.
        for part in place["name"].replace(")", "").split("("):
            if part.strip():
                found.setdefault(key(part), place)
    return found


def find(name: str) -> dict | None:
    """The place a submitted name means, or None. Exact-ish: this resolves, it does not suggest."""
    return _index().get(key(name or ""))


def search(query: str, limit: int = 50) -> list[dict]:
    """Places to offer for what somebody has typed so far, best first.

    Mirrors filterCities() in render.js, which is what actually runs for a reader - this exists so the
    behaviour can be tested in Python and so a server-side caller has the same answer. The order is
    the one the data ships in (largest place first), so between two Nashiks the bigger one leads.
    """
    wanted = key(query)
    if not wanted:
        return places()[:limit]
    starts, contains = [], []
    for place, keys in _keyed():
        for candidate in keys:
            if candidate.startswith(wanted):
                starts.append(place)
                break
            if wanted in candidate:
                contains.append(place)
                break
    return (starts + contains)[:limit]


@lru_cache(maxsize=1)
def _keyed() -> tuple[tuple[dict, tuple[str, ...]], ...]:
    """Every place with its search keys, computed ONCE.

    `key` is cheap and 7,206 places times two spellings is not: recomputing them per keystroke made
    the suite's own measurement of this function take longer than the rest of the suite put together.
    render.js caches the same thing on each city object for the same reason - there it is a phone
    doing the work on every keypress.
    """
    out = []
    for place in places():
        spellings = (place["name"], place["deva"], *aliases_for(place["name"]))
        keys = tuple(key(spelling) for spelling in spellings if spelling)
        out.append((place, keys))
    return tuple(out)

# ---- did you mean -----------------------------------------------------------------------------------

#: How far a typed name may be from a real one and still be offered. Two edits covers a dropped
#: letter, a doubled one and a swapped pair - "ichalkranji" for Ichalkaranji, "kolapur" for
#: Kolhapur. Three starts offering places that merely rhyme, which is worse than offering nothing:
#: a wrong suggestion that looks plausible is the one somebody taps.
_MAX_EDITS = 2

#: Below this many characters, everything is within two edits of everything. "pun" is two edits from
#: Pune, Puri, Buni and Pusa, so a suggestion row there is noise.
_MIN_LENGTH_FOR_SUGGESTIONS = 5


def _within(a: str, b: str, limit: int) -> int | None:
    """Edit distance between two keys, or None once it is certainly over `limit`.

    Bounded on purpose. The full matrix over 7,000 names on every keystroke is what makes a search
    feel broken on a cheap phone, so this bails out by length first and then by the best possible
    remaining score, and the caller only asks at all when nothing matched.
    """
    if abs(len(a) - len(b)) > limit:
        return None
    previous = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        current = [i]
        best = i
        for j, cb in enumerate(b, start=1):
            current.append(min(previous[j] + 1, current[j - 1] + 1,
                               previous[j - 1] + (ca != cb)))
            best = min(best, current[j])
        if best > limit:
            return None
        previous = current
    return previous[-1] if previous[-1] <= limit else None


def suggestions(query: str, limit: int = 3) -> list[dict]:
    """Real places within a couple of edits of what was typed, nearest first.

    FOR A HUMAN TO CHOOSE FROM, never to be picked automatically. A rename has one right answer and
    belongs in a table; a misspelling is a guess, and a guess applied silently puts somebody's chart
    in the wrong town - which is unrecoverable, because every date and every dasha after it is then
    consistent and wrong. Offering two or three and letting the reader tap one is a different thing:
    the person who knows where they were born makes the decision.

    Returns [] when the query is short, when it matches something already, or when nothing is close.
    """
    wanted = key(query)
    if len(wanted) < _MIN_LENGTH_FOR_SUGGESTIONS:
        return []
    if search(query, limit=1):
        return []                      # it matched; there is nothing to suggest

    scored: list[tuple[int, int, dict]] = []
    for index, (place, keys) in enumerate(_keyed()):
        best = None
        for candidate in keys:
            distance = _within(wanted, candidate, _MAX_EDITS)
            if distance is not None and (best is None or distance < best):
                best = distance
        if best is not None:
            # The data ships largest place first, so the index breaks ties towards the bigger town -
            # the same rule the ordinary search uses, for the same reason.
            scored.append((best, index, place))
    if not scored:
        return []

    # DISTANCE DECIDES WHO IS A CANDIDATE; SIZE DECIDES THE ORDER AMONG THEM.
    #
    # Pure edit distance put Punasa - a village - above Pune for "punay", because punas is one edit
    # away and pune is two. That is the metric being right and the answer being useless: the person
    # typing it means the city of three million. One edit is inside the noise of a typo; six orders
    # of magnitude of population is not.
    #
    # So candidates within one edit of the best are treated as equally close, and the data's own
    # order breaks the tie - it ships largest place first, which is the same rule the ordinary
    # search uses. A far-fetched suggestion still cannot get in, because the outer limit is two
    # edits either way, and the reader is choosing from two or three rather than being given one.
    best = min(distance for distance, _index, _place in scored)
    near = [row for row in scored if row[0] <= best + 1]
    near.sort(key=lambda row: row[1])
    return [place for _distance, _index, place in near[:limit]]
