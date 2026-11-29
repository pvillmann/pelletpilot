"""Sensors: temperatures, stove state, brazier and diagnostic values."""

from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import EntityCategory, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import PelletPilotConfigEntry
from .const import DIAGNOSTIC_VALUES, ENTITY_PAGES, PROBE_VALUES
from .entity import ControlEntity, PelletPilotEntity, controls, label

BRAZIER = {0: "clean", 100: "closing", 101: "opening"}


async def async_setup_entry(hass: HomeAssistant, entry: PelletPilotConfigEntry, add: AddEntitiesCallback) -> None:
    rt = entry.runtime_data
    lang = (hass.config.language or "en")[:2]
    entities: list[SensorEntity] = [StateSensor(rt, entry.entry_id, lang), BrazierSensor(rt, entry.entry_id)]
    entities += [ValueSensor(rt, entry.entry_id, lang, page, c) for page, c in controls(rt, ENTITY_PAGES, {"value"})]
    info = ((rt.client.state or {}).get("data") or {}).get("info") or {}
    entities += [DiagnosticSensor(rt, entry.entry_id, key, unit, icon) for key, (unit, icon) in DIAGNOSTIC_VALUES.items() if info.get(key) is not None]
    entities += [ProbeSensor(rt, entry.entry_id, key, tkey) for key, tkey in PROBE_VALUES.items() if info.get(key) is not None]
    add(entities)


class ValueSensor(ControlEntity, SensorEntity):
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, *args) -> None:
        super().__init__(*args)
        if self.control.get("unit") == "°C":
            self._attr_device_class = SensorDeviceClass.TEMPERATURE
            self._attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
        else:
            self._attr_native_unit_of_measurement = self.control.get("unit")

    @property
    def native_value(self):
        return self.read(self.control["source"])


class StateSensor(PelletPilotEntity, SensorEntity):
    _attr_icon = "mdi:fireplace"

    def __init__(self, rt, entry_id: str, lang: str) -> None:
        super().__init__(rt, entry_id, "state", "Status" if lang == "de" else "State")
        self._lang = lang

    @property
    def native_value(self):
        code = self.read("info.state")
        if code is None:
            return None
        text = (self.client.catalog or {}).get("states", {}).get(str(code))
        return label(text, self._lang) if text else f"Code {code}"

    @property
    def extra_state_attributes(self):
        return {"code": self.read("info.state")}


class BrazierSensor(PelletPilotEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["clean", "closing", "opening", "dirty"]
    _attr_translation_key = "brazier"
    _attr_icon = "mdi:fire-circle"

    def __init__(self, rt, entry_id: str) -> None:
        super().__init__(rt, entry_id, "brazier_state", None)

    @property
    def native_value(self):
        v = self.read("info.brazier")
        return None if v is None else BRAZIER.get(v, "dirty")


class DiagnosticSensor(PelletPilotEntity, SensorEntity):
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, rt, entry_id: str, key: str, unit: str | None, icon: str) -> None:
        super().__init__(rt, entry_id, key, None)
        self._attr_translation_key = key
        self._key = key
        self._attr_icon = icon
        if unit == "°C":
            self._attr_device_class = SensorDeviceClass.TEMPERATURE
            self._attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
        elif unit:
            self._attr_native_unit_of_measurement = unit
        if key in ("hours_total", "ignitions"):
            self._attr_state_class = SensorStateClass.TOTAL_INCREASING

    @property
    def native_value(self):
        return self.read(f"info.{self._key}")


class ProbeSensor(PelletPilotEntity, SensorEntity):
    """A temperature probe whose meaning depends on the installation (e.g. NTC3: tank or buffer middle)."""

    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, rt, entry_id: str, key: str, translation_key: str) -> None:
        super().__init__(rt, entry_id, key, None)
        self._attr_translation_key = translation_key
        self._key = key

    @property
    def native_value(self):
        return self.read(f"info.{self._key}")
