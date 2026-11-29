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


def test_level_sensor_reserve_suggestion_and_correction():
    pel, _ = make({"rev_per_kg": 15000})
    assert pel.sensor_code(0) and pel.snapshot()["sensor"] == "off"
    pel.update(0)
    pel.sensor_code(10)
    pel.refill(15)
    pel.configure({"reserve_kg": 3, "reserve_correct": True})
    # the stove really needs 16000 rev/kg: 12 kg burnt until the sensor trips
    pel.update(12 * 16000)
    assert pel.snapshot()["tank_kg"] == pytest.approx(15 - 12 * 16000 / 15000, abs=0.01)  # estimate drifted
    assert pel.sensor_code(11)
    s = pel.snapshot()
    assert s["sensor"] == "low" and s["low_time"]
    assert s["suggested_rev_per_kg"] == 16000
    assert s["tank_kg"] == 3  # corrected to the reserve
    pel.configure({"apply_suggestion": True})
    assert pel.snapshot()["rev_per_kg"] == 16000


def test_level_sensor_without_reserve_only_reports():
    pel, _ = make({"rev_per_kg": 15000})
    pel.update(1000)
    pel.refill(15)
    pel.sensor_code(10)
    pel.update(1000 + 150000)
    pel.sensor_code(11)
    s = pel.snapshot()
    assert s["sensor"] == "low" and s["suggested_rev_per_kg"] is None
    assert s["tank_kg"] == 5  # unchanged estimate
    # no reserve event when the app starts while the sensor already says "low"
    pel2, _ = make({"rev_per_kg": 15000})
    pel2.update(5)
    pel2.sensor_code(11)
    assert pel2.snapshot()["low_time"] is None


def test_warning_limits_without_sensor():
    pel, _ = make({"rev_per_kg": 10000})
    assert pel.snapshot()["low"] is None  # nothing known yet
    pel.update(0)
    pel.refill(10)
    s = pel.snapshot()
    assert s["low"] is False and s["refill_now"] is False and s["warn_kg"] == 4 and s["min_kg"] == 2
    pel.update(65000)  # 6.5 kg burnt -> 3.5 kg left
    s = pel.snapshot()
    assert s["low"] is True and s["refill_now"] is False
    pel.update(85000)  # 1.5 kg left
    assert pel.snapshot()["refill_now"] is True
    pel.refill(15)  # refilled: both off again
    s = pel.snapshot()
    assert s["low"] is False and s["refill_now"] is False
    pel.configure({"warn_kg": 20})
    assert pel.snapshot()["low"] is True
    with pytest.raises(ValueError):
        pel.configure({"min_kg": -1})


def test_level_sensor_alone_raises_low():
    pel, _ = make({"rev_per_kg": 10000})
    pel.update(0)  # counter, but no tank content known
    pel.sensor_code(10)
    assert pel.snapshot()["low"] is False
    pel.sensor_code(11)
    assert pel.snapshot()["low"] is True and pel.snapshot()["refill_now"] is None
