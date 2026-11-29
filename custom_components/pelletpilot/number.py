"""Numbers: set points and power level."""

from __future__ import annotations

from homeassistant.components.number import NumberDeviceClass, NumberEntity, NumberMode
from homeassistant.const import UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import PelletPilotConfigEntry
from .const import ENTITY_PAGES
from .entity import ControlEntity, controls


async def async_setup_entry(hass: HomeAssistant, entry: PelletPilotConfigEntry, add: AddEntitiesCallback) -> None:
    rt = entry.runtime_data
    lang = (hass.config.language or "en")[:2]
    add(Number(rt, entry.entry_id, lang, page, c) for page, c in controls(rt, ENTITY_PAGES, {"number"}))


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
