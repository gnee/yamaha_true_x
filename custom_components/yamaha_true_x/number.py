"""Number entities: subwoofer and surround speaker levels."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from homeassistant.components.number import NumberEntity, NumberEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import YamahaTrueXConfigEntry
from .api import Speaker, State, YamahaTrueXClient
from .const import SPEAKER_VOLUME_MAX, SPEAKER_VOLUME_MIN
from .coordinator import YamahaTrueXCoordinator
from .entity import YamahaTrueXEntity


@dataclass(frozen=True, kw_only=True)
class SpeakerDescription(NumberEntityDescription):
    """Describes one wireless speaker level."""

    speaker: Callable[[State], Speaker]
    set_volume: Callable[[YamahaTrueXClient, int], Awaitable[None]]


SPEAKERS = (
    SpeakerDescription(
        key="subwoofer_volume",
        translation_key="subwoofer_volume",
        speaker=lambda state: state.subwoofer,
        set_volume=lambda client, volume: client.set_subwoofer_volume(volume),
    ),
    SpeakerDescription(
        key="surround_left_volume",
        translation_key="surround_left_volume",
        speaker=lambda state: state.surround_left,
        set_volume=lambda client, volume: client.set_surround_left_volume(volume),
    ),
    SpeakerDescription(
        key="surround_right_volume",
        translation_key="surround_right_volume",
        speaker=lambda state: state.surround_right,
        set_volume=lambda client, volume: client.set_surround_right_volume(volume),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: YamahaTrueXConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities(
        SpeakerVolume(entry.runtime_data, description) for description in SPEAKERS
    )


class SpeakerVolume(YamahaTrueXEntity, NumberEntity):
    """Level of one wireless speaker, from -10 to +10."""

    entity_description: SpeakerDescription
    _attr_entity_category = EntityCategory.CONFIG
    _attr_native_min_value = SPEAKER_VOLUME_MIN
    _attr_native_max_value = SPEAKER_VOLUME_MAX
    _attr_native_step = 1

    def __init__(
        self, coordinator: YamahaTrueXCoordinator, description: SpeakerDescription
    ) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def _speaker(self) -> Speaker:
        return self.entity_description.speaker(self.coordinator.data)

    @property
    def available(self) -> bool:
        # The bar ignores level changes while it is in standby.
        return (
            super().available
            and self.coordinator.data.power
            and self._speaker.connected
        )

    @property
    def native_value(self) -> int | None:
        return self._speaker.volume

    async def async_set_native_value(self, value: float) -> None:
        await self._send(
            self.entity_description.set_volume(self.coordinator.client, round(value))
        )
