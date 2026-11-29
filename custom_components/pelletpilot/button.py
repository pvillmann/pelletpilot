"""Buttons from the app's pages (burn pot cleaning, set clock, reset alarm, ...) plus refresh and pellets."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import PelletPilotConfigEntry
from .api import PelletPilotError
from .const import ENTITY_PAGES
from .entity import ControlEntity, PelletPilotEntity, controls


async def async_setup_entry(hass: HomeAssistant, entry: PelletPilotConfigEntry, add: AddEntitiesCallback) -> None:
    rt = entry.runtime_data
    lang = (hass.config.language or "en")[:2]
    # Only harmless buttons: danger buttons (factory reset & co.) stay in the app behind the PIN
    entities: list[ButtonEntity] = [Button(rt, entry.entry_id, lang, page, c) for page, c in controls(rt, ENTITY_PAGES, {"button"})]
    entities += [ApiButton(rt, entry.entry_id, "refresh", "refresh", {"what": "all"}, "mdi:refresh"),
                 ApiButton(rt, entry.entry_id, "pellets_cleaned", "pellets", {"action": "cleaned"}, "mdi:broom")]
    add(entities)


class Button(ControlEntity, ButtonEntity):
    async def async_press(self) -> None:
        await self.write(self.page, self.control["id"], None)


class ApiButton(PelletPilotEntity, ButtonEntity):
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, rt, entry_id: str, key: str, path: str, body: dict, icon: str) -> None:
        super().__init__(rt, entry_id, key, None)
        self._attr_translation_key = key
        self._path, self._body = path, body
        self._attr_icon = icon

    async def async_press(self) -> None:
        try:
            await self.client.request(self._path, dict(self._body))
        except PelletPilotError as err:
            raise HomeAssistantError(f"PelletPilot: {err}") from err
