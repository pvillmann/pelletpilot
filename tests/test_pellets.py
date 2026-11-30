"""Pellet bookkeeping from the hours per power level: must give the same numbers as the Home Assistant helpers."""

import pytest

from pelletpilot.pellets import DEFAULT_KG_H, DEFAULT_KG_START, Pellets


def make(saved=None):
    store = {"data": dict(saved or {})}
    return Pellets(lambda: store["data"], lambda d: store.update(data=d)), store


H0 = [1686.0, 589.0, 554.0, 633.0, 4291.0]


def hours(*add):
    return [h + a for h, a in zip(H0, list(add) + [0] * (5 - len(add)))]


def test_hours_per_level_and_starts_drive_the_kg():
    pel, _ = make()
    assert not pel.info(None, None) and not pel.snapshot()["available"]
    pel.info(H0, 3500)  # first frame: starting point only
    s = pel.snapshot()
    assert s["available"] and s["total_kg"] == 0 and s["tank_kg"] is None
    pel.refill(20)
    pel.cleaned()
    # real interval 20.11. -> 29.11.2026: 22 sacks between two runs to empty = 345.6 kg
    # (in 10 steps: one frame never carries more than 24 h per level / 20 ignitions)
    for i in range(1, 11):
        assert pel.info(hours(*[d * i / 10 for d in (66.6, 28.52, 20.71, 17.34, 32.19)]), 3500 + 38 * i / 10)
    s = pel.snapshot()
    assert s["total_kg"] == pytest.approx(345.6, abs=1.5)
    assert s["tank_kg"] == pytest.approx(20 - s["total_kg"], abs=0.01)
    assert s["since_cleaning_kg"] == pytest.approx(s["total_kg"], abs=0.01)


def test_factor_change_only_affects_what_follows():
    pel, _ = make()
    pel.info(H0, 100)
    pel.refill(20)
    pel.info(hours(0, 0, 0, 0, 1), 100)  # 1 h at power 5
    assert pel.snapshot()["tank_kg"] == pytest.approx(20 - DEFAULT_KG_H[4])
    pel.configure({"kg_h_5": 4.0, "kg_start": 0.5})
    s = pel.snapshot()
    assert s["tank_kg"] == pytest.approx(20 - DEFAULT_KG_H[4])  # no jump
    assert s["kg_h"][4] == 4.0 and s["kg_h_5"] == 4.0 and s["kg_start"] == 0.5
    pel.info(hours(0, 0, 0, 0, 2), 101)  # 1 h more at power 5, one ignition
    assert pel.snapshot()["tank_kg"] == pytest.approx(20 - DEFAULT_KG_H[4] - 4.0 - 0.5)
    with pytest.raises(ValueError):
        pel.configure({"kg_h_1": -1})
    with pytest.raises(ValueError):
        pel.configure({"kg_h": [1, 2]})


def test_counter_jumps_are_not_counted():
    pel, _ = make()
    pel.info(H0, 100)
    assert not pel.info(hours(0, 0, 0, 0, 30), 100)  # 30 h in one step: not plausible
    assert pel.snapshot()["total_kg"] == 0
    pel.info(hours(0, 0, 0, 0, 31), 100)  # counts again from the new starting point
    assert pel.snapshot()["total_kg"] == pytest.approx(DEFAULT_KG_H[4])
    assert not pel.info(H0, 100)  # going backwards: new starting point
    assert pel.snapshot()["total_kg"] == pytest.approx(DEFAULT_KG_H[4])


def test_state_survives_restart_and_takeover():
    pel, store = make()
    pel.info(H0, 100)
    pel.configure({"burnt": 1344.6, "tank_kg": 9.5, "since_cleaning_kg": 30.0})
    pel.info(hours(1), 100)
    pel._persist(force=True)
    pel2, _ = make(store["data"])
    s = pel2.snapshot()
    assert s["total_kg"] == pytest.approx(1344.6 + DEFAULT_KG_H[0])
    assert s["tank_kg"] == pytest.approx(9.5 - DEFAULT_KG_H[0])
    assert s["since_cleaning_kg"] == pytest.approx(30 + DEFAULT_KG_H[0])
    # moving the total keeps tank and cleaning
    pel2.configure({"burnt": 0})
    s = pel2.snapshot()
    assert s["total_kg"] == 0 and s["tank_kg"] == pytest.approx(9.5 - DEFAULT_KG_H[0])


def test_migration_from_auger_bookkeeping():
    # 0.2.x stored kg as revolutions: tank and cleaning must carry over unchanged
    pel, store = make({"rev_per_kg": 15300.0, "offset": 0.0, "last_raw": 13778294.0, "refill_kg": 22.8,
                       "refill_at": 13778294.0, "clean_at": 13425794.0})
    pel.update(13778294.0 + 15300)  # 1 kg by the old rule
    pel.info(H0, 100)
    s = pel.snapshot()
    assert s["tank_kg"] == pytest.approx(21.8, abs=0.01)
    assert s["since_cleaning_kg"] == pytest.approx((352500 + 15300) / 15300, abs=0.01)
    assert "rev_per_kg" not in store["data"] and "refill_at" not in store["data"]
    assert s["revolutions"] == 13778294.0 + 15300


def test_auger_counter_reset_carries_on():
    pel, store = make()
    pel.update(50000)
    pel.update(60000)
    pel.update(100)  # ESP counter started again (power cut)
    assert pel.revolutions == 60100
    pel2, _ = make(store["data"])
    pel2.update(200)
    assert pel2.revolutions == 60200


def test_refill_and_cleaning_need_data():
    pel, _ = make()
    with pytest.raises(ValueError):
        pel.refill(15)
    with pytest.raises(ValueError):
        pel.cleaned()


def test_level_sensor_reserve_suggestion_and_correction():
    pel, _ = make()
    assert pel.sensor_code(0) and pel.snapshot()["sensor"] == "off"
    pel.info(H0, 100)
    pel.sensor_code(10)
    pel.refill(15)
    pel.configure({"reserve_kg": 3, "reserve_correct": True})
    pel.info(hours(0, 0, 0, 0, 3), 100)  # calculated 3 x 3.58 = 10.74 kg, really 12 kg (15 - reserve)
    assert pel.sensor_code(11)
    s = pel.snapshot()
    assert s["sensor"] == "low" and s["low_time"]
    assert s["suggested_factor"] == pytest.approx(12 / (3 * DEFAULT_KG_H[4]), abs=0.001)
    assert s["tank_kg"] == 3  # corrected to the reserve
    pel.configure({"apply_suggestion": True})
    s = pel.snapshot()
    assert s["kg_h_5"] == pytest.approx(DEFAULT_KG_H[4] * 12 / (3 * DEFAULT_KG_H[4]), abs=0.01)
    assert s["kg_start"] == pytest.approx(DEFAULT_KG_START * 12 / 10.74, abs=0.01)
    assert s["suggested_factor"] is None


def test_level_sensor_without_reserve_only_reports():
    pel, _ = make()
    pel.info(H0, 100)
    pel.refill(15)
    pel.sensor_code(10)
    pel.info(hours(0, 0, 0, 0, 2), 100)
    pel.sensor_code(11)
    s = pel.snapshot()
    assert s["sensor"] == "low" and s["suggested_factor"] is None
    assert s["tank_kg"] == pytest.approx(15 - 2 * DEFAULT_KG_H[4])
    pel2, _ = make()  # no reserve event when the app starts while the sensor already says "low"
    pel2.info(H0, 100)
    pel2.sensor_code(11)
    assert pel2.snapshot()["low_time"] is None


def test_warning_limits_without_sensor():
    pel, _ = make({"kg_h": [1, 2, 3, 4, 5]})
    assert pel.snapshot()["low"] is None  # nothing known yet
    pel.info(H0, 100)
    pel.refill(10)
    s = pel.snapshot()
    assert s["low"] is False and s["refill_now"] is False and s["warn_kg"] == 4 and s["min_kg"] == 2
    pel.info(hours(6.5), 100)  # 6.5 kg burnt -> 3.5 kg left
    s = pel.snapshot()
    assert s["low"] is True and s["refill_now"] is False
    pel.info(hours(8.5), 100)  # 1.5 kg left
    assert pel.snapshot()["refill_now"] is True
    pel.refill(15)
    s = pel.snapshot()
    assert s["low"] is False and s["refill_now"] is False
    pel.configure({"warn_kg": 20})
    assert pel.snapshot()["low"] is True
    with pytest.raises(ValueError):
        pel.configure({"min_kg": -1})


def test_level_sensor_alone_raises_low():
    pel, _ = make()
    pel.info(H0, 100)  # data, but no tank content known
    pel.sensor_code(10)
    assert pel.snapshot()["low"] is False
    pel.sensor_code(11)
    assert pel.snapshot()["low"] is True and pel.snapshot()["refill_now"] is None
