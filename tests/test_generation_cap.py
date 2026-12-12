"""The machine-wide cap on how many reports are written at once.

WHAT MAKES THIS TEST SET WORTH ANYTHING: one of these uses a real second PROCESS. The app runs
`uvicorn --workers 2`, so the only thing that makes the configured number mean what it says is the
file lock; a test that holds a slot in another THREAD is satisfied by the in-process semaphore alone
and would pass just as happily if the file locking were deleted. The PDF cap's own route test has
that shape - deliberately, it is testing the route - so this is the one that pins the mechanism.
"""

import os
import subprocess
import sys
import threading
import time

import pytest

from app.ai import report
from app.ai.client import GenerationBusy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_the_limit_is_three_and_comes_from_the_environment():
    """Three is the decision of 5 December, not a guess, and the file says what it costs.

    Pinned because the number is a trade rather than a maximum: twenty-five simultaneous orders
    already complete uncapped, so this exists to protect the AI rate limit and two vCPUs, and it
    makes the last customer of a big burst wait minutes instead of seconds. Changing it is a
    decision somebody takes, which means it should be visible when they take it.
    """
    report._reset_generation_slots()
    assert report.generation_limit() == 3
    os.environ["GENERATION_MAX_CONCURRENT"] = "7"
    try:
        report._reset_generation_slots()
        assert report.generation_limit() == 7, "the limit is not read from the environment"
    finally:
        del os.environ["GENERATION_MAX_CONCURRENT"]
        report._reset_generation_slots()


def test_the_cap_holds_against_a_slot_held_in_ANOTHER_PROCESS(tmp_path, monkeypatch):
    """The claim the whole design rests on, and the only test here that can prove it.

    A separate interpreter takes the one slot and holds it. Nothing in this process's memory knows
    that, so the in-process semaphore is wide open: if the file lock were not doing the work, the
    call below would sail through and this test would pass for the wrong reason. It is asserted the
    other way round too - once the holder exits, the slot must become available again, because a cap
    that leaks slots on process exit would wedge the site after one crash.
    """
    lock = tmp_path / "generation.lock"
    held, release = tmp_path / "held", tmp_path / "release"
    monkeypatch.setenv("GENERATION_LOCK", str(lock))
    monkeypatch.setenv("GENERATION_MAX_CONCURRENT", "1")
    report._reset_generation_slots()

    holder_code = (
        "import os, pathlib, time, sys\n"
        f"sys.path.insert(0, {ROOT!r})\n"
        f"os.environ['GENERATION_LOCK'] = {str(lock)!r}\n"
        "os.environ['GENERATION_MAX_CONCURRENT'] = '1'\n"
        "from app.ai import report\n"
        "with report._GENERATION_GATE.slot():\n"
        f"    pathlib.Path({str(held)!r}).write_text('held')\n"
        "    deadline = time.monotonic() + 30\n"
        f"    while not pathlib.Path({str(release)!r}).exists() and time.monotonic() < deadline:\n"
        "        time.sleep(0.05)\n"
    )
    holder = subprocess.Popen([sys.executable, "-c", holder_code], cwd=ROOT,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        deadline = time.monotonic() + 30
        while not held.exists() and time.monotonic() < deadline:
            if holder.poll() is not None:
                out, err = holder.communicate()
                pytest.fail(f"the holder process died before taking a slot: {err.decode()[-400:]}")
            time.sleep(0.05)
        assert held.exists(), "the holder never took the slot; the test proves nothing"

        # The slot is gone, and this process cannot know that except through the lock file.
        called = []
        monkeypatch.setattr(report, "_generate_report", lambda *a, **k: called.append(1) or {"ok": True})
        with pytest.raises(GenerationBusy):
            report.generate_report("kundali-report", "en", [], wait_for_slot=0.3)
        assert not called, "the report was written anyway; the cap refused nothing"
    finally:
        release.write_text("go")
        holder.wait(timeout=30)

    # And the slot comes back. A cap that keeps a dead process's slot wedges the site after a crash.
    monkeypatch.setattr(report, "_generate_report", lambda *a, **k: {"ok": True})
    assert report.generate_report("kundali-report", "en", [], wait_for_slot=5) == {"ok": True}


def test_a_paid_report_waits_for_its_slot_and_the_api_route_does_not(tmp_path, monkeypatch):
    """The asymmetry, which is the part a reader is most likely to 'tidy up' into one behaviour.

    Paid fulfilment runs in its own daemon thread and has a sale to protect, so it waits as long as
    it takes. The synchronous API route runs in the request threadpool, where a parked thread is one
    no other route can use - enough of them starve every page on the site, not just that endpoint -
    so it waits briefly and then answers honestly. Same gate, different patience.
    """
    monkeypatch.setenv("GENERATION_LOCK", str(tmp_path / "generation.lock"))
    monkeypatch.setenv("GENERATION_MAX_CONCURRENT", "1")
    report._reset_generation_slots()
    monkeypatch.setattr(report, "_generate_report", lambda *a, **k: {"ok": True})

    holding, letgo = threading.Event(), threading.Event()

    def hold():
        with report._GENERATION_GATE.slot():
            holding.set()
            letgo.wait(timeout=20)

    holder = threading.Thread(target=hold, daemon=True)
    holder.start()
    assert holding.wait(timeout=10), "the holder never took the slot"
    try:
        # The bounded caller gives up rather than holding a request thread.
        with pytest.raises(GenerationBusy):
            report.generate_report("kundali-report", "en", [], wait_for_slot=0.3)

        # The paid caller waits. Released shortly after, it must come back with the report, not an error.
        done: list = []
        waiter = threading.Thread(
            target=lambda: done.append(report.generate_report("kundali-report", "en", [])), daemon=True)
        waiter.start()
        time.sleep(0.4)
        assert not done, "the default wait did not queue at all"
        letgo.set()
        waiter.join(timeout=20)
        assert done == [{"ok": True}], "a paid report was refused a slot instead of waiting for one"
    finally:
        letgo.set()
        holder.join(timeout=20)


def test_the_wrapper_and_the_implementation_keep_their_names():
    """TWO OTHER TESTS NOW DEPEND ON THIS SPLIT, so it is pinned here rather than discovered there.

    Adding this cap turned `generate_report` into a six-line wrapper around `_generate_report`, and
    two numerology tests assert on `inspect.getsource` of the generator. They had been reading the
    implementation; after the wrapper they were reading six lines about concurrency and failing on
    the absence of logic that had not moved. They now name `_generate_report`.

    The brittleness is theirs - asserting on source text is a weak proxy for behaviour - but the
    failure mode is worth guarding: a wrapper that happened to contain the asserted string would have
    let them PASS while inspecting the wrong function, and nobody would have looked.
    """
    import inspect

    from app.ai import report

    assert callable(report._generate_report)
    wrapper = inspect.getsource(report.generate_report)
    assert "_generate_report(*args, **kwargs)" in wrapper, (
        "generate_report no longer delegates to _generate_report; the two numerology tests that "
        "inspect _generate_report need updating with it")
    implementation = inspect.getsource(report._generate_report)
    assert len(implementation) > len(wrapper), "the implementation should be the larger of the two"
    assert "_GENERATION_GATE" not in implementation, (
        "the cap belongs in the wrapper: the whole point is that no call site repeats it")
