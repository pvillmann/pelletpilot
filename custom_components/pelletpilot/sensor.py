"""Sensors: temperatures, state, pellets, operating data and the ESP's own values."""

from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import EntityCategory, UnitOfTemperature, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import PelletPilotConfigEntry
from .const import ENTITY_PAGES, PROBE_VALUES, VALUES
from .entity import ControlEntity, PelletPilotEntity, controls, label, resolve

BRAZIER = {0: "clean", 100: "closing", 101: "opening"}
DEVICE_CLASS = {"°C": SensorDeviceClass.TEMPERATURE, "kg": SensorDeviceClass.WEIGHT, "h": SensorDeviceClass.DURATION,
                "s": SensorDeviceClass.DURATION, "min": SensorDeviceClass.DURATION, "dBm": SensorDeviceClass.SIGNAL_STRENGTH}
UNIT = {"°C": UnitOfTemperature.CELSIUS, "h": UnitOfTime.HOURS, "s": UnitOfTime.SECONDS, "min": UnitOfTime.MINUTES}


async def async_setup_entry(hass: HomeAssistant, entry: PelletPilotConfigEntry, add: AddEntitiesCallback) -> None:
    rt = entry.runtime_data
    state = rt.client.state
    lang = (hass.config.language or "en")[:2]
    own_sources = {s for v in VALUES.values() for s in (v[0] if isinstance(v[0], tuple) else (v[0],))}
    entities: list[SensorEntity] = [StateSensor(rt, entry.entry_id, lang), BrazierSensor(rt, entry.entry_id),
                                    ValveSensor(rt, entry.entry_id), LastAlarmSensor(rt, entry.entry_id, lang)]
    entities += [(MapSensor if c.get("map") else ValueSensor)(rt, entry.entry_id, lang, page, c)
                 for page, c in controls(rt, ENTITY_PAGES, {"value"}) if c.get("source") not in own_sources]
    # Pellet and ESP values appear as soon as the ESP delivers them; everything else only if the stove has it
    def wanted(key: str, spec: tuple) -> bool:
        if key.startswith("wifi_probe_"):  # a paired probe, even if it has no connection right now
            return bool(resolve(state, f"info.wifi_probes_fitted.{int(key[-1]) - 1}"))
        return resolve(state, spec[0]) is not None or key.startswith(("pellets_", "auger_revolutions"))

    entities += [InfoSensor(rt, entry.entry_id, key, *spec) for key, spec in VALUES.items() if wanted(key, spec)]
    entities += [ProbeSensor(rt, entry.entry_id, key, tkey) for key, tkey in PROBE_VALUES.items()
                 if resolve(state, f"info.{key}") is not None]
    add(entities)


def _apply_unit(entity: SensorEntity, unit: str | None) -> None:
    if unit:
        entity._attr_native_unit_of_measurement = UNIT.get(unit, unit)
        if unit in DEVICE_CLASS:
            entity._attr_device_class = DEVICE_CLASS[unit]


def _no_config_category(entity: SensorEntity) -> None:
    """Sensors may not be in the config category: values of settings pages become diagnostic."""
    if getattr(entity, "_attr_entity_category", None) == EntityCategory.CONFIG:
        entity._attr_entity_category = EntityCategory.DIAGNOSTIC


class ValueSensor(ControlEntity, SensorEntity):
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, *args) -> None:
        super().__init__(*args)
        _apply_unit(self, self.control.get("unit"))
        _no_config_category(self)

    @property
    def native_value(self):
        return self.read(self.control["source"])


class MapSensor(ControlEntity, SensorEntity):
    """A value shown as text (e.g. the pellet level sensor: off / OK / running low)."""

    def __init__(self, rt, entry_id, lang, page, control) -> None:
        super().__init__(rt, entry_id, lang, page, control)
        self._lang = lang
        _no_config_category(self)

    @property
    def native_value(self):
        v = self.read(self.control["source"])
        return None if v is None else label(self.control["map"].get(v, v), self._lang)


class InfoSensor(PelletPilotEntity, SensorEntity):
    """A value from the app's data, defined in const.VALUES."""

    def __init__(self, rt, entry_id: str, key: str, source, unit, icon, state_class, diagnostic) -> None:
        super().__init__(rt, entry_id, key, None)
        self._attr_translation_key = key
        self._source = source
        _apply_unit(self, unit)
        if icon:
            self._attr_icon = icon
        if state_class:
            self._attr_state_class = SensorStateClass(state_class)
        if diagnostic:
            self._attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def native_value(self):
        return self.read(self._source)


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


class ValveSensor(PelletPilotEntity, SensorEntity):
    """3-way valve: heating or domestic hot water (same as the ESP's text sensor)."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["heating", "hot_water"]
    _attr_translation_key = "valve_3way"
    _attr_icon = "mdi:valve"

    def __init__(self, rt, entry_id: str) -> None:
        super().__init__(rt, entry_id, "valve_3way", None)

    @property
    def native_value(self):
        v = self.read("info.valve_3way")
        return None if v is None else ("hot_water" if v == 1 else "heating")


class LastAlarmSensor(PelletPilotEntity, SensorEntity):
    _attr_translation_key = "last_alarm"
    _attr_icon = "mdi:alert-circle-outline"

    def __init__(self, rt, entry_id: str, lang: str) -> None:
        super().__init__(rt, entry_id, "last_alarm", None)
        self._lang = lang

    @property
    def native_value(self):
        alarms = ((self.client.state or {}).get("data") or {}).get("alarms") or []
        if not alarms:
            return None
        text = (self.client.catalog or {}).get("states", {}).get(str(alarms[0]["code"]))
        return label(text, self._lang) if text else f"Code {alarms[0]['code']}"

    @property
    def extra_state_attributes(self):
        alarms = ((self.client.state or {}).get("data") or {}).get("alarms") or []
        return {"time": alarms[0]["time"], "code": alarms[0]["code"]} if alarms else {}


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
