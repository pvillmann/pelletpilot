"""PelletPilot: Home Assistant entities for the PelletPilot app (MCZ Maestro pellet stoves)."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT, CONF_TOKEN, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.dispatcher import async_dispatcher_send

from .api import PelletPilotAuthError, PelletPilotClient, PelletPilotError
from .const import DOMAIN

PLATFORMS = [Platform.BINARY_SENSOR, Platform.BUTTON, Platform.NUMBER, Platform.SELECT, Platform.SENSOR, Platform.SWITCH]


@dataclass
class RuntimeData:
    client: PelletPilotClient
    signal: str


type PelletPilotConfigEntry = ConfigEntry[RuntimeData]


async def async_setup_entry(hass: HomeAssistant, entry: PelletPilotConfigEntry) -> bool:
    client = PelletPilotClient(async_get_clientsession(hass), entry.data[CONF_HOST], entry.data[CONF_PORT], entry.data[CONF_TOKEN])
    try:
        await client.load()
    except PelletPilotAuthError as err:
        raise ConfigEntryAuthFailed("API token rejected") from err
    except PelletPilotError as err:
        raise ConfigEntryNotReady(str(err)) from err
    signal = f"{DOMAIN}_{entry.entry_id}"
    entry.runtime_data = RuntimeData(client, signal)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    client.start(lambda: async_dispatcher_send(hass, signal))
    entry.async_on_unload(client.stop)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: PelletPilotConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
