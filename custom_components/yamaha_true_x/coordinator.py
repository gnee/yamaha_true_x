"""Polling coordinator for the sound bar."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.debounce import Debouncer
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import DeviceInfo, State, YamahaTrueXClient, YamahaTrueXError
from .const import COMMAND_SETTLE_SECONDS, DOMAIN, SCAN_INTERVAL

_LOGGER = logging.getLogger(__name__)


class YamahaTrueXCoordinator(DataUpdateCoordinator[State]):
    """Fetches the sound bar state at a fixed interval."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        client: YamahaTrueXClient,
        device: DeviceInfo,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=SCAN_INTERVAL,
            # The bar reports a new setting about a second after accepting it.
            request_refresh_debouncer=Debouncer(
                hass, _LOGGER, cooldown=COMMAND_SETTLE_SECONDS, immediate=False
            ),
        )
        self.client = client
        self.device = device

    async def _async_update_data(self) -> State:
        try:
            return await self.client.get_state()
        except YamahaTrueXError as err:
            raise UpdateFailed(str(err)) from err
