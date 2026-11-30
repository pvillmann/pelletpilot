"""Pellet consumption from the time the stove spends at each power level.

The stove counts itself how long it ran at power 1-5 and how often it ignited (info frame fields 38-42 and
45). These counters live on the mainboard, so nothing is lost while the network or the app is down. Every new
info frame adds the difference since the last one, with the factors valid at that moment:

    burnt += sum(hours at level n since last frame x kg per hour at level n) + new ignitions x kg per start

Changing a factor therefore only affects what comes after, the totals never jump. Everything else is
bookkeeping on top of "burnt":

    tank           = kg in the tank after the last refill - kg burnt since then
    since cleaning = kg burnt since the last cleaning
    warnings       = tank below "warning" (or the level sensor trips) / tank below "minimum"

Why not the auger revolutions: the auger speed the stove reports is the set point of the current power level,
not a measurement. Counting revolutions is just another weighting of the hours per level, and on this stove
one revolution at power 5 moves about 20 % more pellets than at power 1. The revolutions are still counted
and shown (the ESP firmware sums them), they just no longer drive the kg.

"kg per start" covers one cycle of ignition and shutdown: the pellets loaded for the ignition and what burns
off while the stove goes out. Neither shows up in the hours per power level.

Optional pellet level sensor (an MCZ accessory, field "pellet_sensor" of the info frame): 0 = off/not fitted,
10 = level OK, 11 = pellets running low (the sensor sits at a fixed height: the "reserve"). When it switches
to "low", with a known reserve (kg left when the sensor trips) this gives
  - an optional correction of the estimated tank content (tank = reserve), and
  - a suggested correction factor for all consumption values: really burnt / calculated since the last refill.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
import time

# Object ids of the auger counter on the ESP: PelletPilot firmware, and the German name used by early setups
COUNTER_IDS = ("auger_revolutions_total", "schnecke_umdrehungen_gesamt")
LEVELS = 5
# Starting values from a real MCZ hydro stove (Nov. 2026, 22 sacks between two runs to empty)
DEFAULT_KG_H = [1.02, 1.66, 2.30, 2.94, 3.58]
DEFAULT_KG_START = 0.41
DEFAULTS = {"kg_h": DEFAULT_KG_H, "kg_start": DEFAULT_KG_START,
            "burnt": 0.0, "last_hours": None, "last_ignitions": None,
            "offset": 0.0, "last_raw": None,
            "refill_kg": None, "refill_burnt": None, "refill_time": None, "clean_burnt": None, "clean_time": None,
            "warn_kg": 4.0, "min_kg": 2.0,
            "reserve_kg": None, "reserve_correct": False, "low_time": None, "suggested_factor": None}
SENSOR = {0: "off", 10: "ok", 11: "low"}
SAVE_EVERY = 600  # seconds: the totals are persisted at most every 10 min (and on every action)
MAX_STEP_HOURS = 24.0  # plausibility per frame: more is a counter jump (board swapped/reset), not burning
MAX_STEP_IGNITIONS = 20


class Pellets:
    def __init__(self, load: Callable[[], dict], save: Callable[[dict], None]) -> None:
        self._save = save
        self.cfg = {**DEFAULTS, **load()}
        self.cfg["kg_h"] = list(self.cfg["kg_h"])
        self.raw: float | None = None
        self.sensor: str | None = None  # off / ok / low, None = unknown
        self._saved = 0.0

    # ---------------------------------------------------------------- hours per power level (drive the kg)
    def info(self, hours: list | None, ignitions: float | None) -> bool:
        """Hours per power level and ignitions from the info frame. Returns True when the kg changed."""
        if not hours or len(hours) != LEVELS or any(h is None for h in hours) or ignitions is None:
            return False
        c = self.cfg
        last_h, last_i = c["last_hours"], c["last_ignitions"]
        c["last_hours"], c["last_ignitions"] = [float(h) for h in hours], float(ignitions)
        if last_h is None or last_i is None:
            self._migrate()
            self._persist(force=True)  # first frame: only the starting point
            return True
        dh = [float(h) - float(o) for h, o in zip(hours, last_h)]
        di = float(ignitions) - float(last_i)
        if any(d < 0 or d > MAX_STEP_HOURS for d in dh) or not 0 <= di <= MAX_STEP_IGNITIONS:
            self._persist(force=True)  # counters jumped: start again from here, count nothing
            return False
        kg = sum(d * k for d, k in zip(dh, c["kg_h"])) + di * c["kg_start"]
        if kg <= 0:
            return False
        c["burnt"] += kg
        self._migrate()
        self._persist()
        return True

    @property
    def available(self) -> bool:
        return self.cfg["last_hours"] is not None

    # ---------------------------------------------------------------- auger counter (information only)
    def update(self, raw: float) -> bool:
        """New auger counter value from the ESP. Returns True when it changed."""
        last = self.cfg["last_raw"]
        reset = last is not None and raw < last - 1  # counter started again (power cut): carry on
        if reset:
            self.cfg["offset"] += last
        changed = raw != self.raw
        self.raw = raw
        self.cfg["last_raw"] = raw
        self._migrate()
        self._persist(force=reset)  # offset and the new start value must be stored together
        return changed

    @property
    def revolutions(self) -> float | None:
        return None if self.raw is None else self.cfg["offset"] + self.raw

    def _migrate(self) -> None:
        """Bookkeeping of 0.2.x counted kg from the auger revolutions: carry tank and cleaning over once."""
        c, rev = self.cfg, self.revolutions
        if "rev_per_kg" not in c or rev is None or not self.available:
            return
        per_kg = float(c.pop("rev_per_kg")) or 15300.0
        if c.get("refill_at") is not None and c["refill_kg"] is not None and c["refill_burnt"] is None:
            c["refill_kg"] = round(c["refill_kg"] - (rev - c["refill_at"]) / per_kg, 2)
            c["refill_burnt"] = c["burnt"]
        if c.get("clean_at") is not None and c["clean_burnt"] is None:
            c["clean_burnt"] = c["burnt"] - (rev - c["clean_at"]) / per_kg
        for key in ("refill_at", "clean_at", "low_at", "suggested_rev_per_kg"):
            c.pop(key, None)
        self._persist(force=True)

    def _persist(self, force: bool = False) -> None:
        if force or time.monotonic() - self._saved > SAVE_EVERY:
            self._save(dict(self.cfg))
            self._saved = time.monotonic()

    # ---------------------------------------------------------------- level sensor
    def sensor_code(self, code: int | None) -> bool:
        """Pellet sensor value from the info frame. Returns True when its state changed."""
        state = None if code is None else SENSOR.get(int(code), f"code {code}")
        if state == self.sensor:
            return False
        before, self.sensor = self.sensor, state
        if state == "low" and before == "ok" and self.available:
            self._reserve_reached()
        return True

    def _reserve_reached(self) -> None:
        c = self.cfg
        c["low_time"] = _now()
        if c["reserve_kg"] is not None and c["refill_kg"] is not None and c["refill_burnt"] is not None:
            really = c["refill_kg"] - c["reserve_kg"]
            calculated = c["burnt"] - c["refill_burnt"]
            if really >= 5 and calculated > 0:  # only meaningful after a real refill
                c["suggested_factor"] = round(really / calculated, 3)
        if c["reserve_correct"] and c["reserve_kg"] is not None:
            # re-anchor the estimate: now there is exactly the reserve in the tank
            c.update(refill_kg=c["reserve_kg"], refill_burnt=c["burnt"], refill_time=c["low_time"])
        self._persist(force=True)

    # ---------------------------------------------------------------- actions
    def _need_data(self) -> None:
        if not self.available:
            raise ValueError("no operating hours from the stove yet")

    def refill(self, kg: float) -> None:
        """Tank refilled: kg = what is in the tank now (rest + added)."""
        self._need_data()
        self.cfg.update(refill_kg=float(kg), refill_burnt=self.cfg["burnt"], refill_time=_now())
        self._persist(force=True)

    def cleaned(self) -> None:
        self._need_data()
        self.cfg.update(clean_burnt=self.cfg["burnt"], clean_time=_now())
        self._persist(force=True)

    def configure(self, values: dict) -> None:
        """Consumption factors, warning limits and takeover of an existing bookkeeping.

        kg_h (list of 5) or kg_h_1 ... kg_h_5: kg per hour at power 1-5. kg_start: kg per start (ignition + going out).
        burnt: total to continue from. tank_kg: what is in the tank now. since_cleaning_kg: burnt since cleaning.
        total: auger revolutions to continue from (information only).
        """
        c = self.cfg
        new_kg_h = list(c["kg_h"])
        if "kg_h" in values:
            if len(values["kg_h"]) != LEVELS:
                raise ValueError(f"kg_h: {LEVELS} values")
            new_kg_h = [float(v) for v in values["kg_h"]]
        for n in range(1, LEVELS + 1):
            if f"kg_h_{n}" in values:
                new_kg_h[n - 1] = float(values[f"kg_h_{n}"])
        if any(not 0 <= v <= 20 for v in new_kg_h):
            raise ValueError("kg_h: 0-20 kg/h")
        if "kg_start" in values and not 0 <= float(values["kg_start"]) <= 5:
            raise ValueError("kg_start: 0-5 kg")
        for key in ("warn_kg", "min_kg"):
            if key in values and not 0 <= float(values[key]) <= 200:
                raise ValueError(f"{key}: 0-200")
        if values.get("apply_suggestion") and c["suggested_factor"]:
            f = float(c["suggested_factor"])
            new_kg_h = [round(v * f, 3) for v in new_kg_h]
            c["kg_start"] = round(c["kg_start"] * f, 3)
            c["suggested_factor"] = None
        c["kg_h"] = new_kg_h
        if "kg_start" in values:
            c["kg_start"] = float(values["kg_start"])
        if "burnt" in values:
            # continue from another total; tank and cleaning keep their values
            shift = float(values["burnt"]) - c["burnt"]
            c["burnt"] = float(values["burnt"])
            for key in ("refill_burnt", "clean_burnt"):
                if c[key] is not None:
                    c[key] += shift
        if "total" in values:
            if self.raw is None:
                raise ValueError("no auger counter from the ESP yet")
            c["offset"] = float(values["total"]) - self.raw
        if values.get("tank_kg") is not None:
            self._need_data()
            c.update(refill_kg=float(values["tank_kg"]), refill_burnt=c["burnt"])
        if values.get("since_cleaning_kg") is not None:
            self._need_data()
            c["clean_burnt"] = c["burnt"] - float(values["since_cleaning_kg"])
        for key in ("warn_kg", "min_kg"):
            if key in values:
                c[key] = float(values[key])
        if "reserve_kg" in values:
            c["reserve_kg"] = None if values["reserve_kg"] is None else float(values["reserve_kg"])
        if "reserve_correct" in values:
            c["reserve_correct"] = bool(values["reserve_correct"])
        self._persist(force=True)

    # ---------------------------------------------------------------- view
    def snapshot(self) -> dict:
        c = self.cfg
        ok = self.available
        tank = since_clean = None
        if ok and c["refill_kg"] is not None and c["refill_burnt"] is not None:
            tank = round(c["refill_kg"] - (c["burnt"] - c["refill_burnt"]), 2)
        if ok and c["clean_burnt"] is not None:
            since_clean = round(c["burnt"] - c["clean_burnt"], 2)
        low = (tank is not None and tank <= c["warn_kg"]) or self.sensor == "low"
        refill_now = tank is not None and tank <= c["min_kg"]
        rev = self.revolutions
        return {
            "available": ok,
            "low": low if (tank is not None or self.sensor in ("ok", "low")) else None,
            "refill_now": refill_now if tank is not None else None,
            "warn_kg": c["warn_kg"], "min_kg": c["min_kg"],
            "kg_h": list(c["kg_h"]), **{f"kg_h_{n}": c["kg_h"][n - 1] for n in range(1, LEVELS + 1)},
            "kg_start": c["kg_start"],
            "revolutions": None if rev is None else round(rev, 1),
            "esp_counter": self.raw,
            "total_kg": round(c["burnt"], 3) if ok else None,
            "tank_kg": tank,
            "since_cleaning_kg": since_clean,
            "refill_kg": c["refill_kg"], "refill_time": c["refill_time"], "clean_time": c["clean_time"],
            "sensor": self.sensor, "reserve_kg": c["reserve_kg"], "reserve_correct": c["reserve_correct"],
            "low_time": c["low_time"], "suggested_factor": c["suggested_factor"],
        }


def _now() -> str:
    return datetime.now(UTC).isoformat()
