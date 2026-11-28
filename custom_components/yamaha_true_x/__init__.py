"""Yamaha True X sound bar integration."""

from __future__ import annotations

from linkplay.utils import async_create_unverified_context

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import YamahaTrueXClient, YamahaTrueXError
from .coordinator import YamahaTrueXCoordinator

PLATFORMS = [Platform.MEDIA_PLAYER, Platform.NUMBER, Platform.SWITCH]

type YamahaTrueXConfigEntry = ConfigEntry[YamahaTrueXCoordinator]


async def async_create_client(hass: HomeAssistant, host: str) -> YamahaTrueXClient:
    """Create a client using the LinkPlay client certificate."""
    ssl_context = await async_create_unverified_context()
    return YamahaTrueXClient(async_get_clientsession(hass), ssl_context, host)


async def async_setup_entry(
    hass: HomeAssistant, entry: YamahaTrueXConfigEntry
) -> bool:
    """Set up a sound bar from a config entry."""
    client = await async_create_client(hass, entry.data[CONF_HOST])
    try:
        device = await client.get_device_info()
    except YamahaTrueXError as err:
        raise ConfigEntryNotReady(str(err)) from err

    coordinator = YamahaTrueXCoordinator(hass, entry, client, device)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(
    hass: HomeAssistant, entry: YamahaTrueXConfigEntry
) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
