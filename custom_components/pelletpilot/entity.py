"""Base entity: one device per app, values come from the live state the app pushes."""

from __future__ import annotations

from typing import Any

from homeassistant.const import EntityCategory
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity import Entity

from . import RuntimeData
from .api import PelletPilotError
from .const import DOMAIN, SETTING_PAGES


def label(text: Any, language: str) -> str:
    if isinstance(text, dict):
        return text.get(language) or text.get("en") or next(iter(text.values()), "")
    return str(text or "")


def resolve(state: dict | None, source: str | tuple | None) -> Any:
    if isinstance(source, tuple):  # alternatives: first one that has a value
        for alternative in source:
            value = resolve(state, alternative)
            if value is not None:
                return value
        return None
    if not state or not source:
        return None
    value: Any = state.get("data")
    for part in source.split("."):
        if isinstance(value, dict):
            value = value.get(part)
        elif isinstance(value, list) and part.isdigit() and int(part) < len(value):
            value = value[int(part)]
        else:
            return None
    return value


def controls(runtime: RuntimeData, pages: tuple[str, ...], types: set[str]):
    """Controls of the given types that the stove actually reports, without danger buttons."""
    catalog = runtime.client.catalog or {}
    for page in pages:
        for control in catalog.get("pages", {}).get(page, {}).get("controls", []):
            if control["type"] not in types or control.get("danger"):
                continue
            if control.get("available") and not resolve(runtime.client.state, control["available"]):
                continue
            if control.get("source") and resolve(runtime.client.state, control["source"]) is None:
                continue
            yield page, control


class PelletPilotEntity(Entity):
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, runtime: RuntimeData, entry_id: str, key: str, name: str | None) -> None:
        self.runtime = runtime
        self._attr_unique_id = f"{entry_id}_{key}"
        if name is not None:  # otherwise the name comes from the translation_key
            self._attr_name = name
        state = runtime.client.state or {}
        info = (state.get("data") or {}).get("info") or {}
        device = state.get("device") or {}
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry_id)},
            name="Pelletofen",
            manufacturer="MCZ",
            model="Maestro",
            sw_version=info.get("firmware"),
            hw_version=device.get("esphome"),
        )

    @property
    def client(self):
        return self.runtime.client

    @property
    def available(self) -> bool:
        state = self.client.state or {}
        return self.client.available and bool(state.get("connected")) and bool(state.get("online"))

    def read(self, source: str | None) -> Any:
        return resolve(self.client.state, source)

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(async_dispatcher_connect(self.hass, self.runtime.signal, self._update))

    @callback
    def _update(self) -> None:
        self.async_write_ha_state()

    async def write(self, page: str, control: str, value: Any) -> None:
        try:
            await self.client.write(page, control, value)
        except PelletPilotError as err:
            raise HomeAssistantError(f"PelletPilot: {err}") from err


class ControlEntity(PelletPilotEntity):
    """An entity for one control of the app catalog."""

    @property
    def available(self) -> bool:
        # "enabled_if": the control only works in a certain state (e.g. power level only in manual regulation)
        if self.control.get("enabled_if") and self.read(self.control["enabled_if"]) is False:
            return False
        return super().available

    def __init__(self, runtime: RuntimeData, entry_id: str, language: str, page: str, control: dict) -> None:
        name = control.get("entity_label") or control.get("label")  # entity_label: unambiguous without the page
        super().__init__(runtime, entry_id, f"{page}_{control['id']}", label(name, language))
        self.page = page
        self.control = control
        if control.get("icon"):
            self._attr_icon = control["icon"]
        if page in SETTING_PAGES:
            self._attr_entity_category = EntityCategory.CONFIG
