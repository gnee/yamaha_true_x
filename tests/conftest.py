"""Shared fixtures: a fake sound bar client."""

from __future__ import annotations

from dataclasses import replace
from unittest.mock import AsyncMock, patch

import pytest

from custom_components.yamaha_true_x.api import DeviceInfo, Speaker, State

DEVICE = DeviceInfo(
    name="Yamaha SR-X40A 000000",
    model="SR-X40A",
    firmware="1.8.010000",
    mac="AA:BB:CC:DD:EE:FF",
    uuid="UUID0001",
)

STATE = State(
    power=True,
    sound_program="Movie",
    sound_path="TV",
    clear_voice=False,
    bass_extension=False,
    subwoofer=Speaker(connected=True, model="SW-X100A", volume=4),
    surround_left=Speaker(connected=True, model="WS-X1A", volume=5),
    surround_right=Speaker(connected=False, model=None, volume=None),
    volume=38,
    muted=False,
)


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Let Home Assistant load the integration from custom_components."""


@pytest.fixture
def client():
    """Patch client creation and return the fake client."""
    fake = AsyncMock()
    fake.get_device_info.return_value = DEVICE
    fake.get_state.return_value = STATE
    fake.state = STATE

    def set_state(**changes):
        fake.get_state.return_value = replace(fake.get_state.return_value, **changes)

    fake.set_state = set_state
    with patch(
        "custom_components.yamaha_true_x.async_create_client", return_value=fake
    ), patch(
        "custom_components.yamaha_true_x.config_flow.async_create_client",
        return_value=fake,
    ):
        yield fake
