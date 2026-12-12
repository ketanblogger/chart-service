import pytest


def pytest_configure(config):
    config.addinivalue_line("markers", "browser: needs headless Chromium (Playwright); skipped when it cannot launch")


@pytest.fixture(autouse=True)
def _never_touch_the_real_database_or_razorpay(tmp_path, monkeypatch):
    """Default isolation for every test (modules may override): a throw-away SQLite file - the report gate now
    looks up paid orders - and no Razorpay or Anthropic credentials from a developer's .env, so no test can
    ever make a billed call (tests that need a key set a fake one themselves)."""
    monkeypatch.setenv("APP_DB", str(tmp_path / "app.db"))
    monkeypatch.setenv("RASHIFAL_RUNS_DIR", str(tmp_path / "rashifal-runs"))  # scripts/rashifal_refresh.py run reports
    # A test report written into the real cache is keyed like a real one, so a paying customer whose birth
    # details hash to the same id would be served it. Keep every generated artefact inside tmp_path.
    monkeypatch.setenv("REPORTS_DIR", str(tmp_path / "reports"))
    monkeypatch.setenv("PDFS_DIR", str(tmp_path / "pdfs"))
    # AND THE RENDER SLOT, which is a lock on the WHOLE MACHINE, not on this test run. It defaults to
    # var/pdf-render.lock, so every unrelated process sharing that directory shares the one slot: the
    # long suite runs in a worktree whose var/ is a symlink to this one, and a browser check rendering
    # a page beside it took the slot and made /api/muhurta/pdf answer 503 "the printer is busy". The
    # suite then reported a network-cap failure that was nothing of the sort - the route, the cap and
    # the test were all correct, and the collision came from outside the run entirely. The three tests
    # that are ABOUT the lock set their own path already; this is for the hundreds that merely render.
    monkeypatch.setenv("PDF_RENDER_LOCK", str(tmp_path / "pdf-render.lock"))
    for name in ("RAZORPAY_KEY_ID", "RAZORPAY_KEY_SECRET", "RAZORPAY_WEBHOOK_SECRET",
                 "ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
        monkeypatch.delenv(name, raising=False)


@pytest.fixture(autouse=True)
def _the_offer_production_is_running(_never_touch_the_real_database_or_razorpay):
    """SEED THE LAUNCH OFFER INTO EVERY TEST DATABASE, because from 5 December 2026 a price is not a
    constant: app/payments/catalogue.py holds the LIST price and app/payments/offers.py may charge
    less inside a named, dated window. A throw-away database starts with no offers, so without this
    every test would exercise list prices - Rs 299 and Rs 599 - while the live shop charges Rs 99 and
    Rs 299. The suite would have been green about a configuration nobody runs.

    A test that wants the post-offer world asks for it explicitly (tests/test_offers.py does), which
    is the right way round: the default is what customers meet today.
    """
    from app.payments import offers

    offers.seed_launch_offer()


@pytest.fixture
def pack_on_sale(monkeypatch):
    """Puts the withdrawn consultation tiers back ON SALE, for one test only.

    Both bundling tiers were withdrawn in December 2026: questions are bought out of the wallet at Rs 9
    (app/ai/chat_store.question_price_paise), so `catalogue.sellable()` returns None for them and the
    order API refuses the id with a 422 before any of it is reached.

    THE PURCHASE ROUTE IS CLOSED; THE FULFILMENT PATH IS NOT. Orders placed while the tiers were on sale
    still have to be honoured - a webhook can still arrive for one, their credits are still spent first,
    and the report they bundled still has to be generated exactly once. Every test that needs this
    fixture is testing that machinery, and the way to keep testing it is to open the sale for the length
    of the test rather than to delete the coverage.

    `item()` reads `_PACKS` at call time, so replacing the mapping is enough and nothing leaks past the
    test. Asserting on the WITHDRAWAL belongs in tests/test_paywall_offers.py and
    tests/test_mini_pack.py, which must not use this fixture.
    """
    from app.payments import catalogue

    packs = dict(catalogue._PACKS)
    for pid in (catalogue.BASIC_PACK, catalogue.PREMIUM_PACK):
        price, report, _ = packs[pid]
        packs[pid] = (price, report, True)
    monkeypatch.setattr(catalogue, "_PACKS", packs)
    return packs
