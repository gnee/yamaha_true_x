"""Media player entity: power, volume, input and sound program."""

from __future__ import annotations

from homeassistant.components.media_player import (
    MediaPlayerDeviceClass,
    MediaPlayerEntity,
    MediaPlayerEntityFeature,
    MediaPlayerState,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import YamahaTrueXConfigEntry
from .const import SOUND_PATHS, SOUND_PROGRAMS
from .entity import YamahaTrueXEntity

_REPORTED_TO_PROGRAM = {
    reported.lower(): program for program, reported in SOUND_PROGRAMS.items()
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: YamahaTrueXConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities([YamahaTrueXMediaPlayer(entry.runtime_data)])


class YamahaTrueXMediaPlayer(YamahaTrueXEntity, MediaPlayerEntity):
    """The sound bar itself."""

    _attr_name = None
    _attr_device_class = MediaPlayerDeviceClass.SPEAKER
    _attr_supported_features = (
        MediaPlayerEntityFeature.TURN_ON
        | MediaPlayerEntityFeature.TURN_OFF
        | MediaPlayerEntityFeature.VOLUME_SET
        | MediaPlayerEntityFeature.VOLUME_STEP
        | MediaPlayerEntityFeature.VOLUME_MUTE
        | MediaPlayerEntityFeature.SELECT_SOURCE
        | MediaPlayerEntityFeature.SELECT_SOUND_MODE
    )
    _attr_source_list = SOUND_PATHS
    _attr_sound_mode_list = list(SOUND_PROGRAMS.values())
    _attr_volume_step = 0.02

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, None)

    @property
    def state(self) -> MediaPlayerState:
        return (
            MediaPlayerState.ON if self.coordinator.data.power else MediaPlayerState.OFF
        )

    @property
    def volume_level(self) -> float | None:
        volume = self.coordinator.data.volume
        return None if volume is None else volume / 100

    @property
    def is_volume_muted(self) -> bool | None:
        return self.coordinator.data.muted

    @property
    def source(self) -> str:
        return self.coordinator.data.sound_path

    @property
    def sound_mode(self) -> str:
        return self.coordinator.data.sound_program

    async def async_turn_on(self) -> None:
        await self._send(self.coordinator.client.set_power(True))

    async def async_turn_off(self) -> None:
        await self._send(self.coordinator.client.set_power(False))

    async def async_set_volume_level(self, volume: float) -> None:
        await self._send(self.coordinator.client.set_volume(round(volume * 100)))

    async def async_mute_volume(self, mute: bool) -> None:
        await self._send(self.coordinator.client.set_mute(mute))

    async def async_select_source(self, source: str) -> None:
        await self._send(self.coordinator.client.set_sound_path(source))

    async def async_select_sound_mode(self, sound_mode: str) -> None:
        program = _REPORTED_TO_PROGRAM.get(sound_mode.lower(), sound_mode.upper())
        await self._send(self.coordinator.client.set_sound_program(program))
