"""Pellet consumption from the auger revolutions the ESP counts.

The ESP sums up the auger revolutions itself (it keeps counting while the network is down). Its counter
can start again at 0 after a power cut; like a Home Assistant utility_meter we then carry on from the last
value. Everything else is bookkeeping:

    total revolutions = offset + ESP counter
    total kg          = total revolutions / revolutions per kg
    tank              = kg after the last refill - kg burnt since then
    since cleaning    = kg burnt since the last cleaning
    warnings          = tank below "warning" (or the level sensor trips) / tank below "minimum"
                        (no forecast in hours: consumption depends on weather and house, it would be a guess)

Optional pellet level sensor (an MCZ accessory, field "pellet_sensor" of the info frame): 0 = off/not fitted,
10 = level OK, 11 = pellets running low (the sensor sits at a fixed height: the "reserve"). When it switches
to "low" we remember the counter. With a known reserve (kg left when the sensor trips) this gives
  - an optional correction of the estimated tank content (tank = reserve), and
  - a suggested calibration: revolutions since the last refill / kg burnt since then.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
import time

# Object ids of the counter on the ESP: PelletPilot firmware, and the German name used by early setups
COUNTER_IDS = ("auger_revolutions_total", "schnecke_umdrehungen_gesamt")
DEFAULTS = {"rev_per_kg": 15300.0, "offset": 0.0, "last_raw": None, "refill_kg": None, "refill_at": None,
            "refill_time": None, "clean_at": None, "clean_time": None,
            "warn_kg": 4.0, "min_kg": 2.0,
            "reserve_kg": None, "reserve_correct": False, "low_at": None, "low_time": None, "suggested_rev_per_kg": None}
SENSOR = {0: "off", 10: "ok", 11: "low"}
SAVE_EVERY = 600  # seconds: the counter is persisted at most every 10 min (and on every reset/action)


class Pellets:
    def __init__(self, load: Callable[[], dict], save: Callable[[dict], None]) -> None:
        self._save = save
        self.cfg = {**DEFAULTS, **load()}
        self.raw: float | None = None
        self.sensor: str | None = None  # off / ok / low, None = unknown
        self._saved = 0.0

    # ---------------------------------------------------------------- counter
    def update(self, raw: float) -> bool:
        """New counter value from the ESP. Returns True when something changed."""
        last = self.cfg["last_raw"]
        reset = last is not None and raw < last - 1  # counter started again (power cut): carry on
        if reset:
            self.cfg["offset"] += last
        changed = raw != self.raw
        self.raw = raw
        self.cfg["last_raw"] = raw
        self._persist(force=reset)  # offset and the new start value must be stored together
        return changed

    def _persist(self, force: bool = False) -> None:
        if force or time.monotonic() - self._saved > SAVE_EVERY:
            self._save(dict(self.cfg))
            self._saved = time.monotonic()

    @property
    def total(self) -> float | None:
        return None if self.raw is None else self.cfg["offset"] + self.raw

    def _kg(self, revolutions: float | None) -> float | None:
        return None if revolutions is None else revolutions / self.cfg["rev_per_kg"]

    # ---------------------------------------------------------------- level sensor
    def sensor_code(self, code: int | None) -> bool:
        """Pellet sensor value from the info frame. Returns True when its state changed."""
        state = None if code is None else SENSOR.get(int(code), f"code {code}")
        if state == self.sensor:
            return False
        before, self.sensor = self.sensor, state
        if state == "low" and before == "ok" and self.total is not None:
            self._reserve_reached()
        return True

    def _reserve_reached(self) -> None:
        c, total = self.cfg, self.total
        c.update(low_at=total, low_time=_now())
        if c["reserve_kg"] is not None and c["refill_kg"] is not None and c["refill_at"] is not None:
            burnt = c["refill_kg"] - c["reserve_kg"]
            if burnt >= 5:  # only meaningful after a real refill
                c["suggested_rev_per_kg"] = round((total - c["refill_at"]) / burnt)
        if c["reserve_correct"] and c["reserve_kg"] is not None:
            # re-anchor the estimate: now there is exactly the reserve in the tank
            c.update(refill_kg=c["reserve_kg"], refill_at=total, refill_time=c["low_time"])
        self._persist(force=True)

    # ---------------------------------------------------------------- actions
    def refill(self, kg: float) -> None:
        """Tank refilled: kg = what is in the tank now (rest + added)."""
        if self.total is None:
            raise ValueError("no auger counter from the ESP yet")
        self.cfg.update(refill_kg=float(kg), refill_at=self.total, refill_time=_now())
        self._persist(force=True)

    def cleaned(self) -> None:
        if self.total is None:
            raise ValueError("no auger counter from the ESP yet")
        self.cfg.update(clean_at=self.total, clean_time=_now())
        self._persist(force=True)

    def configure(self, values: dict) -> None:
        """Calibration and takeover of an existing bookkeeping (e.g. from Home Assistant helpers).

        rev_per_kg: revolutions per kg. total: the counter total to continue from (sets the offset).
        refill_kg/refill_at, clean_at: as in an existing setup (revolutions).
        """
        if "rev_per_kg" in values:
            if not 1000 <= float(values["rev_per_kg"]) <= 100000:
                raise ValueError("rev_per_kg: 1000-100000")
            self.cfg["rev_per_kg"] = float(values["rev_per_kg"])
        if "total" in values:
            if self.raw is None:
                raise ValueError("no auger counter from the ESP yet")
            self.cfg["offset"] = float(values["total"]) - self.raw
        for key in ("warn_kg", "min_kg"):
            if key in values:
                if not 0 <= float(values[key]) <= 200:
                    raise ValueError(f"{key}: 0-200")
                self.cfg[key] = float(values[key])
        for key in ("refill_kg", "refill_at", "clean_at", "reserve_kg"):
            if key in values:
                self.cfg[key] = None if values[key] is None else float(values[key])
        if "reserve_correct" in values:
            self.cfg["reserve_correct"] = bool(values["reserve_correct"])
        if values.get("apply_suggestion") and self.cfg["suggested_rev_per_kg"]:
            self.cfg["rev_per_kg"] = float(self.cfg["suggested_rev_per_kg"])
        self._persist(force=True)

    # ---------------------------------------------------------------- view
    def snapshot(self) -> dict:
        total = self.total
        c = self.cfg
        tank = since_clean = None
        if total is not None and c["refill_kg"] is not None and c["refill_at"] is not None:
            tank = round(c["refill_kg"] - self._kg(total - c["refill_at"]), 2)
        if total is not None and c["clean_at"] is not None:
            since_clean = round(self._kg(total - c["clean_at"]), 2)
        low = (tank is not None and tank <= c["warn_kg"]) or self.sensor == "low"
        refill_now = tank is not None and tank <= c["min_kg"]
        return {
            "available": total is not None,
            "low": low if (tank is not None or self.sensor in ("ok", "low")) else None,
            "refill_now": refill_now if tank is not None else None,
            "warn_kg": c["warn_kg"], "min_kg": c["min_kg"],
            "revolutions": None if total is None else round(total, 1),
            "esp_counter": self.raw,
            "rev_per_kg": c["rev_per_kg"],
            "total_kg": None if total is None else round(self._kg(total), 3),
            "tank_kg": tank,
            "since_cleaning_kg": since_clean,
            "refill_kg": c["refill_kg"], "refill_time": c["refill_time"], "clean_time": c["clean_time"],
            "sensor": self.sensor, "reserve_kg": c["reserve_kg"], "reserve_correct": c["reserve_correct"],
            "low_time": c["low_time"], "suggested_rev_per_kg": c["suggested_rev_per_kg"],
        }


def _now() -> str:
    return datetime.now(UTC).isoformat()
