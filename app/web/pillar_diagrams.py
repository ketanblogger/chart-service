"""The thirteen diagrams on /astrology, as INLINE SVG drawn from our own geometry.

INLINE SVG RATHER THAN RENDERED IMAGES, and the reason is the week's most expensive mistake. The
book covers are rendered to WebP through Playwright, and the first six came out as rows of empty
boxes while the build reported success: a file:// font cannot be fetched from an opaque origin, and
the Latin text fell back to a system sans so the output looked plausible. Every one of those
diagrams carries Devanagari labels on the Hindi and Marathi pages, so rendering them the same way
would be walking back into the same hole thirteen times.

Inline SVG has none of that failure mode - the labels are text in the page, drawn with the webfont
the site already serves, so a missing font is a visibly wrong page rather than a silently wrong
image. It is also lighter than thirteen raster files, needs no build step, and scales on a phone.

WHAT THESE ARE NOT. They are schematic, not computed: the zodiac wheel is twelve equal segments
because the signs ARE twelve equal segments, but the precession figure is a drawing of an idea and
the ayanamsa gap is drawn to scale only because 24 degrees happens to be legible. Where a figure
would imply a precision it does not have, it is drawn plainly instead of dressed up. Nothing here
is traced from anybody's artwork; the repository is public and AGPL, and the proprietor's rule is
that external art needs a credits file - the honest way to need no credits file is to draw it.

LABELS COME FROM THE COPY LAYER, never from here, so a Marathi page gets Marathi labels. A diagram
whose labels are hardcoded English is the i18n bug this site has already had once.
"""

from __future__ import annotations

import math

#: The palette, matching app/web/book_cover.py so the page and the covers look like one site.
PRIMARY = "#5b2d90"
ACCENT = "#c9972b"
SAFFRON = "#e8821a"
INK = "#2d2a32"
MUTED = "#8a8694"
PAPER = "#fdfbf7"


def _n(value: float) -> str:
    """Trim a coordinate: 185.5 -> "185.5", 200.0 -> "200". Keeps the markup readable and small."""
    return f"{value:.2f}".rstrip("0").rstrip(".")


def _polar(cx: float, cy: float, radius: float, degrees: float) -> tuple[float, float]:
    """Screen coordinates for an angle measured anticlockwise from the 3 o'clock position."""
    rad = math.radians(degrees)
    return cx + radius * math.cos(rad), cy - radius * math.sin(rad)


def _open(width: int, height: int, title: str, desc: str, cls: str) -> list[str]:
    """The opening tag and the two accessibility elements every figure here has.

    role="img" with a <title> and a <desc> is what makes an inline SVG readable to a screen reader
    at all - without them it is an unlabelled jumble of paths, which is worse than an <img> with an
    alt attribute rather than better. The text comes from the copy layer in the reader's language.
    """
    return [
        f'<svg class="fig fig--{cls}" viewBox="0 0 {width} {height}" role="img" '
        f'aria-labelledby="{cls}-t {cls}-d" xmlns="http://www.w3.org/2000/svg">',
        f'<title id="{cls}-t">{title}</title><desc id="{cls}-d">{desc}</desc>',
    ]


def _sign_label(index0: int, lang: str) -> str:
    """"Mesha" in English, "मेष" on a Devanagari page - from the engine's own table.

    THE ENGINE IS THE SOURCE OF THESE NAMES. Twelve sign names typed into a diagram module is a
    second list that can disagree with the charts on every other page of the site, and the version
    that is wrong is always the copy nobody thought to check.
    """
    from app.engine.constants import sign_info

    info = sign_info(index0)
    return info["devanagari"] if lang in ("hi", "mr") else info["name"]


def _graha_label(key: str, lang: str) -> str:
    from app.engine.constants import graha_name

    info = graha_name(key)
    return info["devanagari"] if lang in ("hi", "mr") else info["name"]


#: The ruling planet of each sign, in sign order, as the engine keys them.
_RULERS = ("Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury",
           "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter")


def zodiac_wheel(lang: str, title: str, desc: str) -> str:
    """Twelve equal segments, each with its sign and its ruling planet.

    Equal segments because the signs ARE equal: 30 degrees each, by definition, in every tradition
    on the page. (The CONSTELLATIONS behind them are wildly unequal, which is a different fact and
    one the sidereal-versus-tropical figure is the right place for.)
    """
    size, cx, cy, outer, inner = 460, 230, 230, 205, 140
    out = _open(size, size, title, desc, "wheel")
    out.append(f'<circle cx="{cx}" cy="{cy}" r="{_n(outer)}" fill="{PAPER}" stroke="{PRIMARY}" '
               f'stroke-width="1.5"/>')
    out.append(f'<circle cx="{cx}" cy="{cy}" r="{_n(inner)}" fill="none" stroke="{MUTED}" '
               f'stroke-width="0.75"/>')
    for i in range(12):
        # Aries starts at the 3 o'clock position and the signs run anticlockwise, which is the
        # direction the zodiac actually runs - clockwise would be a prettier diagram of a wrong sky.
        start = i * 30
        x1, y1 = _polar(cx, cy, inner, start)
        x2, y2 = _polar(cx, cy, outer, start)
        out.append(f'<line x1="{_n(x1)}" y1="{_n(y1)}" x2="{_n(x2)}" y2="{_n(y2)}" '
                   f'stroke="{PRIMARY}" stroke-width="0.75"/>')
        mid = start + 15
        tx, ty = _polar(cx, cy, (outer + inner) / 2 + 8, mid)
        out.append(f'<text x="{_n(tx)}" y="{_n(ty)}" class="fig__sign" text-anchor="middle">'
                   f'{_sign_label(i, lang)}</text>')
        rx, ry = _polar(cx, cy, (outer + inner) / 2 - 16, mid)
        out.append(f'<text x="{_n(rx)}" y="{_n(ry)}" class="fig__ruler" text-anchor="middle">'
                   f'{_graha_label(_RULERS[i], lang)}</text>')
    out.append("</svg>")
    return "".join(out)


#: The ayanamsa, in degrees, as the figure draws it. Read from the engine rather than typed, because
#: it grows by a degree every 72 years and a number typed here would quietly become wrong - the same
#: class of mistake as a pinned count that grows with the date.
def _ayanamsa_degrees() -> float:
    try:
        import datetime as dt

        from app.engine import core

        now = dt.datetime.now(dt.timezone.utc)
        value = float(core.ayanamsa(core.julian_day(now)))
        if 20.0 < value < 30.0:
            return value
    except Exception:          # noqa: BLE001 - a figure must never be the thing that breaks a page
        pass
    return 24.2                # Lahiri, around 2026; only reached if the engine cannot be asked


def sidereal_vs_tropical(lang: str, title: str, desc: str) -> str:
    """Two rings of twelve, offset by the real ayanamsa, with the gap marked.

    This is the figure that answers "why is my sign different", which is the single most common
    question about astrology there is, and the one place on the page where a diagram does more than
    prose can.
    """
    # WIDER THAN IT IS TALL, on purpose: the ayanamsa label sits outside the rings on the right,
    # and in a square viewBox it was clipped to "24." - a figure whose whole point is the size of
    # the gap, printing a number with its digits cut off.
    cx, cy = 230, 230
    gap = _ayanamsa_degrees()
    out = _open(520, 460, title, desc, "zodiacs")
    for ring, (r_in, r_out, offset, colour) in enumerate((
            (150, 205, 0.0, PRIMARY),        # tropical: 0 Aries at the equinox
            (85, 148, -gap, SAFFRON))):      # sidereal: the same signs, rotated back by the ayanamsa
        out.append(f'<circle cx="{cx}" cy="{cy}" r="{_n(r_out)}" fill="none" stroke="{colour}" '
                   f'stroke-width="1.25"/>')
        out.append(f'<circle cx="{cx}" cy="{cy}" r="{_n(r_in)}" fill="none" stroke="{colour}" '
                   f'stroke-width="0.75"/>')
        for i in range(12):
            start = i * 30 + offset
            x1, y1 = _polar(cx, cy, r_in, start)
            x2, y2 = _polar(cx, cy, r_out, start)
            out.append(f'<line x1="{_n(x1)}" y1="{_n(y1)}" x2="{_n(x2)}" y2="{_n(y2)}" '
                       f'stroke="{colour}" stroke-width="0.6"/>')
            tx, ty = _polar(cx, cy, (r_in + r_out) / 2, start + 15)
            out.append(f'<text x="{_n(tx)}" y="{_n(ty)}" class="fig__small" text-anchor="middle">'
                       f'{_sign_label(i, lang)}</text>')
    # The gap itself, drawn as an arc between the two zero points and labelled with the number.
    ax, ay = _polar(cx, cy, 215, 0)
    bx, by = _polar(cx, cy, 215, -gap)
    out.append(f'<path d="M {_n(ax)} {_n(ay)} A 215 215 0 0 1 {_n(bx)} {_n(by)}" fill="none" '
               f'stroke="{ACCENT}" stroke-width="2.5"/>')
    lx, ly = _polar(cx, cy, 243, -gap / 2)
    out.append(f'<text x="{_n(lx)}" y="{_n(ly)}" class="fig__gap" text-anchor="middle">'
               f'{gap:.1f}&#176;</text>')
    out.append("</svg>")
    return "".join(out)


def precession(lang: str, title: str, desc: str, labels: dict) -> str:
    """The Earth's axis sweeping a cone - why the two zodiacs separate at all."""
    out = _open(460, 300, title, desc, "precession")
    out.append(f'<ellipse cx="230" cy="70" rx="95" ry="26" fill="none" stroke="{MUTED}" '
               f'stroke-width="1" stroke-dasharray="4 3"/>')
    out.append(f'<line x1="230" y1="230" x2="150" y2="62" stroke="{PRIMARY}" stroke-width="2.5"/>')
    out.append(f'<line x1="230" y1="230" x2="310" y2="78" stroke="{PRIMARY}" stroke-width="1" '
               f'stroke-dasharray="3 3"/>')
    out.append(f'<circle cx="230" cy="230" r="46" fill="{PAPER}" stroke="{PRIMARY}" stroke-width="1.5"/>')
    out.append(f'<ellipse cx="230" cy="230" rx="46" ry="14" fill="none" stroke="{MUTED}" stroke-width="0.75"/>')
    out.append(f'<path d="M 300 76 A 95 26 0 0 0 172 60" fill="none" stroke="{ACCENT}" '
               f'stroke-width="2" marker-end="url(#arw)"/>')
    out.append(f'<defs><marker id="arw" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" '
               f'markerHeight="6" orient="auto"><path d="M 0 0 L 10 5 L 0 10 z" fill="{ACCENT}"/>'
               f'</marker></defs>')
    out.append(f'<text x="230" y="36" class="fig__small" text-anchor="middle">{labels["cycle"]}</text>')
    out.append(f'<text x="230" y="292" class="fig__small" text-anchor="middle">{labels["rate"]}</text>')
    out.append("</svg>")
    return "".join(out)


def chart_from_birth(lang: str, title: str, desc: str, labels: dict) -> str:
    """Three inputs, one chart. The figure that says why birth time is not an optional field."""
    out = _open(520, 220, title, desc, "inputs")
    for i, key in enumerate(("date", "time", "place")):
        y = 40 + i * 62
        out.append(f'<rect x="16" y="{y - 22}" width="150" height="44" rx="8" fill="{PAPER}" '
                   f'stroke="{PRIMARY}" stroke-width="1.25"/>')
        out.append(f'<text x="91" y="{y + 5}" class="fig__small" text-anchor="middle">'
                   f'{labels[key]}</text>')
        out.append(f'<line x1="172" y1="{y}" x2="250" y2="110" stroke="{MUTED}" stroke-width="1"/>')
    out.append(f'<rect x="258" y="34" width="152" height="152" fill="{PAPER}" stroke="{PRIMARY}" '
               f'stroke-width="1.5"/>')
    out.append(f'<path d="M 258 34 L 410 186 M 410 34 L 258 186 M 334 34 L 258 110 L 334 186 '
               f'L 410 110 Z" fill="none" stroke="{PRIMARY}" stroke-width="1"/>')
    out.append(f'<text x="334" y="26" class="fig__small" text-anchor="middle">{labels["chart"]}</text>')
    out.append(f'<text x="334" y="206" class="fig__ruler" text-anchor="middle">{labels["lagna"]}</text>')
    out.append("</svg>")
    return "".join(out)


def houses_from_lagna(lang: str, title: str, desc: str, labels: dict) -> str:
    """The North Indian diamond with its houses numbered from the lagna at top centre."""
    out = _open(360, 360, title, desc, "houses")
    out.append(f'<rect x="10" y="10" width="340" height="340" fill="{PAPER}" stroke="{PRIMARY}" '
               f'stroke-width="1.5"/>')
    out.append(f'<path d="M 10 10 L 350 350 M 350 10 L 10 350 M 180 10 L 10 180 L 180 350 '
               f'L 350 180 Z" fill="none" stroke="{PRIMARY}" stroke-width="1"/>')
    # House centres in the North Indian arrangement, first house at top centre, running anticlockwise.
    centres = ((180, 70), (95, 40), (40, 95), (70, 180), (40, 265), (95, 320),
               (180, 290), (265, 320), (320, 265), (290, 180), (320, 95), (265, 40))
    for i, (x, y) in enumerate(centres, start=1):
        out.append(f'<text x="{x}" y="{y}" class="fig__house" text-anchor="middle">{i}</text>')
    out.append(f'<text x="180" y="100" class="fig__ruler" text-anchor="middle">{labels["lagna"]}</text>')
    out.append("</svg>")
    return "".join(out)


#: The nine Vimshottari periods, in their traditional order, with their lengths in years. The
#: ENGINE's table is the authority on this - these are here only to draw a bar of the right width,
#: and the test asserts they still add to 120 and match app/engine/dasha.py.
_VIMSHOTTARI = (("Ketu", 7), ("Venus", 20), ("Sun", 6), ("Moon", 10), ("Mars", 7),
                ("Rahu", 18), ("Jupiter", 16), ("Saturn", 19), ("Mercury", 17))


def dasha_timeline(lang: str, title: str, desc: str, labels: dict) -> str:
    """120 years as nine bars of their real proportions, with one period opened into its sub-periods.

    PROPORTIONAL, because that is the whole content of the figure: Venus runs 20 years and the Sun
    six, and a diagram with nine equal boxes would be a diagram of something that is not true.
    """
    out = _open(620, 200, title, desc, "dasha")
    total = sum(years for _, years in _VIMSHOTTARI)
    x = 20.0
    width = 580.0
    for i, (graha, years) in enumerate(_VIMSHOTTARI):
        w = width * years / total
        fill = ACCENT if graha == "Jupiter" else PAPER
        out.append(f'<rect x="{_n(x)}" y="40" width="{_n(w)}" height="46" fill="{fill}" '
                   f'stroke="{PRIMARY}" stroke-width="1"/>')
        out.append(f'<text x="{_n(x + w / 2)}" y="68" class="fig__small" text-anchor="middle">'
                   f'{_graha_label(graha, lang)}</text>')
        out.append(f'<text x="{_n(x + w / 2)}" y="104" class="fig__tiny" text-anchor="middle">'
                   f'{years}</text>')
        if graha == "Jupiter":
            # One mahadasha opened into its antardashas - the point being that the subdivision
            # exists, so the sub-bars are the nine grahas again in the same order.
            sub_x = 20.0
            for sub, sub_years in _VIMSHOTTARI:
                sw = 580.0 * sub_years / total
                out.append(f'<rect x="{_n(sub_x)}" y="132" width="{_n(sw)}" height="32" '
                           f'fill="{PAPER}" stroke="{SAFFRON}" stroke-width="0.75"/>')
                sub_x += sw
            out.append(f'<line x1="{_n(x)}" y1="86" x2="20" y2="132" stroke="{SAFFRON}" '
                       f'stroke-width="0.75"/>')
            out.append(f'<line x1="{_n(x + w)}" y1="86" x2="600" y2="132" stroke="{SAFFRON}" '
                       f'stroke-width="0.75"/>')
        x += w
    out.append(f'<text x="20" y="28" class="fig__small">{labels["maha"]}</text>')
    out.append(f'<text x="20" y="184" class="fig__small">{labels["antar"]}</text>')
    out.append("</svg>")
    return "".join(out)


def chart_styles(lang: str, title: str, desc: str, labels: dict) -> str:
    """North, South and East Indian, side by side, holding the same placements.

    THE SAME PLACEMENTS IS THE POINT, so all three carry the same marker: the Sun in the first
    house. A figure where the three diagrams showed different contents would teach the opposite of
    what the section says.
    """
    out = _open(640, 250, title, desc, "styles")
    sun = _graha_label("Sun", lang)
    # North: fixed houses, diamond.
    out.append(f'<rect x="20" y="40" width="170" height="170" fill="{PAPER}" stroke="{PRIMARY}" stroke-width="1.25"/>')
    out.append(f'<path d="M 20 40 L 190 210 M 190 40 L 20 210 M 105 40 L 20 125 L 105 210 L 190 125 Z" '
               f'fill="none" stroke="{PRIMARY}" stroke-width="0.9"/>')
    out.append(f'<text x="105" y="78" class="fig__tiny" text-anchor="middle">{sun}</text>')
    out.append(f'<text x="105" y="232" class="fig__small" text-anchor="middle">{labels["north"]}</text>')
    # South: fixed signs, ring of twelve boxes.
    out.append(f'<rect x="235" y="40" width="170" height="170" fill="{PAPER}" stroke="{PRIMARY}" stroke-width="1.25"/>')
    for i in range(1, 4):
        out.append(f'<line x1="{235 + i * 42.5}" y1="40" x2="{235 + i * 42.5}" y2="210" stroke="{PRIMARY}" stroke-width="0.9"/>')
        out.append(f'<line x1="235" y1="{40 + i * 42.5}" x2="405" y2="{40 + i * 42.5}" stroke="{PRIMARY}" stroke-width="0.9"/>')
    out.append(f'<rect x="277.5" y="82.5" width="85" height="85" fill="{PAPER}" stroke="none"/>')
    out.append(f'<text x="298" y="62" class="fig__tiny" text-anchor="middle">{sun}</text>')
    out.append(f'<line x1="277.5" y1="40" x2="320" y2="40" stroke="{ACCENT}" stroke-width="2.5"/>')
    out.append(f'<text x="320" y="232" class="fig__small" text-anchor="middle">{labels["south"]}</text>')
    # East: fixed houses, triangular compartments.
    out.append(f'<rect x="450" y="40" width="170" height="170" fill="{PAPER}" stroke="{PRIMARY}" stroke-width="1.25"/>')
    out.append(f'<path d="M 450 40 L 620 210 M 620 40 L 450 210 M 450 125 L 620 125 M 535 40 L 535 210" '
               f'fill="none" stroke="{PRIMARY}" stroke-width="0.9"/>')
    out.append(f'<text x="535" y="70" class="fig__tiny" text-anchor="middle">{sun}</text>')
    out.append(f'<text x="535" y="232" class="fig__small" text-anchor="middle">{labels["east"]}</text>')
    out.append("</svg>")
    return "".join(out)


def transit_over_moon(lang: str, title: str, desc: str, labels: dict) -> str:
    """Saturn's path crossing the natal Moon's degree - how a static chart yields dates."""
    out = _open(620, 190, title, desc, "transit")
    out.append(f'<line x1="30" y1="120" x2="590" y2="120" stroke="{MUTED}" stroke-width="1"/>')
    for i in range(5):
        x = 30 + i * 140
        out.append(f'<line x1="{x}" y1="112" x2="{x}" y2="128" stroke="{MUTED}" stroke-width="1"/>')
    out.append(f'<line x1="310" y1="48" x2="310" y2="150" stroke="{PRIMARY}" stroke-width="1.75" '
               f'stroke-dasharray="5 4"/>')
    out.append(f'<text x="310" y="40" class="fig__small" text-anchor="middle">{labels["moon"]}</text>')
    out.append(f'<path d="M 40 150 C 200 150 180 72 310 72 C 440 72 420 150 580 150" fill="none" '
               f'stroke="{SAFFRON}" stroke-width="2.25"/>')
    out.append(f'<circle cx="310" cy="72" r="5" fill="{ACCENT}"/>')
    out.append(f'<text x="60" y="168" class="fig__small">{labels["saturn"]}</text>')
    out.append(f'<text x="330" y="96" class="fig__tiny">{labels["crossing"]}</text>')
    out.append("</svg>")
    return "".join(out)


def sade_sati(lang: str, title: str, desc: str, labels: dict) -> str:
    """The three signs Saturn passes through, with the natal Moon in the middle one."""
    out = _open(560, 200, title, desc, "sadesati")
    for i, key in enumerate(("before", "moon", "after")):
        x = 40 + i * 160
        fill = ACCENT if key == "moon" else PAPER
        out.append(f'<rect x="{x}" y="50" width="140" height="90" fill="{fill}" stroke="{PRIMARY}" '
                   f'stroke-width="1.25" opacity="{0.35 if key == "moon" else 1}"/>')
        out.append(f'<rect x="{x}" y="50" width="140" height="90" fill="none" stroke="{PRIMARY}" stroke-width="1.25"/>')
        out.append(f'<text x="{x + 70}" y="100" class="fig__small" text-anchor="middle">{labels[key]}</text>')
    out.append(f'<path d="M 40 160 L 520 160" stroke="{SAFFRON}" stroke-width="2.25" marker-end="url(#arw2)"/>')
    out.append(f'<defs><marker id="arw2" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" '
               f'markerHeight="6" orient="auto"><path d="M 0 0 L 10 5 L 0 10 z" fill="{SAFFRON}"/></marker></defs>')
    out.append(f'<text x="280" y="186" class="fig__small" text-anchor="middle">{labels["span"]}</text>')
    out.append(f'<text x="280" y="38" class="fig__tiny" text-anchor="middle">{labels["saturn"]}</text>')
    out.append("</svg>")
    return "".join(out)


def bazi_pillars(lang: str, title: str, desc: str, labels: dict) -> str:
    """Four pillars, each a stem over a branch: the eight characters of a BaZi reading."""
    out = _open(520, 250, title, desc, "bazi")
    for i, key in enumerate(("year", "month", "day", "hour")):
        x = 30 + i * 120
        out.append(f'<text x="{x + 45}" y="36" class="fig__small" text-anchor="middle">{labels[key]}</text>')
        out.append(f'<rect x="{x}" y="50" width="90" height="70" fill="{PAPER}" stroke="{PRIMARY}" stroke-width="1.25"/>')
        out.append(f'<rect x="{x}" y="120" width="90" height="70" fill="{PAPER}" stroke="{PRIMARY}" stroke-width="1.25"/>')
        out.append(f'<text x="{x + 45}" y="92" class="fig__tiny" text-anchor="middle">{labels["stem"]}</text>')
        out.append(f'<text x="{x + 45}" y="162" class="fig__tiny" text-anchor="middle">{labels["branch"]}</text>')
    out.append(f'<text x="260" y="224" class="fig__small" text-anchor="middle">{labels["eight"]}</text>')
    out.append("</svg>")
    return "".join(out)


def tzolkin(lang: str, title: str, desc: str, labels: dict) -> str:
    """Thirteen numbers against twenty day-signs: two cogs whose teeth are the counts themselves."""
    out = _open(520, 300, title, desc, "tzolkin")
    for cx, teeth, radius, colour, key in ((170, 13, 85, PRIMARY, "thirteen"), (350, 20, 105, SAFFRON, "twenty")):
        out.append(f'<circle cx="{cx}" cy="150" r="{radius}" fill="{PAPER}" stroke="{colour}" stroke-width="1.5"/>')
        for i in range(teeth):
            angle = 360 * i / teeth
            x1, y1 = _polar(cx, 150, radius, angle)
            x2, y2 = _polar(cx, 150, radius + 11, angle)
            out.append(f'<line x1="{_n(x1)}" y1="{_n(y1)}" x2="{_n(x2)}" y2="{_n(y2)}" stroke="{colour}" stroke-width="2.5"/>')
        out.append(f'<text x="{cx}" y="156" class="fig__small" text-anchor="middle">{labels[key]}</text>')
    out.append(f'<text x="260" y="282" class="fig__small" text-anchor="middle">{labels["cycle"]}</text>')
    out.append("</svg>")
    return "".join(out)


#: The four aspects the figure draws, as (degrees, label key). Western practice uses more; these are
#: the ones every school agrees on, which is the honest set for an explainer.
_ASPECTS = ((60, "sextile"), (90, "square"), (120, "trine"), (180, "opposition"))


def aspects(lang: str, title: str, desc: str, labels: dict) -> str:
    """Chords across a circle at 60, 90, 120 and 180 degrees, each labelled."""
    cx = cy = 160
    out = _open(500, 330, title, desc, "aspects")
    out.append(f'<circle cx="{cx}" cy="{cy}" r="130" fill="{PAPER}" stroke="{PRIMARY}" stroke-width="1.25"/>')
    for i, (degrees, key) in enumerate(_ASPECTS):
        ax, ay = _polar(cx, cy, 130, 90)
        bx, by = _polar(cx, cy, 130, 90 - degrees)
        colour = (SAFFRON, ACCENT, PRIMARY, INK)[i]
        out.append(f'<line x1="{_n(ax)}" y1="{_n(ay)}" x2="{_n(bx)}" y2="{_n(by)}" stroke="{colour}" stroke-width="1.75"/>')
        out.append(f'<circle cx="{_n(bx)}" cy="{_n(by)}" r="4.5" fill="{colour}"/>')
        out.append(f'<text x="330" y="{72 + i * 46}" class="fig__small">{labels[key]} &#183; {degrees}&#176;</text>')
        out.append(f'<line x1="300" y1="{67 + i * 46}" x2="322" y2="{67 + i * 46}" stroke="{colour}" stroke-width="2.5"/>')
    out.append(f'<circle cx="{_n(ax)}" cy="{_n(ay)}" r="5.5" fill="{PRIMARY}"/>')
    out.append("</svg>")
    return "".join(out)


def systems_map(lang: str, title: str, desc: str, labels: dict) -> str:
    """How the traditions descend - and which two descend from somewhere else entirely."""
    out = _open(640, 330, title, desc, "map")

    def box(x, y, w, key, colour=PRIMARY):
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="42" rx="6" fill="{PAPER}" '
                   f'stroke="{colour}" stroke-width="1.25"/>')
        out.append(f'<text x="{x + w / 2}" y="{y + 26}" class="fig__small" text-anchor="middle">'
                   f'{labels[key]}</text>')

    def link(x1, y1, x2, y2):
        out.append(f'<path d="M {x1} {y1} C {x1} {(y1 + y2) / 2} {x2} {(y1 + y2) / 2} {x2} {y2}" '
                   f'fill="none" stroke="{MUTED}" stroke-width="1.1"/>')

    box(170, 14, 180, "babylon")
    box(150, 104, 220, "hellenistic")
    link(260, 56, 260, 104)
    box(16, 198, 150, "india")
    box(186, 198, 150, "west")
    box(356, 198, 150, "arabic")
    for x in (91, 261, 431):
        link(260, 146, x, 198)
    box(356, 272, 150, "tajik")
    link(431, 240, 431, 272)
    link(91, 240, 91, 272)
    box(16, 272, 150, "jyotish")
    # The two that are NOT in this family, drawn apart from it on purpose.
    box(520, 104, 110, "china", SAFFRON)
    box(520, 198, 110, "maya", SAFFRON)
    out.append("</svg>")
    return "".join(out)


#: id -> (renderer, the label keys it needs). THE KEYS ARE DECLARED HERE so the copy layer can be
#: checked against them for all three languages: a diagram with a missing label draws an empty space
#: and says nothing about it, which is exactly the kind of silent hole a test has to close.
DIAGRAMS = {
    "zodiac-wheel": (zodiac_wheel, ()),
    "sidereal-vs-tropical": (sidereal_vs_tropical, ()),
    "precession": (precession, ("cycle", "rate")),
    "chart-from-birth": (chart_from_birth, ("date", "time", "place", "chart", "lagna")),
    "houses-from-lagna": (houses_from_lagna, ("lagna",)),
    "dasha-timeline": (dasha_timeline, ("maha", "antar")),
    "chart-styles": (chart_styles, ("north", "south", "east")),
    "transit-over-moon": (transit_over_moon, ("moon", "saturn", "crossing")),
    "sade-sati": (sade_sati, ("before", "moon", "after", "span", "saturn")),
    "bazi-pillars": (bazi_pillars, ("year", "month", "day", "hour", "stem", "branch", "eight")),
    "tzolkin": (tzolkin, ("thirteen", "twenty", "cycle")),
    "aspects": (aspects, ("sextile", "square", "trine", "opposition")),
    "systems-map": (systems_map, ("babylon", "hellenistic", "india", "west", "arabic", "tajik",
                                  "jyotish", "china", "maya")),
}


def render(figure_id: str, lang: str, title: str, desc: str, labels: dict | None = None) -> str:
    """One figure, as a string of SVG. Unknown id -> KeyError, which is a template bug, not a page."""
    renderer, needed = DIAGRAMS[figure_id]
    labels = labels or {}
    if not needed:
        return renderer(lang, title, desc)
    return renderer(lang, title, desc, labels)


__all__ = ["DIAGRAMS", "render"]
