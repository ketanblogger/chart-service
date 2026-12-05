"""The four pre-push privacy greps from the launch checklist, run by machine on every commit.

Why this file exists. The repository is public, and a set of internal documents plus the operator's
personal details were deliberately filtered out of its history before the first push. The runbook records
four greps to run before pushing again. They are correct, they are written down, and on 2026-09-23 they
caught nothing - because a pre-push check runs once, by hand, at the end, and the code it has to defend was
written a hundred commits earlier. Twice now the operator's name has gone back into shippable code
(341a86b reworded one occurrence; 486a2cc removed four more), and an absolute home-directory path survived
both sweeps because neither grep looked for it.

A test runs on every commit, by machine, against the same rules. That is the whole idea here.

Scope. Only files that would actually be PUBLISHED are checked: every tracked file except the paths
`git filter-repo --invert-paths` strips, which this module reads out of the runbook rather than repeating,
so the two cannot drift. Adding a document to the runbook's exclusion list therefore also excludes it here.

Self-reference. This module is a published file, so it is checked by its own rules - there is no exemption
for the checker, because that is the one exemption that would let a violation hide here. A test that greps
for a string therefore cannot contain that string, and every needle below is assembled from fragments,
including the excluded documents' names and the home-directory prefix. Do not "tidy" them into literals:
the file fails on itself, and it fails only once it is TRACKED, so an untracked first run looks green.
That is how this file shipped broken in 1086c7f.
"""

import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

# Every needle is assembled from fragments, because this module is itself a published file and is checked by
# its own rules - see the module docstring. None of these may become a literal.
OPERATOR_LATIN = "K" + "etan"
OPERATOR_DEVA = "".join(map(chr, (0x0915, 0x0947, 0x0924, 0x0928)))   # the same name in Devanagari
OPERATOR_EMAIL = "k" + "etan@"
HOME = "/" + "home/"
HOME_PATH = re.compile(HOME + r"(?!astro\b)[A-Za-z0-9._-]+")          # /home/astro is the VPS service account
RUNBOOK_PATH = "docs/" + "LAUNCH_" + "CHECKLIST.md"

RUNBOOK = ROOT / RUNBOOK_PATH

# These checks read the exclusion list out of the launch checklist, and that document is ITSELF excluded from
# the published tree - so on a public clone it is absent and every test here errors on import. That is not a
# hypothetical: the file shipped in that state, and anyone who cloned the source and ran the suite got five
# errors and a failure before anything of theirs ran. So the module skips where the list cannot be read, with
# the reason said out loud. The checks still run wherever they can do their job, which is the private working
# copy the publication is made from.
if not RUNBOOK.exists():                                            # pragma: no cover - the published tree
    pytest.skip(f"{RUNBOOK_PATH} is not in this tree, so the exclusion list these checks enforce cannot be "
                "read. That is expected in a published clone: the checklist is one of the documents the "
                "publication filter removes. Run these from the private working copy.",
                allow_module_level=True)

# The name is printed by law on the policy pages, so these two are the legitimate places for it.
LEGAL_NAME_FILES = {"app/web/site.py", "deploy/env.production.example"}

# The public repository's URL contains the account name, and that URL is the AGPL source offer - it is
# published on the site on purpose and has to appear wherever the source is discussed. Removed from the text
# before scanning rather than exempting whole files, so the name is still caught everywhere else in them.
PUBLIC_REPO = "github.com/" + OPERATOR_LATIN.lower() + "blogger"   # built from the needle, not spelled

# Binary suffixes are skipped by NAME only to save reading them; everything else is scanned, and
# whether it is really text is decided by whether it DECODES (see `read`). An allow-list of text
# suffixes was the previous rule and it had a hole exactly the shape of the files that have no
# suffix: `.gitignore` is published and was never scanned, so a block naming eight of the excluded
# documents sat in it and the suite stayed green. The proof run over the publish candidate found it.
# LICENSE, the systemd timers, the web manifest and every SVG were in the same blind spot.
BINARY_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".ico", ".gif", ".pdf", ".ttf", ".otf",
                   ".woff", ".woff2", ".se1", ".db", ".zip", ".gz"}


def tracked_files() -> list[str]:
    out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, text=True, check=True)
    return [p for p in out.stdout.split("\0") if p]


def operator_dob() -> str:
    """The date is read out of the runbook's scrub expressions, never written here.

    It used to be a constant in this file, split into fragments so the file would not trip its own grep.
    That defeated the scanner and nothing else: this module is PUBLISHED, the fragments still spell the
    date, and the constant was named after what it held. A reader needed no tooling at all.

    The runbook is excluded from the published tree, so on a public clone this module has already skipped
    before anything calls this. In the private working copy it is the single place the date lives, which is
    also where the scrub that removes it from history is defined - one source, not two."""
    text = RUNBOOK.read_text(encoding="utf-8")
    found = re.findall(r"literal:(\d{4}-\d{2}-\d{2})==>", text)
    assert found, "the runbook no longer declares the date to scrub, so this check has nothing to enforce"
    return found[0]


def excluded_paths() -> set[str]:
    """The `--path` arguments in the runbook's filter-repo command: the single source of truth."""
    text = RUNBOOK.read_text(encoding="utf-8")
    block = text.split("git filter-repo --invert-paths", 1)
    assert len(block) == 2, "the runbook no longer contains the filter-repo command this test reads"
    # the command continues across backslash-continued lines, up to --mailmap
    command = block[1].split("--mailmap", 1)[0]
    paths = set(re.findall(r"--path\s+(\S+)", command))
    assert len(paths) >= 6, f"expected the runbook's exclusion list, parsed only {paths}"
    return paths


def published_files() -> list[str]:
    """Every TRACKED file that would survive the filter and can be read as text - i.e. every file a
    stranger can read. Not an allow-list of extensions: a file with no extension is still published.

    Tracked is the right definition - an untracked file cannot be published - but it has a consequence
    worth knowing: these checks run ONE COMMIT LATE for a file you are adding. On 2026-09-28 a new
    `deploy/build-libswe.sh` was written, this whole module was run and passed, and the same test failed
    immediately after the commit that tracked the file: it echoed the launch runbook's filename, which is
    one of the excluded documents. So "the suite was green before I committed" does not cover the files
    the commit itself adds. `git add` them first, then run.
    """
    excluded = excluded_paths()

    def is_excluded(path: str) -> bool:
        return any(path == e or path.startswith(e.rstrip("/") + "/") for e in excluded)

    return [p for p in tracked_files()
            if not is_excluded(p) and Path(p).suffix.lower() not in BINARY_SUFFIXES]


def read(path: str) -> str:
    try:
        return (ROOT / path).read_text(encoding="utf-8")
    except (UnicodeDecodeError, FileNotFoundError):
        return ""


def normalise(text: str) -> str:
    """Fold the separators that let a literal search walk past a match it should have found.

    The rendered date strings in this codebase join their parts with U+00A0, a non-breaking space. It is
    indistinguishable from a space in any terminal, so a grep for the spelled-month form of a date returned
    zero while exactly that text sat in the repository - and the zero was believed, and reported as clean.
    Anything that scans for a human-readable form has to normalise first.

    The example is deliberately NOT written out here. This file is published, and quoting the real date to
    explain why the real date must not be published put it in the one file whose job is keeping it out - it
    was the only occurrence left in the public tree, found by a proof run that expected zero. A docstring is
    shipped text like any other."""
    return text.replace("\u00a0", " ").replace("\u202f", " ").replace("\u2009", " ")


@pytest.fixture(scope="module")
def published() -> dict[str, str]:
    files = published_files()
    assert len(files) > 80, f"only {len(files)} published files found - is the exclusion parse too greedy?"
    return {path: normalise(read(path)) for path in files}


def test_the_runbooks_exclusion_list_is_the_one_this_test_enforces():
    """If the runbook's list changes, this test follows it rather than disagreeing with it silently."""
    paths = excluded_paths()
    assert RUNBOOK.relative_to(ROOT).as_posix() in paths, (
        "the launch checklist must exclude itself - it quotes the details it exists to keep out")
    for path in paths:
        # Deliberately NOT asserting that the path matches something today. An exclusion path does three
        # different jobs and only two of them leave a trace: it strips a document out of history, it keeps a
        # present-but-unwanted file out of the publication, and it stands guard so a future commit cannot add
        # one. The third leaves nothing to find, and several of these documents are untracked by design -
        # they live only in the proprietor's working copy, so a fresh clone of even the PRIVATE repo has
        # neither the file nor any history of it. Asserting presence here failed for exactly that reason and
        # would fail for anyone else who cloned this repository.
        assert path and not any(c in path for c in "*?["), (
            f"the exclusion list contains {path!r}, which is not a plain path - filter-repo takes literal "
            f"paths, so a glob here silently excludes nothing")


def test_no_published_file_names_the_operator(published):
    """341a86b and 486a2cc both fixed this. It is attribution in a comment, not a functional bug, which is
    why it keeps coming back: it reads as courtesy. The name belongs in LEGAL_ENTITY and nowhere else.

    2026-09-29: a FOURTH vector, and it arrives with the file that was added to protect him. Once an internal
    document is on the exclusion list, PUBLISHED CODE MAY NO LONGER NAME IT - two comments pointing a reader at
    the operator's own decision file failed both this check and the excluded-document one, in the same run. The
    rule that falls out: an open question belongs in published code as the QUESTION ("an open accounting
    decision"), never as a pointer to where the answer will be filed.

    2026-09-28 added a third vector that is not courtesy at all: TEST FIXTURE DATA. A new test for the
    cover's display case used the operator's own name as the lower-case example, in Latin and in
    Devanagari, because that is the name that was on the cover being fixed. `tests/` is published, so a
    fixture is as public as a comment. Use a name nobody has."""
    offenders = []
    for path, text in published.items():
        if path in LEGAL_NAME_FILES:
            continue
        text = text.replace(PUBLIC_REPO, "github.com/<account>")
        for needle in (OPERATOR_LATIN, OPERATOR_DEVA, OPERATOR_EMAIL):
            # Case-insensitively: the near-miss that prompted this was a generator script carrying a
            # /Users/<name>/Downloads path, where the name is lower-case and a case-sensitive needle walks
            # straight past it. A file path is exactly where a name arrives without its capital.
            #
            # THE DEVANAGARI NAME MUST BE A WORD, not a run of letters inside one. The Sanskrit
            # निकेतन ("abode") contains it, so a Kanakadhara Stotram verse - शतपत्रनिकेतनायै - was
            # reported as the proprietor's name in published code. Devanagari has no \b worth
            # using, so the test is that neither neighbour is a Devanagari letter, matra or virama.
            # The Latin needle keeps matching anywhere: it is short enough that a substring hit is
            # almost always the name, and a false positive there costs one exemption while a miss
            # costs the thing this file exists for.
            pattern = (rf"(?<![\u0900-\u097f]){re.escape(needle)}(?![\u0900-\u097f])"
                       if needle == OPERATOR_DEVA else re.escape(needle))
            for match in re.finditer(pattern, text, re.IGNORECASE):
                line = text.count("\n", 0, match.start()) + 1
                excerpt = text.splitlines()[line - 1].strip()[:110]
                offenders.append(f"{path}:{line}  {excerpt}")
    assert not offenders, (
        "the operator's name is in published code. Attribute the decision, not the person "
        "('the product rule', 'the brief'):\n    " + "\n    ".join(offenders))


def test_no_published_file_carries_the_operators_real_birth_details(published):
    """The fixtures were rewritten to documented public-figure charts precisely so this stays true."""
    offenders = [f"{path}:{text.count(chr(10), 0, text.index(operator_dob())) + 1}"
                 for path, text in published.items() if operator_dob() in text]
    assert not offenders, f"the operator's real date of birth is in published files: {offenders}"


def test_no_published_file_leaks_a_home_directory(published):
    """The class neither runbook grep looked for: an absolute path naming a local user. Harmless on its own
    - the name is public by law on the policy pages - but it is the same norm, and it reveals a machine."""
    offenders = []
    for path, text in published.items():
        for match in HOME_PATH.finditer(text):
            line = text.count("\n", 0, match.start()) + 1
            offenders.append(f"{path}:{line}  {match.group(0)}")
    assert not offenders, (
        "published files name a local home directory; use a relative path or ~:\n    "
        + "\n    ".join(offenders))


def test_no_published_file_points_at_an_excluded_document(published):
    """Runbook grep 1. A pointer to a document a stranger cannot open is worse than no pointer: it tells
    them something is being withheld and gives them nothing."""
    names = set()
    for path in excluded_paths():
        stem = Path(path).stem
        names |= {Path(path).name, stem}
        # ...and every underscore-boundary PREFIX that is itself filename-shaped, because a shortened form is
        # still a direct reference: published code cited one of these documents by its first two words for
        # weeks, and the full stem does not match that. The prefix must contain an underscore of its own -
        # a single leading word is prose (the product's own name is the first word of one of these files and
        # belongs in published code everywhere).
        parts = stem.split("_")
        for cut in range(2, len(parts)):
            names.add("_".join(parts[:cut]))
    offenders = []
    for path, text in published.items():
        for name in names:
            if len(name) < 6:                     # too short to be a distinctive filename
                continue
            if name in text:
                line = text.count("\n", 0, text.index(name)) + 1
                offenders.append(f"{path}:{line}  -> {name}")
    assert not offenders, (
        "published files reference documents that are filtered out of the public repository:\n    "
        + "\n    ".join(offenders))


def test_the_rules_are_actually_being_exercised(published):
    """Guard on the guards: if the needles stopped matching anything anywhere - including in the files that
    are SUPPOSED to contain them - the patterns have rotted and every test above is vacuously green."""
    checklist = read(RUNBOOK.relative_to(ROOT).as_posix())
    assert OPERATOR_LATIN in checklist and operator_dob() in checklist, (
        "the needles no longer match the runbook that documents them - the patterns have drifted")
    assert any(OPERATOR_LATIN in read(path) for path in LEGAL_NAME_FILES), (
        "LEGAL_ENTITY no longer names the proprietor, so this file's exemption is now meaningless")
    assert HOME_PATH.search(HOME + "someone/x") and not HOME_PATH.search(HOME + "astro/x")


def test_no_published_FILENAME_names_the_operator():
    """THE GAP THAT LET A FILE THROUGH. Every other check here reads file CONTENTS, so a document whose
    body never says the name but whose NAME does was published-clean by all of them.

    One was written on 22 Oct, the full suite passed, and it was still on its way into a public
    repository where the filename alone identifies the proprietor - and it carried VPS paths and
    business decisions besides. The exclusion list is a different file from these assertions, so
    nothing connected the two.

    A path is checked whole: a directory named after somebody is the same leak as a file.
    """
    offenders = [path for path in published_files()
                 if OPERATOR_LATIN.lower() in path.lower() or OPERATOR_DEVA in path]
    assert not offenders, (
        "the operator's name is in the NAME of a file that would be published - add it to the "
        f"runbook's filter-repo list: {offenders}")


def test_the_two_overnight_documents_are_excluded():
    """Both carry VPS paths, .env settings and commercial decisions. Neither is for strangers, and the
    exclusion list is the only thing that keeps them out.

    The names are ASSEMBLED, like every other needle in this module - spelling them here would put the
    operator's name, and a pointer to an excluded document, into a published file. Which is what the
    first version of this test did, and what the two guards above caught."""
    excluded = excluded_paths()
    for path in (f"docs/DECISIONS_" + f"FOR_{OPERATOR_LATIN.upper()}.md", "docs/DEPLOY_" + "NOW.md"):
        assert path in excluded, f"{path} would be published"


def test_the_devanagari_name_is_matched_as_a_word_not_as_a_substring():
    """A SANSKRIT VERSE SET THIS GUARD OFF. निकेतन means "abode" and contains the proprietor's name
    as a run of letters, so the Kanakadhara Stotram line शक्त्यै नमोऽस्तु शतपत्रनिकेतनायै was
    reported as his name appearing in published code.

    The guard still has to catch the name standing as a name, which is the whole point of it, so
    this pins both directions: inside a longer word it is not a finding, alone it is.
    """
    pattern = rf"(?<![ऀ-ॿ]){re.escape(OPERATOR_DEVA)}(?![ऀ-ॿ])"
    for inside in ("शक्त्यै नमोऽस्तु शतपत्रनिकेतनायै", "निकेतन", "निकेतनाय", f"अ{OPERATOR_DEVA}ा"):
        assert not re.search(pattern, inside), inside
    for alone in (OPERATOR_DEVA, f"लेखक {OPERATOR_DEVA} है", f"({OPERATOR_DEVA})",
                  f"{OPERATOR_DEVA}, "):
        assert re.search(pattern, alone), alone


# ---- the publish script and the runbook must agree ----------------------------------------------

PUBLISH_SCRIPT = ROOT / "publish.sh"


@pytest.mark.skipif(not PUBLISH_SCRIPT.exists(),
                    reason="publish.sh is untracked and private; it exists only in the working "
                           "copy the publication is made from")
def test_the_publish_script_reads_the_exclusion_list_instead_of_repeating_it():
    """TWO COPIES OF THE SAME LIST IS THE BUG, and it had already happened.

    Every check in this module reads the runbook's `--path` arguments. publish.sh carried its own
    `rm -rf` list of the same documents, and the two drifted: the runbook had 15 paths and the
    script 13. Two were missing from the script - a style sheet, and a notes file whose FILENAME
    and contents both carry the proprietor's name. So this module passed, every check in it green,
    while the script it was meant to be proving would have published them. A test that reads one
    list cannot see a second list being wrong.

    (Neither name is spelled here. This file is published, and the first draft of this docstring
    failed both the operator-name check and the excluded-document check on its own text - the same
    way a comment explaining a rule keeps tripping it.)

    So the assertion is that there IS no second list: the script must not spell any excluded
    document's name, and the list it derives must be the runbook's exactly.
    """
    script = PUBLISH_SCRIPT.read_text(encoding="utf-8")
    excluded = excluded_paths()

    # The runbook's own path is the one it must name: that is the file it reads the list OUT of.
    spelled = sorted(path for path in excluded if path in script and path != RUNBOOK_PATH)
    assert not spelled, (
        f"publish.sh names {len(spelled)} excluded document(s) literally instead of reading the "
        f"runbook's list: {spelled}. Two copies drift; one did.")

    # And what the script's own parse produces, run here rather than described.
    import subprocess

    parsed = subprocess.run(
        ["sh", "-c",
         "sed -n '/git filter-repo --invert-paths/,/--mailmap/p' \"$1\" "
         "| grep -oE '\\-\\-path +[^ \\\\]+' | awk '{print $2}'",
         "_", str(RUNBOOK)],
        capture_output=True, text=True, check=True).stdout.split()
    assert set(parsed) == excluded, (
        f"the script's parse gives {sorted(set(parsed))}, the runbook's list is {sorted(excluded)}")
    assert len(parsed) >= 15, f"parsed only {len(parsed)} paths"


def test_the_deploy_document_warns_about_the_gap_between_files_and_restart():
    """A six-hour outage came out of this gap, so the warning has to stay where it is read.

    Python holds its modules in memory and Jinja reads templates from disk per render, so between
    moving the files and restarting the service the process is old code rendering new templates.
    Every page that renders one returns 500 while the JSON endpoints answer normally.

    The documented procedure keeps `git pull` and `systemctl restart` adjacent. What caused the
    outage was a hand-composed && chain with the content load in between: two of thirty-six files
    were refused for a duplicated sentence, the loader exited non-zero, and the chain stopped before
    the restart.

    This asserts the warning exists rather than asserting prose, because the next person to compose
    a deploy line by hand is the person it is for.
    """
    from pathlib import Path

    # WHITESPACE COLLAPSED FIRST. The document is wrapped prose, so any phrase long enough to be
    # worth asserting is long enough to straddle a line break - the first version of this test
    # failed on "old\ncode rendering new templates" and said nothing about the document.
    doc = " ".join((Path(__file__).resolve().parents[1] / "deploy" / "README-DEPLOY.md")
                   .read_text(encoding="utf-8").split())

    assert "NOTHING THAT CAN FAIL GOES BETWEEN MOVING THE FILES AND RESTARTING" in doc
    # The mechanism, not just the instruction: a rule without its reason gets optimised away.
    assert "Jinja reads templates from disk" in doc
    assert "old code rendering new templates" in doc
    # And the shape of the fix.
    assert "`;` rather than `&&`" in doc
