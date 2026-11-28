"""Config flow for the sound bar."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_HOST
from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo

from . import async_create_client
from .api import DeviceInfo, YamahaTrueXError
from .const import DOMAIN


class YamahaTrueXConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add a sound bar by address or from discovery."""

    VERSION = 1

    def __init__(self) -> None:
        self._host: str = ""
        self._device: DeviceInfo | None = None

    async def _async_probe(self, host: str) -> DeviceInfo:
        client = await async_create_client(self.hass, host)
        device = await client.get_device_info()
        # Older Yamaha bars share the discovery name but not this API.
        await client.get_state()
        return device

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            try:
                device = await self._async_probe(host)
            except YamahaTrueXError:
                errors["base"] = "cannot_connect"
            else:
                await self.async_set_unique_id(device.uuid)
                self._abort_if_unique_id_configured(updates={CONF_HOST: host})
                return self.async_create_entry(
                    title=device.name, data={CONF_HOST: host}
                )
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_HOST): str}),
            errors=errors,
        )

    async def async_step_zeroconf(
        self, discovery_info: ZeroconfServiceInfo
    ) -> ConfigFlowResult:
        self._host = discovery_info.host
        try:
            self._device = await self._async_probe(self._host)
        except YamahaTrueXError:
            return self.async_abort(reason="cannot_connect")
        await self.async_set_unique_id(self._device.uuid)
        self._abort_if_unique_id_configured(updates={CONF_HOST: self._host})
        self.context["title_placeholders"] = {"name": self._device.name}
        return await self.async_step_confirm()

    async def async_step_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        assert self._device is not None
        if user_input is not None:
            return self.async_create_entry(
                title=self._device.name, data={CONF_HOST: self._host}
            )
        return self.async_show_form(
            step_id="confirm",
            description_placeholders={"name": self._device.name},
        )
