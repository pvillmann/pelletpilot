"""Start the PelletPilot server: python -m pelletpilot"""

import asyncio
import logging
import os
import socket
from pathlib import Path

import aiohttp
from aiohttp import web

from . import __version__
from .catalog import catalog
from .config import Config
from .engine import Engine
from .server import build_app
from .store import Store


async def announce(store: Store, port: int, log: logging.Logger) -> None:
    """As a Home Assistant app: tell the PelletPilot integration where to find us (Supervisor discovery)."""
    token = os.environ.get("SUPERVISOR_TOKEN")
    if not token:
        return
    body = {"service": "pelletpilot", "config": {"host": socket.gethostname(), "port": port, "token": store.token}}
    try:
        async with aiohttp.ClientSession() as session, session.post(
            "http://supervisor/discovery", json=body, headers={"Authorization": f"Bearer {token}"},
            timeout=aiohttp.ClientTimeout(total=10),
        ) as res:
            if res.status >= 400:
                log.warning("Discovery not accepted by the Supervisor: %s %s", res.status, await res.text())
            else:
                log.info("Announced to Home Assistant (integration PelletPilot)")
    except aiohttp.ClientError as err:
        log.warning("Discovery failed: %s", err)


async def main() -> None:
    cfg = Config.load()
    logging.basicConfig(level=cfg.log_level.upper(), format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    log = logging.getLogger("pelletpilot")
    await asyncio.to_thread(catalog)  # read the data files once
    store = await asyncio.to_thread(Store, Path(cfg.data_dir))
    if cfg.demo:
        from .sim import SimTransport

        transport = SimTransport()
        log.warning("Demo mode: built-in demo stove, no ESP configured")
    else:
        from .transport import EspTransport

        transport = EspTransport(cfg.esp_host, int(cfg.esp_port), cfg.esp_key, cfg.esp_password)
    engine = Engine(transport, store, int(cfg.technician_minutes))
    await engine.start()
    runner = web.AppRunner(build_app(engine), access_log=None)
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", int(cfg.port)).start()
    log.info("PelletPilot %s on port %s (%s)", __version__, cfg.port, transport.name)
    await announce(store, int(cfg.port), log)
    try:
        await asyncio.Event().wait()
    finally:
        await engine.stop()
        await runner.cleanup()


if __name__ == "__main__":
    asyncio.run(main())
