"""Pellet consumption from the auger revolutions the ESP counts.

The ESP sums up the auger revolutions itself (it keeps counting while the network is down). Its counter
can start again at 0 after a power cut; like a Home Assistant utility_meter we then carry on from the last
value. Everything else is bookkeeping:

    total revolutions = offset + ESP counter
    total kg          = total revolutions / revolutions per kg
    tank              = kg after the last refill - kg burnt since then
    since cleaning    = kg burnt since the last cleaning
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
import time

# Object ids of the counter on the ESP: PelletPilot firmware, and the German name used by early setups
COUNTER_IDS = ("auger_revolutions_total", "schnecke_umdrehungen_gesamt")
DEFAULTS = {"rev_per_kg": 15300.0, "offset": 0.0, "last_raw": None, "refill_kg": None, "refill_at": None,
            "refill_time": None, "clean_at": None, "clean_time": None}
SAVE_EVERY = 600  # seconds: the counter is persisted at most every 10 min (and on every reset/action)


class Pellets:
    def __init__(self, load: Callable[[], dict], save: Callable[[dict], None]) -> None:
        self._save = save
        self.cfg = {**DEFAULTS, **load()}
        self.raw: float | None = None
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
        for key in ("refill_kg", "refill_at", "clean_at"):
            if key in values:
                self.cfg[key] = None if values[key] is None else float(values[key])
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
        return {
            "available": total is not None,
            "revolutions": None if total is None else round(total, 1),
            "esp_counter": self.raw,
            "rev_per_kg": c["rev_per_kg"],
            "total_kg": None if total is None else round(self._kg(total), 3),
            "tank_kg": tank,
            "since_cleaning_kg": since_clean,
            "refill_kg": c["refill_kg"], "refill_time": c["refill_time"], "clean_time": c["clean_time"],
        }


def _now() -> str:
    return datetime.now(UTC).isoformat()
