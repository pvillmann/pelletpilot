"""Selects: fans and regulation mode."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import PelletPilotConfigEntry
from .const import ENTITY_PAGES
from .entity import ControlEntity, controls, label


async def async_setup_entry(hass: HomeAssistant, entry: PelletPilotConfigEntry, add: AddEntitiesCallback) -> None:
    rt = entry.runtime_data
    lang = (hass.config.language or "en")[:2]
    add(Select(rt, entry.entry_id, lang, page, c) for page, c in controls(rt, ENTITY_PAGES, {"select"}))


class Select(ControlEntity, SelectEntity):
    def __init__(self, rt, entry_id, lang, page, control) -> None:
        super().__init__(rt, entry_id, lang, page, control)
        options = control["options"]
        if "fan" in control:  # only the speeds this fan allows (OFF/AUTO/min..max), as in the MCZ app
            fans = (((rt.client.state or {}).get("data") or {}).get("params") or {}).get("fans") or []
            fan = fans[control["fan"]] if control["fan"] < len(fans) else None
            if fan:
                lo, hi = fan.get("min") or 1, fan.get("max") or 5
                options = [o for o in options if (o["value"] == 0 and fan.get("off"))
                           or (o["value"] == 6 and fan.get("auto")) or lo <= o["value"] <= hi]
        self._by_value = {o["value"]: label(o["label"], lang) for o in options}
        self._by_label = {v: k for k, v in self._by_value.items()}
        self._attr_options = list(self._by_value.values())

    @property
    def current_option(self) -> str | None:
        v = self.read(self.control["source"])
        return None if v is None else self._by_value.get(int(v))

    async def async_select_option(self, option: str) -> None:
        await self.write(self.page, self.control["id"], self._by_label[option])
