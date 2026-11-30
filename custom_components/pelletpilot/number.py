"""Numbers: set points and power level."""

from __future__ import annotations

from homeassistant.components.number import NumberDeviceClass, NumberEntity, NumberMode
from homeassistant.const import UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from homeassistant.const import EntityCategory, UnitOfMass
from homeassistant.exceptions import HomeAssistantError

from . import PelletPilotConfigEntry
from .api import PelletPilotError
from .const import ENTITY_PAGES
from .entity import ControlEntity, PelletPilotEntity, controls


async def async_setup_entry(hass: HomeAssistant, entry: PelletPilotConfigEntry, add: AddEntitiesCallback) -> None:
    rt = entry.runtime_data
    lang = (hass.config.language or "en")[:2]
    entities: list[NumberEntity] = [Number(rt, entry.entry_id, lang, page, c) for page, c in controls(rt, ENTITY_PAGES, {"number"})]
    entities += [PelletLimit(rt, entry.entry_id, "pellets_warn_kg", "warn_kg"),
                 PelletLimit(rt, entry.entry_id, "pellets_min_kg", "min_kg")]
    # Consumption per power level and per start: tune the pellet bookkeeping from Home Assistant
    entities += [PelletFactor(rt, entry.entry_id, f"pellets_kg_h_{n}", f"kg_h_{n}", 20, "kg/h") for n in range(1, 6)]
    entities.append(PelletFactor(rt, entry.entry_id, "pellets_kg_start", "kg_start", 5, UnitOfMass.KILOGRAMS))
    add(entities)


class Number(ControlEntity, NumberEntity):
    _attr_mode = NumberMode.BOX

    def __init__(self, *args) -> None:
        super().__init__(*args)
        c = self.control
        self._attr_native_min_value = c["min"]
        self._attr_native_max_value = c["max"]
        self._attr_native_step = c.get("step", 1)
        if c.get("unit") == "°C" and not c.get("scale"):
            self._attr_device_class = NumberDeviceClass.TEMPERATURE
            self._attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
        else:
            self._attr_native_unit_of_measurement = c.get("unit") or None

    @property
    def native_value(self):
        value = self.read(self.control["source"])
        scale = self.control.get("scale", 1)  # e.g. cells in half degrees
        return value / scale if isinstance(value, (int, float)) and scale != 1 else value

    async def async_set_native_value(self, value: float) -> None:
        await self.write(self.page, self.control["id"], value)


class PelletLimit(PelletPilotEntity, NumberEntity):
    """Warning limits of the pellet tank, stored in the app (the same values as in its web UI)."""

    _attr_mode = NumberMode.BOX
    _attr_native_min_value = 0
    _attr_native_max_value = 200
    _attr_native_step = 0.5
    _attr_native_unit_of_measurement = UnitOfMass.KILOGRAMS
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:barrel-outline"

    def __init__(self, rt, entry_id: str, key: str, field: str) -> None:
        super().__init__(rt, entry_id, key, None)
        self._attr_translation_key = key
        self._field = field

    @property
    def native_value(self):
        return self.read(f"pellets.{self._field}")

    async def async_set_native_value(self, value: float) -> None:
        try:
            await self.client.request("pellets", {"action": "configure", self._field: value})
        except PelletPilotError as err:
            raise HomeAssistantError(f"PelletPilot: {err}") from err


class PelletFactor(PelletLimit):
    """Consumption value of the pellet bookkeeping (kg/h at a power level, kg per start)."""

    _attr_native_step = 0.01
    _attr_icon = "mdi:scale-balance"

    def __init__(self, rt, entry_id: str, key: str, field: str, maximum: float, unit: str) -> None:
        super().__init__(rt, entry_id, key, field)
        self._attr_native_max_value = maximum
        self._attr_native_unit_of_measurement = unit
