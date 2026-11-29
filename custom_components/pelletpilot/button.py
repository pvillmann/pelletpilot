"""Buttons, e.g. burn pot cleaning."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import PelletPilotConfigEntry
from .const import ENTITY_PAGES
from .entity import ControlEntity, controls


async def async_setup_entry(hass: HomeAssistant, entry: PelletPilotConfigEntry, add: AddEntitiesCallback) -> None:
    rt = entry.runtime_data
    lang = (hass.config.language or "en")[:2]
    # Only harmless buttons: danger buttons (factory reset & co.) stay in the app behind the PIN
    add(Button(rt, entry.entry_id, lang, page, c) for page, c in controls(rt, ENTITY_PAGES, {"button"}) if not c.get("danger"))


class Button(ControlEntity, ButtonEntity):
    async def async_press(self) -> None:
        await self.write(self.page, self.control["id"], None)
