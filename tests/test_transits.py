from datetime import datetime, timezone

import pytest

from app.engine import current_transits, transit_events
from app.engine.constants import GRAHA_KEYS


def _utc(*args):
    return datetime(*args, tzinfo=timezone.utc)


def test_current_transits_defaults_to_now_with_all_grahas():
    result = current_transits()
    assert list(result["grahas"]) == GRAHA_KEYS
    assert abs((datetime.fromisoformat(result["datetime_utc"]) - datetime.now(timezone.utc)).total_seconds()) < 60
    for graha in result["grahas"].values():
        assert 0 <= graha["degree"] < 30
        assert 1 <= graha["pada"] <= 4
        assert "house" not in graha


def test_positions_at_a_known_moment():
    grahas = current_transits(_utc(2026, 9, 21))["grahas"]
    signs = {key: graha["sign"]["name"] for key, graha in grahas.items()}
    assert signs["Saturn"] == "Meena"
    assert signs["Jupiter"] == "Karka"
    assert signs["Sun"] == "Kanya"
    assert grahas["Saturn"]["retrograde"] is True
    assert grahas["Sun"]["retrograde"] is False


def test_naive_datetime_is_read_as_ist():
    assert current_transits(datetime(2026, 9, 21, 5, 30))["datetime_utc"] == "2026-09-21T00:00:00+00:00"


def test_houses_from_rashi_accept_any_sign_spelling():
    when = _utc(2026, 9, 21)
    by_slug = current_transits(when, rashi="meena")
    assert by_slug["rashi"]["key"] == "Pisces"
    assert by_slug["grahas"]["Saturn"]["house"] == 1  # Saturn is in Meena
    assert by_slug["grahas"]["Sun"]["house"] == 7  # Kanya is 7th from Meena
    for spelling in ("Pisces", "Meena", 12, "12"):
        assert current_transits(when, rashi=spelling) == by_slug
    with pytest.raises(ValueError):
        current_transits(when, rashi="ophiuchus")


def test_ingresses_match_published_panchang_dates():
    events = transit_events(_utc(2025, 3, 1), _utc(2026, 2, 1))
    assert all(event["graha"]["key"] != "Moon" for event in events)  # long period: Moon left out
    ingress_dates = {
        (e["graha"]["key"], e["to_sign"]["name"]): e["datetime"][:10] for e in events if e["type"] == "ingress"
    }
    assert ingress_dates[("Saturn", "Meena")] == "2025-03-29"
    assert ingress_dates[("Jupiter", "Mithuna")] == "2025-12-05"  # retrograde re-entry overwrites 14 May
    assert ingress_dates[("Rahu", "Kumbha")] == "2025-05-18"
    assert ingress_dates[("Ketu", "Simha")] == "2025-05-18"
    assert ingress_dates[("Sun", "Makara")] == "2026-01-14"  # Makar Sankranti


def test_stations_and_retrograde_ingresses():
    events = transit_events(_utc(2025, 3, 1), _utc(2026, 2, 1), rashi="dhanu")
    stations = [(e["graha"]["key"], e["direction"], e["datetime"][:10]) for e in events if e["type"] == "station"]
    assert ("Saturn", "retrograde", "2025-07-13") in stations
    assert ("Saturn", "direct", "2025-11-28") in stations
    assert ("Jupiter", "retrograde", "2025-11-11") in stations
    jupiter = [e for e in events if e["type"] == "ingress" and e["graha"]["key"] == "Jupiter"]
    assert [(e["to_sign"]["name"], e["retrograde"], e["house"]) for e in jupiter] == [
        ("Mithuna", False, 7), ("Karka", False, 8), ("Mithuna", True, 7),
    ]
    times = [e["datetime_utc"] for e in events]
    assert times == sorted(times)


def test_short_periods_include_moon_ingresses():
    events = transit_events(_utc(2026, 9, 21), _utc(2026, 9, 28))
    moon = [e for e in events if e["graha"]["key"] == "Moon"]
    assert 2 <= len(moon) <= 4  # the Moon changes sign about every 2.3 days
    for previous, following in zip(moon, moon[1:]):
        assert previous["to_sign"] == following["from_sign"]


def test_end_before_start_is_rejected():
    with pytest.raises(ValueError):
        transit_events(_utc(2026, 9, 21), _utc(2026, 9, 20))


def test_an_unknown_graha_name_is_refused_rather_than_scanning_nothing():
    """A mistyped name used to intersect to an empty list, so the scan ran over no grahas and
    returned no events - and for slow grahas an empty year is a PLAUSIBLE answer, which is what
    makes it dangerous. `grahas=["saturn"]`, the right word in the wrong case, reported that Saturn
    and Jupiter did not move at all in 2027."""
    import datetime as dt

    import pytest

    from app.engine.transits import transit_events

    with pytest.raises(ValueError, match="unknown graha"):
        transit_events(dt.datetime(2027, 1, 1), dt.datetime(2028, 1, 1), grahas=["saturn"])
    with pytest.raises(ValueError, match="unknown graha"):
        transit_events(dt.datetime(2027, 1, 1), dt.datetime(2028, 1, 1), grahas=["Shani"])

    # and the correctly spelled call still answers - 2027 has slow-graha events, so an empty result
    # from the guarded path would mean the guard had eaten the scan
    events = transit_events(dt.datetime(2027, 1, 1), dt.datetime(2028, 1, 1),
                            grahas=["Saturn", "Jupiter", "Mars", "Rahu", "Ketu"])
    assert len(events) > 5, "the guard broke the scan it was meant to protect"
    assert {e["graha"]["key"] for e in events} <= {"Saturn", "Jupiter", "Mars", "Rahu", "Ketu"}


def test_every_graha_list_in_the_codebase_is_spelled_the_way_the_scan_expects():
    """THE OTHER SIDE OF THE GUARD ABOVE. Refusing an unknown name turns a silent empty scan into a
    loud error, which is right - but it also means a graha list somewhere in the app with a typo in
    it stops being a quiet wrong answer and becomes a crash in a paid report. Every list that reaches
    `transit_events` is checked here, so that can only happen to a list nobody added to this test."""
    from app.engine.constants import GRAHA_KEYS
    from app.engine.timeline import KNOBS as TIMELINE_KNOBS
    from app.engine.timing import TOPICS
    from app.rashifal.year_facts import SLOW
    from app.web.kundli_teaser import SLOW_GRAHAS

    valid = set(GRAHA_KEYS)
    lists = {
        "kundli_teaser.SLOW_GRAHAS": SLOW_GRAHAS,
        "year_facts.SLOW": SLOW,
        "timeline.current_year_ingress_grahas": TIMELINE_KNOBS["current_year_ingress_grahas"],
        "timeline.current_year_station_grahas": TIMELINE_KNOBS["current_year_station_grahas"],
        "timeline.far_grahas": TIMELINE_KNOBS["far_grahas"],
        "timing.transit_graha": [t.transit_graha for t in TOPICS.values()],
    }
    for name, names in lists.items():
        assert names, f"{name} is empty"
        bad = sorted(set(names) - valid)
        assert not bad, f"{name} contains {bad}, which transit_events would now refuse"
