"""The twelve monthly fact blocks a yearly forecast is written from.

Synthetic birth throughout: 12 July 1990, 09:30, Pune. Moon in Kumbha, lagna Simha.
"""

import datetime as dt

import pytest

from app.engine.chart import compute_chart
from app.engine.year_months import FORECAST_GRAHAS, month_facts, year_months

TZ = "Asia/Kolkata"


@pytest.fixture(scope="module")
def chart():
    return compute_chart(dt.date(1990, 7, 12), dt.time(9, 30), 18.5204, 73.8567, tz=TZ)


@pytest.fixture(scope="module")
def months(chart):
    return year_months(chart, 2027, TZ)


def test_all_twelve_months_in_order_with_their_real_lengths(months):
    assert len(months) == 12
    assert [m["month"] for m in months] == list(range(1, 13))
    assert months[0]["label"] == "January 2027"
    assert months[1]["ends"] == "2027-02-28", "2027 is not a leap year"
    assert months[11]["ends"] == "2027-12-31"
    for earlier, later in zip(months, months[1:]):
        assert earlier["ends"] < later["starts"]


def test_no_month_is_empty_even_when_nothing_moves_in_it(months):
    """THE REASON `standing` EXISTS, pinned. Read as change events only, this product's transit
    section is blank for a quarter of the year: the slow grahas gave 17 events across 2027 and
    February, May and September had none. Those months must still carry where the grahas SIT, or the
    report has three blank chapters in it."""
    quiet = [m for m in months if not m["events"]]
    assert quiet, "2027 had an event in every month; this test no longer proves anything"
    for month in quiet:
        assert len(month["standing"]) == len(FORECAST_GRAHAS), month["label"]
        assert month["dasha"], f"{month['label']} has neither events nor a running dasha"


def test_every_month_places_every_forecast_graha_from_both_the_moon_and_the_lagna(months, chart):
    """Gochar is judged from the Moon in this tradition, and buyers who know their lagna look for
    that instead. Both are given rather than one being chosen - and both are derived here the long
    way round from the chart, so a sign-to-house slip would show."""
    moon_sign = chart["grahas"]["Moon"]["sign"]["index"]
    lagna_sign = chart["lagna"]["sign"]["index"]
    for month in months:
        assert [s["graha"] for s in month["standing"]] == list(FORECAST_GRAHAS), month["label"]
        for entry in month["standing"]:
            assert 1 <= entry["house_from_moon"] <= 12
            assert 1 <= entry["house_from_lagna"] <= 12
            # the gap between the two houses is fixed by the chart, not by the graha or the month
            gap = (entry["house_from_moon"] - entry["house_from_lagna"]) % 12
            assert gap == (lagna_sign - moon_sign) % 12, (month["label"], entry["graha"])


def test_sade_sati_agrees_with_where_saturn_is_standing(months):
    """A CROSS-CHECK BETWEEN TWO MODULES THAT DO NOT KNOW ABOUT EACH OTHER. Sade sati is Saturn's
    passage through the 12th, 1st and 2nd from the natal Moon, so `sadesati.sade_sati` and the
    standing position computed from `transits` must never disagree. If one of them drifts - a wrong
    ayanamsa, an off-by-one in the house count - this is what says so, and it says it for all twelve
    months rather than for the one date somebody checked by hand.

    Both readings are taken at MID-MONTH. Reading the status at the month's first day and the
    position at its middle is what this test did first, and it failed on June 2027 - correctly, for
    the wrong reason: Saturn entered Mesha on the 3rd, so the two readings described two different
    skies. The invariant only means anything when both sides speak about one moment."""
    for month in months:
        saturn = next(s for s in month["standing"] if s["graha"] == "Saturn")
        in_window = saturn["house_from_moon"] in (12, 1, 2)
        assert bool(month["sade_sati"].get("active")) == in_window, (
            month["label"], saturn["house_from_moon"], month["sade_sati"].get("active"))


def test_dasha_changes_inside_a_month_are_dated_and_fall_inside_it(months):
    for month in months:
        for change in month["dasha_changes"]:
            assert month["starts"] <= change["date"] <= month["ends"], month["label"]
            assert change["level"] in ("mahadasha", "antardasha", "pratyantardasha")
            assert change["lord"]
    assert any(m["dasha_changes"] for m in months), "a whole year with no dasha boundary at all"


def test_events_carry_a_date_and_land_in_the_month_that_reports_them(months):
    for month in months:
        for event in month["events"]:
            assert month["starts"] <= event["date"] <= month["ends"], (month["label"], event)
            assert event["graha"] in FORECAST_GRAHAS
            assert event["type"] in ("ingress", "station")


def test_the_fast_grahas_are_left_out_on_purpose(months):
    """At one block per month, a graha that changes sign every few days has nothing to say that is
    true for the whole month. Including the Moon would fill every month with twelve ingresses and
    bury the three facts that matter."""
    assert "Moon" not in FORECAST_GRAHAS and "Mercury" not in FORECAST_GRAHAS
    for month in months:
        assert not any(e["graha"] in ("Moon", "Mercury", "Venus", "Sun") for e in month["events"])


def test_a_graha_that_changes_sign_early_is_described_where_it_spends_the_month(chart):
    """Standing positions are read at mid-month. Read on the 1st, a graha that moves on the 2nd would
    be described in the sign it was leaving for the whole chapter."""
    ingress = None
    for month in year_months(chart, 2027, TZ):
        for event in month["events"]:
            if event["type"] == "ingress" and int(event["date"][8:]) <= 7:
                ingress = (month, event)
                break
        if ingress:
            break
    if ingress is None:
        pytest.skip("no early-month ingress in 2027 for these grahas")
    month, event = ingress
    standing = next(s for s in month["standing"] if s["graha"] == event["graha"])
    assert standing["sign"] == event["sign"], (
        f"{event['graha']} entered {event['sign']} on {event['date']} but the month describes it in "
        f"{standing['sign']}")


def test_a_month_where_sade_sati_ends_says_so_with_the_date(chart):
    """FOUND BY THE TEST ABOVE FAILING. Saturn enters Mesha on 3 June 2027, which ends a sade sati
    that began for this Kumbha Moon in January 2020 - seven years. That is the most important
    sentence in this buyer's whole report. A block carrying one flat status per month would have
    handed the writer "not active" for June and lost the date, and the reader would never learn that
    the thing they have been living with for seven years ended that month."""
    june = month_facts(chart, 2027, 6, TZ)
    changes = [c for c in june["status_changes"] if c["what"] == "sade_sati"]
    assert changes == [{"what": "sade_sati", "date": "2027-06-03", "becomes": "over"}]

    # and the quiet months either side claim no change
    assert not [c for c in month_facts(chart, 2027, 5, TZ)["status_changes"] if c["what"] == "sade_sati"]
    assert not [c for c in month_facts(chart, 2027, 7, TZ)["status_changes"] if c["what"] == "sade_sati"]


def test_a_status_change_is_found_by_reading_days_not_by_guessing_from_ingresses(chart):
    """Saturn can leave the sade sati window and retrograde back into it inside one cycle, so a
    change inferred from ingress dates alone can be wrong in both directions. Every reported change
    must match the status actually read on the day before and the day of."""
    from app.engine.core import as_utc, parse_tz
    from app.engine.sadesati import sade_sati

    zone = parse_tz(TZ)
    moon_sign = chart["grahas"]["Moon"]["sign"]["index"]
    found = 0
    for month in year_months(chart, 2027, TZ):
        for change in month["status_changes"]:
            if change["what"] != "sade_sati":
                continue
            day = dt.date.fromisoformat(change["date"])
            def active(on):
                at = as_utc(dt.datetime.combine(on, dt.time(12, 0), tzinfo=zone))
                return bool(sade_sati(moon_sign, at, TZ).get("active"))
            assert active(day) != active(day - dt.timedelta(days=1)), change
            assert active(day) == (change["becomes"] == "active"), change
            found += 1
    assert found, "2027 reported no sade sati change for this chart; the test proves nothing"
