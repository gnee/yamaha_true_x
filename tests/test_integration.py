"""Tests for the config flow and the entities, with a fake sound bar."""

from __future__ import annotations

from datetime import timedelta

from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from custom_components.yamaha_true_x.api import YamahaTrueXError
from custom_components.yamaha_true_x.const import DOMAIN
from homeassistant.config_entries import SOURCE_USER
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.util import dt as dt_util

from .conftest import DEVICE

PLAYER = "media_player.yamaha_sr_x40a_000000"


async def _setup(hass: HomeAssistant) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN, data={CONF_HOST: "192.0.2.1"}, unique_id=DEVICE.uuid
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_user_flow(hass: HomeAssistant, client) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: "192.0.2.1"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == DEVICE.name
    assert result["data"] == {CONF_HOST: "192.0.2.1"}


async def test_user_flow_cannot_connect(hass: HomeAssistant, client) -> None:
    client.get_device_info.side_effect = YamahaTrueXError("no answer")
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: "192.0.2.1"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}


async def test_media_player(hass: HomeAssistant, client) -> None:
    await _setup(hass)
    state = hass.states.get(PLAYER)
    assert state.state == "on"
    assert state.attributes["volume_level"] == 0.38
    assert state.attributes["source"] == "TV"
    assert state.attributes["sound_mode"] == "Movie"

    await hass.services.async_call(
        "media_player", "select_sound_mode",
        {"entity_id": PLAYER, "sound_mode": "AllMode"}, blocking=True,
    )
    client.set_sound_program.assert_awaited_once_with("ALLMODE")

    await hass.services.async_call(
        "media_player", "volume_set",
        {"entity_id": PLAYER, "volume_level": 0.2}, blocking=True,
    )
    client.set_volume.assert_awaited_once_with(20)

    client.set_state(power=False)
    await hass.services.async_call(
        "media_player", "turn_off", {"entity_id": PLAYER}, blocking=True
    )
    client.set_power.assert_awaited_once_with(False)
    # The state is read back once the bar has had time to apply the command.
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=3))
    await hass.async_block_till_done()
    assert hass.states.get(PLAYER).state == "off"


async def test_speaker_levels(hass: HomeAssistant, client) -> None:
    await _setup(hass)
    subwoofer = "number.yamaha_sr_x40a_000000_subwoofer_volume"
    assert hass.states.get(subwoofer).state == "4"
    # The right speaker is not connected in the fixture.
    assert (
        hass.states.get("number.yamaha_sr_x40a_000000_surround_right_volume").state
        == "unavailable"
    )

    await hass.services.async_call(
        "number", "set_value", {"entity_id": subwoofer, "value": -2}, blocking=True
    )
    client.set_subwoofer_volume.assert_awaited_once_with(-2)


async def test_sound_options(hass: HomeAssistant, client) -> None:
    await _setup(hass)
    entity = "switch.yamaha_sr_x40a_000000_clear_voice"
    assert hass.states.get(entity).state == "off"
    await hass.services.async_call(
        "switch", "turn_on", {"entity_id": entity}, blocking=True
    )
    client.set_clear_voice.assert_awaited_once_with(True)
