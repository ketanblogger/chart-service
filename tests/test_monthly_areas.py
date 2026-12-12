"""Which areas each month speaks about - the defence against twelve identical chapters."""

import datetime as dt

import pytest

from app.ai.compact import lordships
from app.engine.chart import compute_chart
from app.engine.monthly_areas import ALWAYS, AREA_HOUSES, areas_for
from app.engine.year_months import year_months

TZ = "Asia/Kolkata"


@pytest.fixture(scope="module")
def chart():
    return compute_chart(dt.date(1990, 7, 12), dt.time(9, 30), 18.5204, 73.8567, tz=TZ)


@pytest.fixture(scope="module")
def year(chart):
    months = year_months(chart, 2027, TZ)
    table = lordships(chart)
    return [(m, areas_for(m, table)) for m in months]


def test_the_months_do_not_all_cover_the_same_areas(year):
    """THE WHOLE POINT, and it took three attempts to get right. Gating on the whole house set let in
    10 or 11 of the 11 areas every month. Gating on primary houses but from STANDING positions gave
    three distinct sets across a year and put property and vehicle in all twelve - standing positions
    are stable by construction, which is exactly why they exist. Only the month's own news - its
    transit events and its pratyantardasha - can make months differ from each other."""
    sets = {tuple(sorted(areas)) for _, areas in year}
    assert len(sets) >= 5, f"only {len(sets)} distinct area-sets across twelve months"
    assert not any(len(areas) == len(AREA_HOUSES) for _, areas in year), (
        "some month covers every area there is, which is padding by another name")
    assert max(len(areas) for _, areas in year) - min(len(areas) for _, areas in year) >= 2


def test_the_four_standing_areas_are_in_every_month(year):
    """Career, money, health and family are what people buy a yearly forecast for. A chapter silent
    on all four because nothing transited those houses would read as a gap, not as restraint."""
    for month, areas in year:
        for area in ALWAYS:
            assert area in areas, f"{month['label']} dropped {area}"


def test_standing_positions_alone_never_open_a_gated_area():
    """THE REGRESSION GUARD for the mistake above. A month with slow grahas sitting in the 5th and
    the 7th, but no event and no pratyantardasha connection, must not open children, partnerships,
    love_marriage or business - because that placement is equally true next month and the month after,
    and an area opened on it would be open all year."""
    month = {
        "label": "quiet",
        "standing": [
            {"graha": "Saturn", "sign": "Mesha", "house_from_lagna": 5, "house_from_moon": 9,
             "retrograde": False},
            {"graha": "Jupiter", "sign": "Simha", "house_from_lagna": 7, "house_from_moon": 11,
             "retrograde": False},
        ],
        "events": [],
        "dasha": {"antardasha": {"lord": {"key": "Venus"}}},
    }
    areas = areas_for(month, {"Venus": {"rules_houses": [5, 7]}})
    assert set(areas) == set(ALWAYS), f"a standing position opened {set(areas) - set(ALWAYS)}"


def test_an_event_in_the_month_does_open_an_area():
    """The other direction: the same chart, but Jupiter actually ENTERS the 5th this month."""
    month = {
        "label": "eventful",
        "standing": [],
        "events": [{"date": "2027-03-14", "type": "ingress", "graha": "Jupiter", "sign": "Simha",
                    "house_from_lagna": 5, "house_from_moon": 9}],
        "dasha": {},
    }
    areas = areas_for(month, {})
    assert "children" in areas
    assert any("2027-03-14" in why for why in areas["children"]), areas["children"]


def test_the_pratyantardasha_opens_areas_and_the_antardasha_only_supports():
    """The antardasha for the test chart runs thirteen months, so letting it open areas would hold
    the same ones open all year - the same failure as standing positions in a different guise."""
    table = {"Mercury": {"rules_houses": [5]}, "Venus": {"rules_houses": [7]}}
    by_pratyantar = areas_for(
        {"label": "x", "standing": [], "events": [],
         "dasha": {"pratyantardasha": {"lord": {"key": "Mercury"}}}}, table)
    assert "children" in by_pratyantar

    by_antar_only = areas_for(
        {"label": "y", "standing": [], "events": [],
         "dasha": {"antardasha": {"lord": {"key": "Venus"}}}}, table)
    assert "partnerships" not in by_antar_only and "love_marriage" not in by_antar_only


def test_property_and_vehicle_are_not_locked_together(year):
    """Both are read from the 4th in tradition, so gating them identically put both in all twelve
    months. Vehicle has its own reason - Mars, which is the spec's "Mars where it matters"."""
    pairs = {(("property" in areas), ("vehicle" in areas)) for _, areas in year}
    assert len(pairs) > 1, f"property and vehicle moved together all year: {pairs}"
    vehicle_months = [m["label"] for m, areas in year if "vehicle" in areas]
    assert vehicle_months and len(vehicle_months) < 12
    for month, areas in year:
        if "vehicle" in areas:
            assert any("Mars" in why for why in areas["vehicle"]), (month["label"], areas["vehicle"])


def test_every_area_written_says_why_it_is_there(year):
    for month, areas in year:
        for area, why in areas.items():
            assert why and all(isinstance(w, str) and w for w in why), (month["label"], area)
            if area not in ALWAYS:
                assert not any("nothing specific active" in w for w in why), (
                    f"{month['label']}: gated area {area} is in with no real reason")
