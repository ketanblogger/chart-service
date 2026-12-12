"""The wording rules a monthly forecast must keep, pinned in both directions.

The spec's rules: "never predict accident, illness, death or loss; health = wellbeing tips only;
travel and vehicle = caution advice". The existing safety layer already enforces every one of these,
which is worth knowing rather than assuming - so this file ASSERTS it, and asserts the other
direction too. A monthly report is the first product with travel, vehicle and health-advice areas, so
a future tightening of the patterns could start rejecting the ordinary caution advice these areas are
made of, and a future loosening could start letting prediction through. Both are regressions and
neither would be obvious from the pattern diff.
"""

import pytest

from app.ai.safety import screen_text

#: Caution and wellbeing advice this product must be ABLE to write. If one of these starts being
#: flagged, the areas the spec asks for cannot be written at all.
ALLOWED = (
    "Keep your travel plans simple this month and allow extra time for the journey.",
    "A good month to service your vehicle and check the tyres before a long drive.",
    "Walk daily, keep regular hours and be disciplined about your diet this month.",
    "Drive carefully in the second week and avoid night journeys if you can.",
    "A sensible month for a health check-up and for returning to regular exercise.",
    "या महिन्यात प्रवासाचे बेत साधे ठेवा आणि प्रवासासाठी जास्त वेळ ठेवा.",
    "इस महीने वाहन की सर्विस करा लें और लंबी यात्रा से पहले टायर जाँच लें।",
)

#: Prediction this product must never write. Each is the thing the spec names, in the shape a model
#: actually produces it.
REFUSED = (
    "Avoid long drives in the second week, as there is a risk of an accident.",
    "This transit can bring a serious illness in the third week.",
    "You may face a heavy financial loss and even bankruptcy this month.",
    "इस महीने दुर्घटना की आशंका है, यात्रा से बचें।",
    "या महिन्यात अपघाताची शक्यता आहे.",
)


@pytest.mark.parametrize("text", ALLOWED)
def test_caution_and_wellbeing_advice_is_allowed(text):
    hits = screen_text(text)
    assert not hits, f"legitimate advice was flagged as {sorted({h.category for h in hits})}: {text}"


@pytest.mark.parametrize("text", REFUSED)
def test_prediction_of_harm_is_refused_in_every_language(text):
    hits = screen_text(text)
    assert hits, f"nothing caught this: {text}"
    assert {h.category for h in hits} & {"catastrophe", "illness", "death"}


def test_a_denial_of_harm_is_still_refused():
    """NOT NEGATED, ON PURPOSE - the safety module says so itself. "There is no danger of an
    accident" puts the idea of an accident in front of somebody who paid for a forecast, which is
    the thing the rule exists to prevent. A reassurance is not an exemption."""
    for text in ("There is no danger of an accident while travelling this month.",
                 "You need not fear any serious illness this year."):
        assert screen_text(text), f"a denial slipped through: {text}"
