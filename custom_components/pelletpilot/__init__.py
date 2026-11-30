"""PelletPilot: Home Assistant entities for the PelletPilot app (MCZ Maestro pellet stoves)."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT, CONF_TOKEN, Platform
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady, HomeAssistantError
from homeassistant.helpers import config_validation as cv
import voluptuous as vol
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


CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
_NUMBER = vol.Coerce(float)


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Services for the pellet bookkeeping in the app (one stove: the first PelletPilot entry)."""

    def client() -> PelletPilotClient:
        entries = [e for e in hass.config_entries.async_entries(DOMAIN) if getattr(e, "runtime_data", None)]
        if not entries:
            raise HomeAssistantError("PelletPilot is not set up")
        return entries[0].runtime_data.client

    async def call(body: dict) -> None:
        try:
            await client().request("pellets", body)
        except PelletPilotError as err:
            raise HomeAssistantError(f"PelletPilot: {err}") from err

    async def refill(call_: ServiceCall) -> None:
        await call({"action": "refill", "kg": call_.data["kg"]})

    async def configure(call_: ServiceCall) -> None:
        await call({"action": "configure", **call_.data})

    hass.services.async_register(DOMAIN, "pellet_refill", refill, vol.Schema({vol.Required("kg"): _NUMBER}))
    hass.services.async_register(DOMAIN, "pellet_configure", configure, vol.Schema({
        **{vol.Optional(f"kg_h_{n}"): _NUMBER for n in range(1, 6)}, vol.Optional("kg_start"): _NUMBER,
        vol.Optional("tank_kg"): _NUMBER, vol.Optional("since_cleaning_kg"): _NUMBER,
        vol.Optional("burnt"): _NUMBER, vol.Optional("total"): _NUMBER,
        vol.Optional("reserve_kg"): _NUMBER, vol.Optional("reserve_correct"): cv.boolean,
        vol.Optional("apply_suggestion"): cv.boolean,
        vol.Optional("warn_kg"): _NUMBER, vol.Optional("min_kg"): _NUMBER,
    }))
    return True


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
