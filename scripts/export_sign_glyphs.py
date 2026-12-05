#!/usr/bin/env python3
"""Write the twelve rashi glyphs out as standalone SVG files, for anything that cannot run our CSS.

    scripts/export_sign_glyphs.py            # write the files
    scripts/export_sign_glyphs.py --check    # fail if what is on disk is out of date

WHY THESE EXIST. The site draws each sign inline from one path string in app/web/design_v2.py, which
is ideal for a web page and useless to a video renderer: it has no DOM, no CSS and often no font, so
it cannot use our markup and cannot rely on the Unicode zodiac characters either - U+2648 renders as
a blank box on a server with no font covering it.

ONE SOURCE OF TRUTH. The paths are READ from design_v2.SIGN_GLYPHS rather than copied here, and
--check compares the files against it, so a glyph that is redrawn on the site cannot leave a stale
SVG behind. That is the whole reason this is a script and not twenty-four hand-written files.

STROKED, NOT FILLED, and this matters. The glyphs are open stroke paths - the site draws them with
`fill="none" stroke="currentColor" stroke-width="1.5"`. Filling them produces a blob rather than a
sign: Mesha's two arcs become a solid lump. So the "gold" set is a gold STROKE at the site's accent
colour, which is what the site itself shows, and the mono set keeps `currentColor` so a caller can
colour it by inheritance.

    /static/brand/signs/{slug}.svg        gold stroke, #E0A526, ready to drop into a video frame
    /static/brand/signs/mono/{slug}.svg   stroke="currentColor", for a caller that sets the colour

The slugs are the HINDI URL SLUGS - mesh, vrishabh, mithun ... meen - so a pipeline holding a feed
entry's url can build the asset path from it without a second mapping.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.web.design_v2 import SIGN_GLYPHS          # noqa: E402
from app.web.i18n import RASHI_KEYS, RASHI_SLUGS   # noqa: E402

OUT = Path("app/static/brand/signs")
#: The site's own accent, app/static/css/site.css --color-accent. Written here as a literal because
#: a video renderer cannot read a CSS custom property; a test pins the two together.
GOLD = "#E0A526"
#: Exactly what the page uses - see the inline svg in templates/home_v2.html.
VIEWBOX = "0 0 24 24"
STROKE_WIDTH = "1.5"

TEMPLATE = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="{viewbox}" width="{size}" '
            'height="{size}" fill="none" stroke="{stroke}" stroke-width="{width}" '
            'stroke-linecap="round" stroke-linejoin="round" role="img" '
            'aria-label="{label}">\n  <title>{label}</title>\n  <path d="{path}"/>\n</svg>\n')


def _svg(key: str, slug: str, stroke: str, size: int = 96) -> str:
    """One file's contents. `size` only sets the default when nothing scales it - the viewBox is
    what makes it resolution-free, so a video frame can draw it at any size it likes."""
    return TEMPLATE.format(viewbox=VIEWBOX, size=size, stroke=stroke, width=STROKE_WIDTH,
                           label=slug, path=SIGN_GLYPHS[key])


def files() -> dict[Path, str]:
    """Every file this script owns, mapped to what it should contain."""
    wanted: dict[Path, str] = {}
    for index, key in enumerate(RASHI_KEYS):
        slug = RASHI_SLUGS["hi"][index]
        wanted[OUT / f"{slug}.svg"] = _svg(key, slug, GOLD)
        wanted[OUT / "mono" / f"{slug}.svg"] = _svg(key, slug, "currentColor")
    return wanted


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true",
                        help="exit 1 if any file is missing or out of date, and write nothing")
    args = parser.parse_args(argv)

    wanted = files()
    if args.check:
        stale = [path for path, body in wanted.items()
                 if not path.exists() or path.read_text(encoding="utf-8") != body]
        for path in stale:
            print(f"out of date: {path}", file=sys.stderr)
        if stale:
            print(f"{len(stale)} file(s) differ from design_v2.SIGN_GLYPHS - run this script",
                  file=sys.stderr)
            return 1
        print(f"all {len(wanted)} glyph file(s) match design_v2.SIGN_GLYPHS")
        return 0

    for path, body in wanted.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
    print(f"wrote {len(wanted)} file(s) under {OUT} ({GOLD} and currentColor)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
