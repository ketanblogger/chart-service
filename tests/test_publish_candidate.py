"""The candidate that gets published must not carry anything private.

This test builds one the way the recipe does - `git archive HEAD` into a clean directory, then the
removals - and then looks at what is actually there, rather than trusting the recipe to have worked.
The reason it exists: the only check on this was a list in a document, and a document cannot notice
when a new private file is added next to the ones it names.

It never pushes and never touches the network.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scripts import publish_excludes  # noqa: E402

REPO = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def candidate(tmp_path_factory) -> Path:
    """HEAD, extracted and then cleaned exactly as the publication recipe cleans it."""
    try:
        excluded = publish_excludes.paths()
    except publish_excludes.Missing:
        pytest.skip("no exclusion list on this machine - see scripts/publish_excludes.py")

    built = tmp_path_factory.mktemp("candidate")
    archive = subprocess.run(["git", "archive", "HEAD"], cwd=REPO, capture_output=True, check=True)
    subprocess.run(["tar", "-x", "-C", str(built)], input=archive.stdout, check=True)

    for name in excluded:
        target = built / name
        if target.is_dir():
            subprocess.run(["rm", "-rf", str(target)], check=True)
        elif target.exists():
            target.unlink()
    return built


def test_the_candidate_contains_none_of_the_excluded_paths(candidate):
    left = [name for name in publish_excludes.paths() if (candidate / name).exists()]
    # The names are not printed: this test is published, and two of them carry a person's name.
    assert not left, f"{len(left)} excluded path(s) survived the build"


def test_the_exclusion_list_still_has_the_sixteen_entries_the_recipe_was_written_for(candidate):
    """A pin that is MEANT to break. If a seventeenth private file is added, this fails and whoever
    added it has to decide, deliberately, that it belongs on the list - which is the whole point.
    It fails equally if one is dropped.

    IT BROKE ON PURPOSE ON 5 DECEMBER, and this is the deliberate decision it asked for. The
    sixteenth entry is `docs/plans`, added when the three product plans written that day - Varsh
    Darpan 2027, the wallet, Sampoorna Kundli - turned out to be heading for a public AGPL
    repository carrying net revenue per sale, AI cost per report in three languages, and a
    competitor's pricing. The code is public by licence; the margin on it is not. Excluding can
    only ever withhold, never leak, which is why it was done rather than asked about first - but it
    is the proprietor's call, and taking the line out again publishes them."""
    assert len(publish_excludes.paths()) == 16


def test_the_candidate_carries_no_secret_no_database_and_no_customer_file(candidate):
    """The excluded list is about documents. This is about the other way private data travels: an
    .env that was never meant to be committed, a database, a generated PDF, a token file."""
    forbidden: list[str] = []
    for path in candidate.rglob("*"):
        if not path.is_file():
            continue
        name = path.name
        parts = set(path.relative_to(candidate).parts)
        # .env.example IS MEANT TO BE THERE: it is the template a new deployment copies, and its
        # values are placeholders. A real .env is not, and neither is .env.local or .env.production.
        if name == ".env" or (name.startswith(".env.")
                              and name not in {".env.example", ".env.sample", ".env.template"}):
            forbidden.append("an .env file")
        elif path.suffix in {".db", ".sqlite", ".sqlite3"}:
            forbidden.append(f"a database ({path.suffix})")
        # The three free sample reports under app/static are site assets - they are served to
        # anybody who visits. A PDF anywhere else is a generated customer report.
        elif path.suffix == ".pdf" and not str(path.relative_to(candidate)).startswith("app/static/"):
            forbidden.append("a PDF outside the static assets")
        elif "var" in parts or "pdfs" in parts:
            forbidden.append("a file under var/ or pdfs/")
        elif "token" in name.lower() and path.suffix not in {".py", ".md", ".html", ".sh"}:
            forbidden.append("something that looks like a token file")
    assert not forbidden, f"{len(forbidden)} file(s) that must not be published: {set(forbidden)}"


def test_the_candidate_still_has_the_things_the_site_needs_to_run(candidate):
    """The mirror of the test above. A removal that takes too much is as bad as one that takes too
    little, and it would show up as a site that does not boot rather than as a leak."""
    for needed in ("app/main.py", "app/web/i18n.py", "requirements.txt", "tests"):
        assert (candidate / needed).exists(), needed


def test_the_env_template_holds_placeholders_and_not_real_keys(candidate):
    """The template is published, so a real key pasted into it while debugging would go public. The
    shapes below are the ones that would matter: an Anthropic or OpenAI key, a live Razorpay key, a
    GitHub token, a Google key. Comments are stripped first - a sentence can easily run past forty
    characters, and three of them did when this was written."""
    import re

    template = candidate / ".env.example"
    if not template.exists():
        pytest.skip("no .env.example in this tree")

    shapes = re.compile(r"sk-[A-Za-z0-9]{20}|rzp_live_[A-Za-z0-9]{10}|ghp_[A-Za-z0-9]{20}"
                        r"|github_pat_[A-Za-z0-9_]{20}|AIza[A-Za-z0-9_-]{20}")
    for number, line in enumerate(template.read_text(encoding="utf-8").splitlines(), start=1):
        if line.lstrip().startswith("#") or "=" not in line:
            continue
        _name, _, value = line.partition("=")
        # The finding names the line, never the value.
        assert not shapes.search(value), f".env.example line {number} holds a real-looking key"
