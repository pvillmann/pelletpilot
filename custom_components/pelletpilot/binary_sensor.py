"""Connection status of the app to the ESP and the stove."""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import PelletPilotConfigEntry
from .entity import PelletPilotEntity


async def async_setup_entry(hass: HomeAssistant, entry: PelletPilotConfigEntry, add: AddEntitiesCallback) -> None:
    add([Connected(entry.runtime_data, entry.entry_id)])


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
