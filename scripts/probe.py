"""Check a sound bar from the command line, without Home Assistant.

    python scripts/probe.py 192.168.1.20            # read only
    python scripts/probe.py 192.168.1.20 --exercise # also change settings, then restore them
"""

from __future__ import annotations

import argparse
import asyncio
import importlib.util
from pathlib import Path
import sys

from aiohttp import ClientSession
from linkplay.utils import async_create_unverified_context

# Load api.py on its own, so that Home Assistant does not have to be installed.
_API = Path(__file__).parents[1] / "custom_components" / "yamaha_true_x" / "api.py"
_spec = importlib.util.spec_from_file_location("yamaha_true_x_api", _API)
api = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = api
_spec.loader.exec_module(api)


async def _settled(client, check, label: str) -> None:
    for _ in range(10):
        await asyncio.sleep(1)
        state = await client.get_state()
        if check(state):
            print(f"  ok    {label}")
            return
    print(f"  FAILED {label}: {state}")


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("host")
    parser.add_argument("--exercise", action="store_true")
    args = parser.parse_args()

    async with ClientSession() as session:
        client = api.YamahaTrueXClient(
            session, await async_create_unverified_context(), args.host
        )
        print(await client.get_device_info())
        before = await client.get_state()
        print(before)
        if not args.exercise:
            return

        await client.set_power(True)
        await _settled(client, lambda s: s.power, "power on")
        await client.set_sound_program("STEREO")
        await _settled(client, lambda s: s.sound_program == "Stereo", "program Stereo")
        await client.set_sound_program(before.sound_program.upper())
        await _settled(
            client, lambda s: s.sound_program == before.sound_program, "program restored"
        )
        if before.subwoofer.connected:
            await client.set_subwoofer_volume(before.subwoofer.volume - 1)
            await _settled(
                client,
                lambda s: s.subwoofer.volume == before.subwoofer.volume - 1,
                "subwoofer level",
            )
            await client.set_subwoofer_volume(before.subwoofer.volume)
            await _settled(
                client,
                lambda s: s.subwoofer.volume == before.subwoofer.volume,
                "subwoofer restored",
            )
        if before.volume is not None:
            await client.set_volume(before.volume - 1)
            await _settled(client, lambda s: s.volume == before.volume - 1, "volume")
            await client.set_volume(before.volume)
            await _settled(client, lambda s: s.volume == before.volume, "volume restored")
        await client.set_mute(True)
        await _settled(client, lambda s: s.muted is True, "mute")
        await client.set_mute(bool(before.muted))
        await _settled(client, lambda s: s.muted == before.muted, "mute restored")
        await client.set_power(before.power)
        await _settled(client, lambda s: s.power == before.power, "power restored")
        print(await client.get_state())


asyncio.run(main())
