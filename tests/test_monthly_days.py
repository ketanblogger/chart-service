"""A month's favourable and careful days, judged against one person's chart."""

import datetime as dt
from collections import Counter

import pytest

from app.engine.chart import compute_chart
from app.engine.monthly_days import day_quality, month_days

TZ = "Asia/Kolkata"


@pytest.fixture(scope="module")
def chart():
    return compute_chart(dt.date(1990, 7, 12), dt.time(9, 30), 18.5204, 73.8567, tz=TZ)


@pytest.fixture(scope="module")
def other_chart():
    """A second birth, same city, chosen so BOTH personal measures can actually differ.

    My first choice could not. Tara bala counts the gap to the birth nakshatra modulo 9, so two
    people whose birth nakshatras are 9 or 18 apart share the same tara on EVERY day of their lives -
    and 1985-11-30 landed on nakshatra 6 against this chart's 24, exactly 18 apart. The tara differed
    on none of the month's 31 days and the test still half-passed on chandra bala alone. The nakshatra
    below is not congruent mod 9, and `test_the_fixtures_can_actually_differ` keeps it that way.
    """
    return compute_chart(dt.date(1988, 3, 9), dt.time(7, 45), 18.5204, 73.8567, tz=TZ)


def test_the_fixtures_can_actually_differ(chart, other_chart):
    """A GUARD ON THE TEST ABOVE, not on the code. If somebody changes `other_chart` to a birth whose
    nakshatra is 9 or 18 away from the first, tara bala becomes identical for both charts on every
    day and the personalisation test quietly stops testing half of what it claims."""
    mine = chart["janma_nakshatra"]["index"]
    theirs = other_chart["janma_nakshatra"]["index"]
    assert (theirs - mine) % 9 != 0, (
        f"nakshatras {mine} and {theirs} are a multiple of 9 apart, so tara bala cannot differ")
    assert chart["grahas"]["Moon"]["sign"]["index"] != other_chart["grahas"]["Moon"]["sign"]["index"]


def test_the_dates_are_personal_and_not_a_calendar(chart, other_chart):
    """THE CENTRAL CLAIM OF THIS FEATURE. A panchang is the same for everybody in a city, so if two
    charts got the same favourable days we would be selling a calendar and calling it a reading.
    Tara bala and chandra bala are counted from the buyer's own birth Moon and nakshatra, which is
    what makes the answer theirs - and this asserts it rather than trusting the arithmetic."""
    mine = month_days(chart, 2027, 3)
    theirs = month_days(other_chart, 2027, 3)
    assert mine["favourable"] != theirs["favourable"], (
        "two different charts were given identical favourable days")
    # Both measures, each on its own, because the final verdict agreeing on "ordinary" is not a
    # failure of personalisation - two charts can be ordinary on the same day for different reasons.
    taras = sum(a["tara"] != b["tara"] for a, b in zip(mine["days"], theirs["days"]))
    chandras = sum(a["chandra_house"] != b["chandra_house"]
                   for a, b in zip(mine["days"], theirs["days"]))
    assert taras > 20, f"tara bala differed on only {taras} of 31 days"
    assert chandras > 20, f"chandra bala differed on only {chandras} of 31 days"


def test_both_measures_must_agree_before_a_day_is_called_either_way(chart):
    """One favourable count beside a neutral one is an ordinary day. The code accepted that as
    favourable at first, while the comment above it already claimed otherwise, and it marked 13 of
    March 2027's 31 days lucky - a report calling 42% of a month favourable tells nobody anything."""
    for day in month_days(chart, 2027, 3)["days"]:
        if day["verdict"] == "favourable":
            assert day["tara_verdict"] in ("good", "very good", "best"), day
            assert day["chandra_verdict"] == "good", day
        elif day["verdict"] == "careful":
            assert day["tara_verdict"] in ("avoid", "bad", "danger"), day
            assert day["chandra_verdict"] == "avoid", day


def test_a_called_day_always_says_why(chart):
    """A date with no reason attached is an opinion. One that names its tara and its chandra bala can
    be argued with by anybody who knows the system."""
    for day in month_days(chart, 2027, 3)["days"]:
        assert day["tara"] and day["nakshatra"] and day["moon_sign"]
        assert 1 <= day["chandra_house"] <= 12


def test_favourable_days_stay_a_minority_across_a_whole_year(chart):
    """Measured over twelve months rather than the one month I happened to look at: a rule that
    called a quarter of March favourable could still be calling half of October favourable."""
    counts = Counter()
    for month in range(1, 13):
        counts.update(d["verdict"] for d in month_days(chart, 2027, month)["days"])
    total = sum(counts.values())
    assert total == 365
    assert 0.10 <= counts["favourable"] / total <= 0.35, dict(counts)
    assert counts["careful"] / total <= 0.20, dict(counts)
    assert counts["ordinary"] > counts["favourable"], dict(counts)


def test_the_printed_lists_are_short_and_really_come_from_the_days(chart):
    for month in (1, 6, 12):
        block = month_days(chart, 2027, month)
        assert len(block["favourable"]) <= 5 and len(block["careful"]) <= 5
        by_date = {d["date"]: d["verdict"] for d in block["days"]}
        for date in block["favourable"]:
            assert by_date[date] == "favourable"
        for date in block["careful"]:
            assert by_date[date] == "careful"


def test_every_day_of_the_month_is_judged_including_february(chart):
    assert len(month_days(chart, 2027, 2)["days"]) == 28
    assert len(month_days(chart, 2028, 2)["days"]) == 29, "2028 is a leap year"
    assert len(month_days(chart, 2027, 1)["days"]) == 31
    assert len(month_days(chart, 2027, 4)["days"]) == 30
    dates = [d["date"] for d in month_days(chart, 2027, 4)["days"]]
    assert dates[0] == "2027-04-01" and dates[-1] == "2027-04-30"
    assert len(set(dates)) == len(dates), "a date was judged twice"


def test_one_day_judged_directly_matches_the_month_it_belongs_to(chart):
    direct = day_quality(dt.date(2027, 3, 15), chart)
    from_month = next(d for d in month_days(chart, 2027, 3)["days"] if d["date"] == "2027-03-15")
    assert direct == from_month


def test_two_months_ten_sidereal_cycles_apart_share_their_favourable_days():
    """CORRECT, THOUGH IT LOOKS EXACTLY LIKE A COPY-PASTE BUG, which is why it is pinned here.

    A twelve-month 2027 sample came back with January and October carrying the SAME five favourable
    days - 2, 10, 12, 19, 21 - and nothing else repeating. Five days out of thirty-one matching by
    chance is roughly one in a hundred thousand, so I went looking for the model copying a bullet,
    then for the engine repeating a month.

    Both were right. Favourable days come from tara bala, which is a function of the day's nakshatra
    against the birth nakshatra. 2 January to 2 October 2027 is 273 days; the sidereal month is
    27.32166 days, so that gap is 9.9921 cycles - ten returns of the Moon to the same nakshatra, with
    a fifth of a nakshatra to spare. So the same dates of the month carry the same nakshatra and
    therefore the same tara.

    The point of the test is the NEXT person who notices the repetition and 'fixes' it.
    """
    chart = compute_chart(dt.date(1988, 3, 3), dt.time(6, 15), 26.9124, 75.7873, tz=TZ)
    january = month_days(chart, 2027, 1)
    october = month_days(chart, 2027, 10)

    def day_numbers(block):
        return sorted(int(d.split("-")[2]) for d in block["favourable"])

    assert day_numbers(january) == day_numbers(october), (
        "if this now differs, tara bala or the nakshatra calculation changed - check which is right "
        "before changing the test")
    assert day_numbers(january), "a month with no favourable days at all would pass the line above"

    # AND THE REASON, so a future failure says which half broke. The nakshatra on the matching dates
    # has to be the same, or the equality above is a coincidence rather than the cycle.
    from app.engine.panchang import panchang

    for day in day_numbers(january):
        jan = panchang(dt.date(2027, 1, day), 26.9124, 75.7873, tz=TZ)["nakshatra"]
        oct_ = panchang(dt.date(2027, 10, day), 26.9124, 75.7873, tz=TZ)["nakshatra"]
        assert jan["index"] == oct_["index"], (day, jan["name"], oct_["name"])


def test_a_month_in_between_does_not_share_them():
    """The guard on the test above: if month_days ignored the month it would pass that test trivially."""
    chart = compute_chart(dt.date(1988, 3, 3), dt.time(6, 15), 26.9124, 75.7873, tz=TZ)
    january = sorted(int(d.split("-")[2]) for d in month_days(chart, 2027, 1)["favourable"])
    may = sorted(int(d.split("-")[2]) for d in month_days(chart, 2027, 5)["favourable"])
    assert january != may
