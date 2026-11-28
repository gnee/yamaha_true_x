"""Tests for the reply parsing and the request format."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from custom_components.yamaha_true_x.api import (
    YamahaTrueXClient,
    YamahaTrueXError,
    parse_state,
)

# Replies captured from an SR-X40A, firmware 1.8.010000.
SOUND = {
    "status": "ok",
    "soundSetting": {
        "soundProgram": "Movie",
        "soundPath": "TV",
        "powerSaving": False,
        "clearVoice": False,
        "bassExtension": False,
        "nightMode": False,
    },
}
ALLPLAY = {
    "status": "ok",
    "allplaySetting": {
        "surroundInfo": {
            "surroundL": {"paired": True, "connected": True, "model_name": "WS-X1A", "volume": 5},
            "surroundR": {"paired": True, "connected": False, "model_name": "WS-X1A", "volume": 5},
            "subwoofer": {"paired": True, "connected": True, "model_name": "SW-X100A", "volume": 4},
        },
        "subwooferVolume": "4",
    },
}


def test_parse_state() -> None:
    state = parse_state(SOUND, ALLPLAY, 38, False)
    assert state.power is False
    assert state.sound_program == "Movie"
    assert state.sound_path == "TV"
    assert state.subwoofer.volume == 4
    assert state.surround_left.volume == 5
    assert state.surround_right.connected is False
    assert state.surround_right.volume is None
    assert state.volume == 38


def test_parse_state_without_speakers() -> None:
    state = parse_state(SOUND, {"status": "ok"}, None, None)
    assert state.subwoofer.connected is False
    assert state.volume is None


def test_parse_state_rejects_unknown_reply() -> None:
    with pytest.raises(YamahaTrueXError):
        parse_state({"status": "ok"}, ALLPLAY, None, None)


class _Response:
    def __init__(self, text: str) -> None:
        self._text = text

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    def raise_for_status(self) -> None:
        pass

    async def text(self) -> str:
        return self._text


async def test_request_keeps_json_payload_unencoded() -> None:
    session = MagicMock()
    session.get.return_value = _Response('{"status": "ok"}')
    client = YamahaTrueXClient(session, MagicMock(), "192.0.2.1")

    await client.set_subwoofer_volume(-3)

    url = session.get.call_args.args[0]
    assert str(url) == (
        "https://192.0.2.1/lp.asp?dst=linkplay.adk&iface=linkplay.adk"
        "&obj=/qti/iotsys/allplay&method=setSubwooferVolume"
        '&payload={"subwooferVolume":"-3"}'
    )


async def test_refused_method_raises() -> None:
    session = MagicMock()
    session.get.return_value = _Response(
        '{"ret":"failed", "reason":"method unreachable"}'
    )
    client = YamahaTrueXClient(session, MagicMock(), "192.0.2.1")
    with pytest.raises(YamahaTrueXError):
        await client.set_power(True)
