"""What makes a struck-through price honest, asserted rather than asserted-about.

Every test here is about a claim the SHOP makes to a customer, not about a function's return value:
that the price on the page is the price charged, that the offer really ends, that the list price
really applies afterwards, and that nothing can print a discount off a number the product never sold
for. A "launch price" that silently renews forever is the normal way this goes wrong, and it goes
wrong without any test failing, so the tests have to be about the dates.
"""

import datetime as dt

import pytest

from app.payments import catalogue, offers

INSIDE = dt.date(2026, 12, 25)      # within the New Year offer
LAST_DAY = dt.date(2027, 1, 31)     # its advertised last day
AFTER = dt.date(2027, 2, 1)         # the morning the list price applies again

DARSHAN = "kundali-report-simple"
DARPAN = "kundali-report"


def test_the_launch_offer_is_what_the_shop_charges_today():
    """Rs 99 and Rs 299, the prices the proprietor announced - and charged, not just displayed:
    amount_paise is what Razorpay is asked for."""
    assert catalogue.price_inr(DARSHAN) == 99
    assert catalogue.price_inr(DARPAN) == 299
    assert catalogue.item(DARSHAN).amount_paise == 9900
    assert catalogue.item(DARPAN).amount_paise == 29900


def test_the_list_price_is_a_real_price_and_not_an_invented_mrp():
    """The struck-through number has to be the price the product sells for when no offer is running.
    That is the whole claim: Rs 299 is not decoration, it is what Kundli Darshan costs on 1 February
    unless the proprietor starts another offer."""
    assert catalogue.list_price_inr(DARSHAN) == 299
    assert catalogue.list_price_inr(DARPAN) == 599
    assert catalogue.price_inr(DARSHAN) < catalogue.list_price_inr(DARSHAN)


def test_the_offer_ends_on_its_last_day_and_the_list_price_applies_the_next_morning():
    """INCLUSIVE, then over. A buyer reading "till 31 January" at 23:00 on the 31st is entitled to
    the price; on 1 February the page and the till both move to the list price together, because
    they read the same function."""
    assert offers.offer_for(DARSHAN, today=LAST_DAY).price_inr == 99
    assert offers.offer_for(DARSHAN, today=AFTER) is None
    assert offers.live(today=AFTER) == {}


def test_a_page_cannot_show_an_offer_the_till_does_not_honour():
    """The direction of the dependency IS the guarantee: there is one function, so a mismatch is not
    a thing that can be configured. Here the offer is edited and the charge follows it with nothing
    else touched."""
    offers.save("Makar Sankranti offer", DARSHAN, 79, dt.date(2027, 1, 10), dt.date(2027, 1, 20))
    assert catalogue.price_inr(DARSHAN) == 99, "today is outside the new window, so today is unaffected"
    assert offers.offer_for(DARSHAN, today=dt.date(2027, 1, 15)).price_inr == 79


def test_overlapping_offers_charge_the_lower_price():
    """Two windows over one product is a configuration mistake, and it must resolve in the
    customer's favour: somebody read the cheaper page."""
    offers.save("Makar Sankranti offer", DARSHAN, 79, dt.date(2026, 12, 1), dt.date(2027, 1, 31))
    assert offers.offer_for(DARSHAN, today=INSIDE).price_inr == 79
    assert catalogue.price_inr(DARSHAN) == 79


def test_an_offer_at_or_above_the_list_price_is_refused():
    """The fiction this module exists to prevent: a struck-through Rs 299 beside a "special" Rs 299,
    or worse, beside Rs 349."""
    for price in (299, 349):
        with pytest.raises(ValueError, match="list price"):
            offers.save("Fake sale", DARSHAN, price, INSIDE, LAST_DAY)


def test_a_row_written_by_hand_can_never_charge_more_than_the_list_price():
    """The second gate, for a row that bypassed save() - edited straight in sqlite, or stored before
    the rule existed. Charging MORE than the list price is the one outcome that cannot be allowed to
    depend on how the row got there."""
    with pytest.raises(ValueError):
        offers.save("Hand-edited", DARSHAN, 999, INSIDE, LAST_DAY)
    from app import db

    with db.transaction() as conn:
        conn.execute("INSERT INTO offers (name, product, price_inr, starts, ends) VALUES (?,?,?,?,?)",
                     ("Hand-edited", DARSHAN, 999, "2026-12-01", "2027-01-31"))
    # With the real offer still in place the bad row simply loses, because the cheaper window wins.
    assert catalogue.price_inr(DARSHAN) == 99
    # Alone, it must not be able to charge its own number. 299 is the list price, and the Rs 999 row
    # is ignored rather than honoured - the one outcome that cannot depend on how a row got there.
    offers.delete("New Year offer", DARSHAN)
    assert catalogue.price_inr(DARSHAN) == 299, "a bad row charged more than the list price"


def test_an_offer_that_ends_before_it_starts_is_refused():
    with pytest.raises(ValueError, match="before it starts"):
        offers.save("Typo offer", DARSHAN, 89, LAST_DAY, INSIDE)


def test_ending_an_offer_stays_ended_across_a_restart():
    """THE BUG IN MY FIRST VERSION OF THE SEEDER, which seeded whenever the table was empty. The
    proprietor ends the New Year offer by deleting its rows; the next restart put it straight back
    and the shop charged Rs 99 for something he had decided costs Rs 299 again. A marker records
    that this named offer was seeded once, so his decision survives the restart."""
    offers.delete("New Year offer", DARSHAN)
    offers.delete("New Year offer", DARPAN)
    assert offers.seed_launch_offer() == 0
    assert catalogue.price_inr(DARSHAN) == 299
    assert catalogue.price_inr(DARPAN) == 599


def test_seeding_never_overwrites_a_price_somebody_chose():
    """An older database, or rows added by hand, with no marker. The seed records the marker and
    writes nothing - ON CONFLICT would otherwise have re-priced a row sharing the offer's name."""
    from app import db

    with db.transaction() as conn:
        conn.execute("DELETE FROM offer_seeds")
        conn.execute("UPDATE offers SET price_inr = 149 WHERE product = ?", (DARSHAN,))
    assert offers.seed_launch_offer() == 0
    assert catalogue.price_inr(DARSHAN) == 149


def test_the_end_of_an_offer_is_announced_before_it_happens():
    """Rs 99 becoming Rs 299 is correct and is still a tripling, at midnight, from a date typed
    weeks earlier. `ending_within` is what the alert reads so the proprietor hears about it while
    extending it is a choice."""
    assert offers.ending_within(3, today=dt.date(2027, 1, 29)), "three days out and nothing was flagged"
    assert not offers.ending_within(3, today=INSIDE), "flagged five weeks early, which is noise"
    soon = offers.ending_within(3, today=dt.date(2027, 1, 29))
    # VARSH DARPAN'S OFFER ENDS THE SAME DAY AND IS DELIBERATELY NOT HERE: it is priced and dated
    # while fulfilment cannot yet write it, so telling the proprietor its price is about to rise names
    # a product nobody has been able to buy. It joins this set on the day it becomes sellable, which
    # is the first day the warning is true.
    # THE MATCHING REPORT JOINED THIS SET with (49), and belongs in it for exactly the reason in the
    # docstring above: on 1 February its Rs 199 becomes Rs 399, which is a tripling of the Rs 119 it
    # sold at for months, at midnight, from a date typed in December. It is the clearest case on the
    # list for the proprietor hearing about it while extending the offer is still a choice.
    assert {offer.product for offer in soon} == {DARSHAN, DARPAN, "matching-report"}


def test_the_offer_tells_the_customer_its_name_and_its_last_day():
    """"till 31 January 2027", not "limited time". The date is the difference between a true discount
    and a pressure tactic, and it is also what makes the claim checkable later."""
    offer = offers.offer_for(DARSHAN)
    assert offer.name == "New Year offer"
    assert offer.ends_text == "31 January 2027"


def test_a_product_with_no_offer_is_untouched():
    """Most of the catalogue: no struck-through number, because there is nothing true to strike through.

    THE EXAMPLE USED TO BE THE MATCHING REPORT, and (49) put that one on offer at Rs 199 against a
    Rs 399 list - so the test would have gone on passing while proving nothing about the case it is
    named for. The remedy guide is now the un-discounted product, and a day when it too goes on offer
    this test fails loudly instead of quietly becoming a tautology."""
    assert offers.offer_for("mangal-dosha-remedy") is None
    assert catalogue.price_inr("mangal-dosha-remedy") == catalogue.list_price_inr("mangal-dosha-remedy") == 59


def test_the_renamed_reports_keep_their_product_ids():
    """A rename is a display layer. The ids are on paid orders, entitlements and caches, so a buyer
    of "Kundli Darshan" and a buyer of the old "Janam Kundali Report" hold the same thing."""
    assert catalogue.product_name(DARSHAN) == "Kundli Darshan"
    assert catalogue.product_name(DARPAN) == "Jeevan Darpan"
    assert catalogue.item(DARSHAN).product == DARSHAN
    assert catalogue.sellable(DARPAN) is not None
