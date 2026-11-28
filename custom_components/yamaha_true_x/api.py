"""Client for the local API of Yamaha True X sound bars (SR-X40A, SR-X50A).

These bars are LinkPlay based but do not answer the usual ``httpapi.asp``
commands. Settings go through ``lp.asp`` over HTTPS with the LinkPlay client
certificate; the main volume goes through UPnP RenderingControl on port 49152.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import re
import ssl
from typing import Any
from xml.sax.saxutils import escape

from aiohttp import ClientError, ClientSession, ClientTimeout
from yarl import URL

_TIMEOUT = ClientTimeout(total=12)
_UPNP_PORT = 49152
_RENDERING_CONTROL = "urn:schemas-upnp-org:service:RenderingControl:1"
_SOUND_SETTING = "dst=linkplay.adk&iface=linkplay.adk&obj=/qti/iotsys/soundSetting"
_ALLPLAY = "dst=linkplay.adk&iface=linkplay.adk&obj=/qti/iotsys/allplay"
_SYSTEM = "dst=linkplay.system&iface=linkplay.system"


class YamahaTrueXError(Exception):
    """The sound bar could not be reached or refused a request."""


@dataclass(frozen=True)
class DeviceInfo:
    """Identity of the sound bar."""

    name: str
    model: str
    firmware: str
    mac: str
    uuid: str


@dataclass(frozen=True)
class Speaker:
    """A wireless satellite speaker or subwoofer."""

    connected: bool
    model: str | None
    volume: int | None


@dataclass(frozen=True)
class State:
    """Snapshot of the sound bar."""

    power: bool
    sound_program: str
    sound_path: str
    clear_voice: bool
    bass_extension: bool
    subwoofer: Speaker
    surround_left: Speaker
    surround_right: Speaker
    volume: int | None
    muted: bool | None


def _speaker(raw: dict[str, Any] | None) -> Speaker:
    raw = raw or {}
    connected = bool(raw.get("connected"))
    volume = raw.get("volume")
    return Speaker(
        connected=connected,
        model=raw.get("model_name") or None,
        volume=int(volume) if connected and volume is not None else None,
    )


def parse_state(
    sound: dict[str, Any],
    allplay: dict[str, Any],
    volume: int | None,
    muted: bool | None,
) -> State:
    """Build a State from the getSoundSetting and getAllplaySetting replies."""
    try:
        setting = sound["soundSetting"]
        surround = allplay.get("allplaySetting", {}).get("surroundInfo", {})
        return State(
            # The app shows "powerSaving" as its power switch: true means on.
            power=bool(setting["powerSaving"]),
            sound_program=str(setting["soundProgram"]),
            sound_path=str(setting["soundPath"]),
            clear_voice=bool(setting.get("clearVoice")),
            bass_extension=bool(setting.get("bassExtension")),
            subwoofer=_speaker(surround.get("subwoofer")),
            surround_left=_speaker(surround.get("surroundL")),
            surround_right=_speaker(surround.get("surroundR")),
            volume=volume,
            muted=muted,
        )
    except (KeyError, TypeError, ValueError) as err:
        raise YamahaTrueXError(f"Unexpected reply from the sound bar: {err}") from err


class YamahaTrueXClient:
    """Talks to one sound bar."""

    def __init__(
        self, session: ClientSession, ssl_context: ssl.SSLContext, host: str
    ) -> None:
        self._session = session
        self._ssl = ssl_context
        self._host = host

    @property
    def host(self) -> str:
        return self._host

    async def _call(
        self, target: str, method: str, payload: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        query = f"{target}&method={method}"
        if payload is not None:
            # The bar expects the JSON as is; let yarl leave it untouched.
            query += "&payload=" + json.dumps(payload, separators=(",", ":"))
        url = URL(f"https://{self._host}/lp.asp?{query}", encoded=True)
        try:
            async with self._session.get(
                url, ssl=self._ssl, timeout=_TIMEOUT
            ) as response:
                response.raise_for_status()
                data = json.loads(await response.text())
        except (ClientError, TimeoutError, ValueError) as err:
            raise YamahaTrueXError(f"{method} failed: {err!r}") from err
        if not isinstance(data, dict) or data.get("ret") == "failed":
            raise YamahaTrueXError(f"{method} refused: {data}")
        return data

    async def _upnp(self, action: str, arguments: str) -> str:
        body = (
            '<?xml version="1.0"?>'
            '<s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/" '
            's:encodingStyle="http://schemas.xmlsoap.org/soap/encoding/"><s:Body>'
            f'<u:{action} xmlns:u="{_RENDERING_CONTROL}">'
            f"<InstanceID>0</InstanceID><Channel>Master</Channel>{arguments}"
            f"</u:{action}></s:Body></s:Envelope>"
        )
        url = f"http://{self._host}:{_UPNP_PORT}/upnp/control/rendercontrol1"
        headers = {
            "Content-Type": 'text/xml; charset="utf-8"',
            "SOAPACTION": f'"{_RENDERING_CONTROL}#{action}"',
        }
        try:
            async with self._session.post(
                url, data=body, headers=headers, timeout=_TIMEOUT
            ) as response:
                response.raise_for_status()
                return await response.text()
        except (ClientError, TimeoutError) as err:
            raise YamahaTrueXError(f"{action} failed: {err!r}") from err

    async def _upnp_value(self, action: str, tag: str) -> int | None:
        try:
            text = await self._upnp(action, "")
        except YamahaTrueXError:
            return None
        match = re.search(rf"<{tag}>\s*(-?\d+)\s*</{tag}>", text)
        return int(match.group(1)) if match else None

    async def get_device_info(self) -> DeviceInfo:
        data = await self._call(_SYSTEM, "getInfo", {"name": "none"})
        try:
            return DeviceInfo(
                name=data["name"],
                model=data.get("project_model", "True X Bar"),
                firmware=data.get("fw_version", ""),
                mac=data["mac"],
                uuid=data["uuid"],
            )
        except KeyError as err:
            raise YamahaTrueXError(f"Unexpected device info: {err}") from err

    async def get_state(self) -> State:
        sound = await self._call(_SOUND_SETTING, "getSoundSetting", {})
        allplay = await self._call(_ALLPLAY, "getAllplaySetting")
        volume = await self._upnp_value("GetVolume", "CurrentVolume")
        mute = await self._upnp_value("GetMute", "CurrentMute")
        return parse_state(sound, allplay, volume, None if mute is None else bool(mute))

    async def set_power(self, on: bool) -> None:
        await self._call(_SOUND_SETTING, "setPowerSaving", {"powerSaving": on})

    async def set_sound_program(self, program: str) -> None:
        await self._call(_SOUND_SETTING, "setSoundProgram", {"soundProgram": program})

    async def set_sound_path(self, path: str) -> None:
        await self._call(_SOUND_SETTING, "setSoundPath", {"soundPath": path})

    async def set_clear_voice(self, on: bool) -> None:
        await self._call(_SOUND_SETTING, "setClearVoice", {"clearVoice": on})

    async def set_bass_extension(self, on: bool) -> None:
        await self._call(_SOUND_SETTING, "setBassExtension", {"bassExtension": on})

    async def set_subwoofer_volume(self, volume: int) -> None:
        await self._call(
            _ALLPLAY, "setSubwooferVolume", {"subwooferVolume": str(volume)}
        )

    async def set_surround_left_volume(self, volume: int) -> None:
        await self._call(
            _ALLPLAY, "setSurroundLVolume", {"surroundLVolume": str(volume)}
        )

    async def set_surround_right_volume(self, volume: int) -> None:
        await self._call(
            _ALLPLAY, "setSurroundRVolume", {"surroundRVolume": str(volume)}
        )

    async def set_volume(self, volume: int) -> None:
        await self._upnp(
            "SetVolume", f"<DesiredVolume>{escape(str(volume))}</DesiredVolume>"
        )

    async def set_mute(self, muted: bool) -> None:
        await self._upnp("SetMute", f"<DesiredMute>{int(muted)}</DesiredMute>")
