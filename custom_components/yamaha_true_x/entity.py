"""Base entity for the sound bar."""

from __future__ import annotations

from collections.abc import Awaitable

from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import CONNECTION_NETWORK_MAC, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import YamahaTrueXError
from .const import DOMAIN, MANUFACTURER
from .coordinator import YamahaTrueXCoordinator


class YamahaTrueXEntity(CoordinatorEntity[YamahaTrueXCoordinator]):
    """Entity attached to the sound bar device."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: YamahaTrueXCoordinator, key: str | None) -> None:
        super().__init__(coordinator)
        device = coordinator.device
        self._attr_unique_id = device.uuid if key is None else f"{device.uuid}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, device.uuid)},
            connections={(CONNECTION_NETWORK_MAC, device.mac.lower())},
            manufacturer=MANUFACTURER,
            model=device.model,
            name=device.name,
            sw_version=device.firmware,
        )

    async def _send(self, command: Awaitable[None]) -> None:
        """Send a command, then read the state back."""
        try:
            await command
        except YamahaTrueXError as err:
            raise HomeAssistantError(str(err)) from err
        await self.coordinator.async_request_refresh()
