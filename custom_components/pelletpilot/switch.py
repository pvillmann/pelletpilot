"""Switches: stove on/off and other on/off settings."""

from __future__ import annotations

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import PelletPilotConfigEntry
from .const import ENTITY_PAGES, RUNNING_STATES
from .entity import ControlEntity, controls


async def async_setup_entry(hass: HomeAssistant, entry: PelletPilotConfigEntry, add: AddEntitiesCallback) -> None:
    rt = entry.runtime_data
    lang = (hass.config.language or "en")[:2]
    add(Toggle(rt, entry.entry_id, lang, page, c) for page, c in controls(rt, ENTITY_PAGES, {"toggle"}))


class Toggle(ControlEntity, SwitchEntity):
    @property
    def is_on(self) -> bool | None:
        v = self.read(self.control["source"])
        if v is None:
            return None
        if self.control.get("on_states") == "on":
            return v in RUNNING_STATES
        return bool(v) and v != 255

    async def async_turn_on(self, **kwargs) -> None:
        await self.write(self.page, self.control["id"], True)

    async def async_turn_off(self, **kwargs) -> None:
        await self.write(self.page, self.control["id"], False)
