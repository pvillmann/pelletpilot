"""Pellet bookkeeping: must give the same numbers as the Home Assistant helpers it replaces."""

import pytest

from pelletpilot.pellets import Pellets


def make(saved=None):
    store = {"data": dict(saved or {})}
    return Pellets(lambda: store["data"], lambda d: store.update(data=d)), store


def test_takeover_matches_home_assistant_helpers():
    # Values of a real setup (29.11.2026): utility_meter total, ESP counter, helpers
    pel, _ = make()
    pel.update(4568603.5)
    pel.configure({"rev_per_kg": 15300, "total": 13423847.5695, "refill_kg": 15.9, "refill_at": 13423848,
                   "clean_at": 8860642})
    s = pel.snapshot()
    assert s["tank_kg"] == pytest.approx(15.9, abs=0.05)          # HA: Pellets im Tank 15.9
    assert s["since_cleaning_kg"] == pytest.approx(298.249, abs=0.01)  # HA: seit Reinigung 298.2 (rounded)
    assert s["total_kg"] == pytest.approx(13423847.57 / 15300, abs=0.01)
    # burning 1 kg moves everything by 1 kg
    pel.update(4568603.5 + 15300)
    s = pel.snapshot()
    assert s["tank_kg"] == pytest.approx(14.9, abs=0.05)
    assert s["since_cleaning_kg"] == pytest.approx(299.249, abs=0.01)


def test_counter_reset_carries_on_and_survives_restart():
    pel, store = make({"rev_per_kg": 10000})
    pel.update(50000)
    pel.update(60000)
    pel.update(100)  # ESP counter started again (power cut)
    assert pel.total == 60100
    # restart of the app: offset and last value come back from the store
    pel2, _ = make(store["data"])
    pel2.update(200)
    assert pel2.total == 60200
    assert pel2.snapshot()["total_kg"] == pytest.approx(6.02)


def test_refill_and_cleaning():
    pel, _ = make({"rev_per_kg": 10000})
    with pytest.raises(ValueError):
        pel.refill(15)  # no counter yet
    pel.update(1000)
    pel.refill(15)
    pel.cleaned()
    pel.update(1000 + 25000)
    s = pel.snapshot()
    assert s["tank_kg"] == 12.5
    assert s["since_cleaning_kg"] == 2.5
    with pytest.raises(ValueError):
        pel.configure({"rev_per_kg": 5})
