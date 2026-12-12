"""The loader's read-only check mode, and why it had to exist.

THE SIMILARITY CHECK COMPARES A READING AGAINST THE STORE, and the production store is strictly
larger than any local one. It carries English rows for the rolling `<sign>/yearly` pages - whose URLs
now 302 to the dated year, so they cannot be fetched over HTTP either - and those rows are what the
refused files collide with. 41a69ed recorded the consequence: a check that passes locally says
nothing about whether it passes on the server, and five English 2027 files were refused on a deploy
that every local check had passed.

This mode is how that is reproduced on the machine that HAS the corpus, without writing a row.
"""
import importlib.util
import json
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
FILES = [str(ROOT / "content" / "rashifal" / f"{sign}-2027-en.json")
         for sign in ("dhanu", "kanya")]


@pytest.fixture(scope="module")
def hw():
    spec = importlib.util.spec_from_file_location(
        "_handwritten_check", ROOT / "scripts" / "rashifal_handwritten.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["_handwritten_check"] = module
    spec.loader.exec_module(module)
    return module


def test_check_mode_never_writes(hw, monkeypatch):
    """THE PROPERTY THAT MAKES IT SAFE TO HAND TO SOMEONE AS A COMMAND TO RUN ON THE LIVE BOX. It is
    pointed at the production database to read the corpus, so a mode that stored anything would be a
    content deploy disguised as a check."""
    def refuse(*args, **kwargs):
        raise AssertionError("check mode stored a page")

    monkeypatch.setattr(hw, "_store", refuse)
    assert hw.main(["check", *FILES]) == 0


def test_check_mode_reports_every_problem_and_exits_nonzero(hw, monkeypatch, capsys):
    """A FILE IS NAMED AND SO IS EVERY PROBLEM. `load` truncates to the first four per language,
    which is right when the goal is to keep going; here the whole list is the deliverable, because
    somebody is about to rewrite the phrases it names."""
    payload = json.loads(pathlib.Path(FILES[0]).read_text(encoding="utf-8"))
    page = payload["content"]["en"]

    # A COLLISION THE LOCAL STORE CANNOT PRODUCE, which is the whole point of the mode. The corpus
    # entry is the real page object rather than a hand-built shape, so the text reaching the check is
    # exactly what a stored row would yield - the first attempt fabricated {"sections": {...: str}}
    # and _all_text drew nothing from it, so the test passed while checking nothing.
    monkeypatch.setattr(hw, "_corpus",
                        lambda rashi, period, language: [(("simha", "yearly"), page)])
    assert hw.main(["check", FILES[0]]) == 1
    out = capsys.readouterr().out
    assert "WOULD REFUSE" in out and "dhanu-2027-en.json" in out
    assert "simha/yearly" in out, out
    assert "1 file(s) would be refused" in out


def test_the_deploy_still_loads_rather_than_checks(hw):
    """THE MODE MUST NOT CREEP INTO THE DEPLOY. On 30 November a step that could fail sat between
    moving the files and restarting, and every template-rendering page served old code for 9.5 hours.
    The content load now sits after the restart and is allowed to fail; a prose collision must never
    be able to stop a restart, so this check belongs in a hand-run command, not in the recipe."""
    recipe = (ROOT / "scripts" / "deploy.sh").read_text(encoding="utf-8")
    assert "rashifal_handwritten.py load" in recipe
    assert "rashifal_handwritten.py check" not in recipe
    marker = recipe.index("past this line, nothing may take the site down")
    assert recipe.index("rashifal_handwritten.py load") > marker, \
        "the content load must stay after the point where the site is already up"


# ---- the rolling rows that refused five English files -----------------------------------------------
#
# The server's corpus keeps a `<rashi>/yearly` row for every rashi. Once a language publishes its dated
# year that URL 302s to the dated page, so in that language the rolling text is not on the site at all
# - but it was still being compared, and five English 2027 files were refused on a deploy that every
# local check had passed. There is no corpus locally to collide with, which is exactly why it could
# only fail there.


def test_the_exclusion_and_the_redirect_are_the_same_condition():
    """THE PIN THE DECISION ASKS FOR. Leaving the rolling row out of the corpus is only honest while
    no reader can reach it. So the predicate the check uses is asserted against the REDIRECT ITSELF,
    over HTTP: take the redirect away and this fails, rather than the exclusion quietly becoming a
    comparison nobody makes against a page everybody can see."""
    from fastapi.testclient import TestClient

    from app.main import app
    from app.rashifal.periods import rolling_year_redirects
    from app.web import i18n

    client = TestClient(app)
    checked = 0
    for lang in ("en", "hi", "mr"):
        path = i18n.url_for("rashifal-reading", lang, rashi="mesha", period="yearly")
        reply = client.get(path, follow_redirects=False)
        redirects = reply.status_code in (301, 302, 307, 308)
        assert redirects == rolling_year_redirects("yearly", lang), (
            f"{lang}: the page {'redirects' if redirects else 'does not redirect'} but the predicate "
            f"the similarity check relies on says otherwise")
        checked += 1
    assert checked == 3, checked


def test_a_rolling_row_nobody_can_reach_does_not_refuse_a_dated_file(hw, monkeypatch):
    """THE BUG ITSELF, reproduced without a server. A rolling row carrying the same prose as the file
    being checked must not refuse it while that row redirects - and must still refuse it if it does
    not. Both arms, because an exclusion that fires unconditionally is how real collisions get through.
    """
    import json

    payload = json.loads((ROOT / "content" / "rashifal" / "dhanu-2027-en.json").read_text(encoding="utf-8"))
    english = (payload.get("content") or {})["en"]

    # the store answers with ONE rolling row, for another rashi, carrying this very text
    monkeypatch.setattr(hw.store, "list_pages", lambda: [("mesha", "yearly")])
    monkeypatch.setattr(hw.store, "get_page", lambda rashi, period: {"content": {"en": english}})
    monkeypatch.setattr(hw, "HERE", ROOT / "var" / "no-such-pending-dir")

    corpus = dict(hw._corpus("dhanu", "2027", "en"))
    assert corpus == {}, f"an unreachable rolling row is still in the corpus: {list(corpus)}"

    # ...and the other arm: a language with no dated year still has a live rolling page, so its row
    # must be compared. Nothing is published for 2099, so that year's window is nobody's dated year.
    monkeypatch.setattr(hw, "rolling_year_redirects", lambda period, language, moment=None: False)
    still = dict(hw._corpus("dhanu", "2027", "en"))
    assert ("mesha", "yearly") in still, "a reachable rolling row must still be compared"
