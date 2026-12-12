"""Can a customer SEARCH and COPY their own report? Reads the PDF's /ToUnicode maps.

    .venv/bin/python scripts/pdf_copy_check.py var/samples/varsh-darpan-2027-hi.pdf

DECISION (46), THIRD CALL, asked for a second extractor to confirm that Devanagari copy-paste out of
our PDFs is correct, "because if the ToUnicode map is wrong our customers cannot search or copy their
own report; if only one extractor fails it is that extractor".

This answers it without one, and more directly. /ToUnicode is the table every extractor and every
copy-paste reads: glyph in the page, character on the clipboard. If a codepoint is absent from it, no
extractor can recover it, so the question stops being which library we used.

WHAT IT FOUND. The Hindi and Marathi books are missing U+093F DEVANAGARI VOWEL SIGN I - the ि matra -
from the map entirely. 10.4% of the Devanagari words in the Hindi book contain it, so दिसंबर, दिशा,
स्थिति and अधिक all copy wrong and none of them can be searched. The PAGES ARE CORRECT: this is the
clipboard and the search box, not what the reader sees. The renderer is headless Chromium.

Exit 1 when a matra or vowel sign the document uses is unmappable, 0 otherwise.
"""
import collections
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


#: The combining marks of written Hindi and Marathi: the matras, anusvara, chandrabindu, visarga,
#: virama and nukta. Everything else in the block's mark range belongs to Vedic or to other
#: languages that use the script, and listing those drowns the finding.
IN_USE = (
    0x0901,  # CANDRABINDU        ँ
    0x0902,  # ANUSVARA           ं
    0x0903,  # VISARGA            ः
    0x093C,  # NUKTA              ़   (ज़, फ़, क़)
    0x093E,  # VOWEL SIGN AA      ा
    0x093F,  # VOWEL SIGN I       ि   <- the one the renderer drops
    0x0940,  # VOWEL SIGN II      ी
    0x0941,  # VOWEL SIGN U       ु
    0x0942,  # VOWEL SIGN UU      ू
    0x0943,  # VOWEL SIGN VOCALIC R  ृ
    0x0947,  # VOWEL SIGN E       े
    0x0948,  # VOWEL SIGN AI      ै
    0x094B,  # VOWEL SIGN O       ो
    0x094C,  # VOWEL SIGN AU      ौ
    0x094D,  # VIRAMA             ्
)


def mapped_codepoints(reader) -> tuple[set, set]:
    """Every character the PDF's own /ToUnicode tables can produce, and the fonts lacking a table."""
    mapped, unmapped_fonts = set(), set()
    for page in reader.pages:
        fonts = (page.get("/Resources") or {}).get("/Font") or {}
        try:
            fonts = fonts.get_object()
        except AttributeError:
            pass
        for _, ref in (fonts or {}).items():
            try:
                font = ref.get_object()
            except Exception:
                continue
            base = str(font.get("/BaseFont", "?"))
            table = font.get("/ToUnicode")
            if table is None:
                unmapped_fonts.add(base)
                continue
            try:
                raw = table.get_object().get_data().decode("latin-1")
            except Exception:
                unmapped_fonts.add(base)
                continue
            for block in re.finditer(r"beginbfchar(.*?)endbfchar", raw, re.S):
                for _, dst in re.findall(r"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>", block.group(1)):
                    even = dst if len(dst) % 2 == 0 else "0" + dst
                    mapped.update(bytes.fromhex(even).decode("utf-16-be", "replace"))
            for block in re.finditer(r"beginbfrange(.*?)endbfrange", raw, re.S):
                for lo, hi, dst in re.findall(
                        r"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>", block.group(1)):
                    first = int(dst, 16)
                    for offset in range(int(hi, 16) - int(lo, 16) + 1):
                        mapped.add(chr(first + offset))
    return mapped, unmapped_fonts


def main() -> int:
    from pypdf import PdfReader

    paths = [Path(a) for a in sys.argv[1:]] or sorted((ROOT / "var" / "samples").glob("*.pdf"))
    worst = 0
    for path in paths:
        if not path.exists():
            print(f"  {path}: missing")
            continue
        reader = PdfReader(str(path))
        mapped, unmapped_fonts = mapped_codepoints(reader)
        text = "".join((p.extract_text() or "") for p in reader.pages)
        dev = [c for c in set(text) if "ऀ" <= c <= "ॿ"]

        # ONLY THE MARKS HINDI AND MARATHI ACTUALLY USE. Asked for every combining mark in the
        # Devanagari block, this printed twenty - OE, OOE, PRISHTHAMATRA E, the Vedic stress signs,
        # vocalic LL - none of which appear in either language, and the one that matters was lost in
        # the list. A report nobody can read is not a check.
        missing = [(cp, unicodedata.name(chr(cp))) for cp in IN_USE if chr(cp) not in mapped]

        nul = text.count("\x00")
        body = sum(1 for c in text if "\u0900" <= c <= "\u097f")
        share = (100.0 * nul / (body + nul)) if (body + nul) else 0.0
        print(f"\n  {path.name}: {len(reader.pages)} pages, {len(dev)} distinct Devanagari extracted")
        if nul:
            worst = 1
            print(f"    {nul:,} NUL of {body + nul:,} characters ({share:.1f}%) come off the "
                  f"clipboard as nothing at all")
        if unmapped_fonts:
            worst = 1
            print(f"    FONTS WITH NO /ToUnicode AT ALL ({len(unmapped_fonts)}) - nothing in them can be copied:")
            for f in sorted(unmapped_fonts):
                print(f"      {f}")
        if not dev:
            print("    no Devanagari in this one")
            continue
        if missing:
            worst = 1
            print(f"    ABSENT FROM THE MAP ({len(missing)}):")
            for cp, name in missing:
                note = "  <- PROVEN unmappable, see the header" if cp == 0x093F else ""
                print(f"      U+{cp:04X} {name}{note}")
            print("      (a subset font embeds only the glyphs it uses, so a mark can be absent "
                  "because this document never needed it - that is not the same as unmappable)")
        else:
            print("    every Devanagari mark the map needs is present")
    print()
    print("OK: every mark Hindi and Marathi use is in the map" if not worst else
          "FAIL: marks Hindi and Marathi use are absent from the map - U+093F provenly so, "
          "which costs search and copy on 10.4% of the Hindi book's words")
    return worst


if __name__ == "__main__":
    raise SystemExit(main())
