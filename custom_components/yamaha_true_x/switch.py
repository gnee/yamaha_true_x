"""Switch entities: clear voice and bass extension."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import YamahaTrueXConfigEntry
from .api import State, YamahaTrueXClient
from .coordinator import YamahaTrueXCoordinator
from .entity import YamahaTrueXEntity


@dataclass(frozen=True, kw_only=True)
class SoundOptionDescription(SwitchEntityDescription):
    """Describes one on/off sound option."""

    is_on: Callable[[State], bool]
    set_on: Callable[[YamahaTrueXClient, bool], Awaitable[None]]


OPTIONS = (
    SoundOptionDescription(
        key="clear_voice",
        translation_key="clear_voice",
        is_on=lambda state: state.clear_voice,
        set_on=lambda client, on: client.set_clear_voice(on),
    ),
    SoundOptionDescription(
        key="bass_extension",
        translation_key="bass_extension",
        is_on=lambda state: state.bass_extension,
        set_on=lambda client, on: client.set_bass_extension(on),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: YamahaTrueXConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities(
        SoundOption(entry.runtime_data, description) for description in OPTIONS
    )


class SoundOption(YamahaTrueXEntity, SwitchEntity):
    """An on/off sound option of the bar."""

    entity_description: SoundOptionDescription
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(
        self, coordinator: YamahaTrueXCoordinator, description: SoundOptionDescription
    ) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def is_on(self) -> bool:
        return self.entity_description.is_on(self.coordinator.data)

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._send(self.entity_description.set_on(self.coordinator.client, True))

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._send(self.entity_description.set_on(self.coordinator.client, False))
