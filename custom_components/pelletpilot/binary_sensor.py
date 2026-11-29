"""Binary sensors: connection, alarm, igniter, burn pot, pellet level (same rules as the ESP firmware)."""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import PelletPilotConfigEntry
from .entity import PelletPilotEntity

# key: (source, test, device class, diagnostic, icon) - the same rules as the mcz_maestro binary sensors
RULES = {
    "alarm": ("info.state", lambda v: 50 <= v <= 67, BinarySensorDeviceClass.PROBLEM, False, None),
    "igniter": ("info.igniter", lambda v: v != 0, None, True, "mdi:candle"),
    "brazier_dirty": ("info.brazier", lambda v: v != 0, BinarySensorDeviceClass.PROBLEM, False, None),
    "pellet_empty": ("info.pellet_sensor", lambda v: v == 11, BinarySensorDeviceClass.PROBLEM, False, None),
    "active_mode": ("info.active_mode", lambda v: v != 0, None, True, "mdi:weather-windy"),
    # From the app's pellet bookkeeping: tank below "warning" (or level sensor tripped) / below "minimum"
    "pellets_low": ("pellets.low", bool, BinarySensorDeviceClass.PROBLEM, False, "mdi:barrel-outline"),
    "pellets_refill": ("pellets.refill_now", bool, BinarySensorDeviceClass.PROBLEM, False, "mdi:barrel-outline"),
}


async def async_setup_entry(hass: HomeAssistant, entry: PelletPilotConfigEntry, add: AddEntitiesCallback) -> None:
    rt = entry.runtime_data
    add([Connected(rt, entry.entry_id)] + [Rule(rt, entry.entry_id, key, *spec) for key, spec in RULES.items()])


class Rule(PelletPilotEntity, BinarySensorEntity):
    def __init__(self, rt, entry_id: str, key: str, source: str, test, device_class, diagnostic, icon) -> None:
        super().__init__(rt, entry_id, key, None)
        self._attr_translation_key = key
        self._source, self._test = source, test
        self._attr_device_class = device_class
        if diagnostic:
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
        if icon:
            self._attr_icon = icon

    @property
    def is_on(self) -> bool | None:
        v = self.read(self._source)
        return None if v is None else self._test(v)


class Connected(PelletPilotEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_translation_key = "connected"

    def __init__(self, rt, entry_id: str) -> None:
        super().__init__(rt, entry_id, "connected", None)

    @property
    def available(self) -> bool:
        return True

    @property
    def is_on(self) -> bool:
        s = self.client.state or {}
        return self.client.available and bool(s.get("connected")) and bool(s.get("online"))

    @property
    def extra_state_attributes(self):
        s = self.client.state or {}
        return {"app": self.client.available, "esp": bool(s.get("connected")), "stove": bool(s.get("online")),
                "transport": s.get("transport"), "last_frame": s.get("last_frame")}
