"""The three AI astrologers' faces, drawn as SVG in this file.

WHY DRAWN AND NOT RENDERED OR SOURCED. This repository is public and AGPL: no stock art, nothing
traced, and no photograph of any person - which the decision of 5 December states twice. It is also
the rule the pillar page's thirteen diagrams follow, and for the same practical reason: an inline
SVG uses the page's own fonts and colours, so it cannot silently render as six tofu boxes the way
the book covers did when a headless browser could not fetch a font over file://.

THEY ARE DELIBERATELY NOT PORTRAITS. A photorealistic face would be a claim that somebody is there,
and nobody is - these are flat marks, closer to a seal or a sigil than to a person, each built from
the symbol of what that astrologer leads with: a dial for time, a flame for the remedies, two arcs
meeting for compatibility. A reader who looks at one for a second sees an emblem, not a man, which
is exactly the impression that is true.

EVERY COLOUR IS A BRAND TOKEN, so nothing here can drift from the palette or fall under the
contrast floor when the page's ground changes.
"""

from __future__ import annotations

#: Ink on the card's own ground. Gold is the single accent, as everywhere else on the site.
_INK = "var(--color-primary, #241B54)"
_GOLD = "var(--color-accent, #E0A526)"
_SOFT = "var(--color-tint, #F3EFFA)"


def _frame(body: str, title: str) -> str:
    """One 96x96 emblem, circular, with its name read out to a screen reader."""
    return (
        f'<svg class="persona__face" viewBox="0 0 96 96" role="img" aria-label="{title}" '
        f'focusable="false" xmlns="http://www.w3.org/2000/svg">'
        f'<circle cx="48" cy="48" r="46" fill="{_SOFT}" stroke="{_INK}" stroke-width="2"/>'
        f"{body}</svg>")


def kaal(title: str) -> str:
    """TIME: a dial. Twelve marks for the twelve signs, one hand on the running period."""
    marks = "".join(
        f'<line x1="48" y1="10" x2="48" y2="{16 if i % 3 else 19}" stroke="{_INK}" '
        f'stroke-width="{2 if i % 3 == 0 else 1.4}" stroke-linecap="round" '
        f'transform="rotate({i * 30} 48 48)" opacity="{0.9 if i % 3 == 0 else 0.5}"/>'
        for i in range(12))
    return _frame(
        f'<circle cx="48" cy="48" r="34" fill="none" stroke="{_INK}" stroke-width="1.2" opacity="0.35"/>'
        f"{marks}"
        # The hand sits at four o'clock: a period part-run, not a clock striking the hour.
        f'<line x1="48" y1="48" x2="70" y2="62" stroke="{_GOLD}" stroke-width="4" stroke-linecap="round"/>'
        f'<line x1="48" y1="48" x2="48" y2="28" stroke="{_INK}" stroke-width="2.6" stroke-linecap="round"/>'
        f'<circle cx="48" cy="48" r="4.5" fill="{_INK}"/>', title)


def upaya(title: str) -> str:
    """REMEDIES: a lamp. A flame over a vessel - the daan and the deepak, and nothing of a person."""
    return _frame(
        # The flame, two curves meeting at a point.
        f'<path d="M48 22 C40 34 44 40 48 46 C52 40 56 34 48 22 Z" fill="{_GOLD}" '
        f'stroke="{_INK}" stroke-width="1.6" stroke-linejoin="round"/>'
        # The vessel it stands in.
        f'<path d="M26 54 L70 54 C70 68 60 76 48 76 C36 76 26 68 26 54 Z" fill="none" '
        f'stroke="{_INK}" stroke-width="2.6" stroke-linejoin="round"/>'
        f'<line x1="22" y1="54" x2="74" y2="54" stroke="{_INK}" stroke-width="2.6" stroke-linecap="round"/>'
        # Three grains of the offering, so the vessel is not read as empty.
        f'<circle cx="40" cy="62" r="2.4" fill="{_INK}" opacity="0.55"/>'
        f'<circle cx="48" cy="66" r="2.4" fill="{_INK}" opacity="0.55"/>'
        f'<circle cx="56" cy="62" r="2.4" fill="{_INK}" opacity="0.55"/>', title)


def sangati(title: str) -> str:
    """COMPATIBILITY: two arcs that overlap. Not a heart - the overlap is the whole subject."""
    return _frame(
        f'<circle cx="38" cy="48" r="20" fill="none" stroke="{_INK}" stroke-width="2.6"/>'
        f'<circle cx="58" cy="48" r="20" fill="none" stroke="{_INK}" stroke-width="2.6"/>'
        # The shared region, drawn as the lens the two circles actually make.
        f'<path d="M48 31.1 A20 20 0 0 1 48 64.9 A20 20 0 0 1 48 31.1 Z" fill="{_GOLD}" '
        f'opacity="0.85" stroke="{_INK}" stroke-width="1.4"/>'
        f'<circle cx="38" cy="48" r="2.6" fill="{_INK}"/>'
        f'<circle cx="58" cy="48" r="2.6" fill="{_INK}"/>', title)


FACES = {"kaal": kaal, "upaya": upaya, "sangati": sangati}


def face(key: str, title: str = "") -> str:
    """The emblem for one persona, or "" for anything unknown - never a broken image."""
    drawer = FACES.get(key)
    return drawer(title or key) if drawer else ""


__all__ = ["FACES", "face", "kaal", "sangati", "upaya"]
