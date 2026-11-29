"""Client for the PelletPilot app: REST for commands, WebSocket for live state."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from typing import Any

import aiohttp

_LOGGER = logging.getLogger(__name__)


class PelletPilotError(Exception):
    """Error reported by the app (the message is its error code)."""


class PelletPilotAuthError(PelletPilotError):
    """Wrong or missing API token."""


class PelletPilotClient:
    def __init__(self, session: aiohttp.ClientSession, host: str, port: int, token: str) -> None:
        self._session = session
        self._base = f"http://{host}:{port}/api/"
        self._token = token
        self._task: asyncio.Task | None = None
        self.state: dict[str, Any] | None = None
        self.catalog: dict[str, Any] | None = None
        self.info: dict[str, Any] | None = None
        self.available = False

    @property
    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self._token}"}

    async def request(self, path: str, body: dict | None = None) -> Any:
        method = "POST" if body is not None else "GET"
        try:
            async with self._session.request(method, self._base + path, json=body, headers=self._headers,
                                             timeout=aiohttp.ClientTimeout(total=15)) as res:
                data = await res.json(content_type=None)
        except (aiohttp.ClientError, TimeoutError) as err:
            raise PelletPilotError(f"connection: {err}") from err
        if res.status == 401:
            raise PelletPilotAuthError("unauthorized")
        if res.status >= 400:
            raise PelletPilotError((data or {}).get("error", res.reason))
        return data

    async def load(self) -> None:
        """Read version, catalog and state once (used by the config flow and at setup)."""
        self.info = await self.request("info")
        self.catalog = await self.request("catalog")
        self.state = await self.request("state")
        self.available = True

    async def write(self, page: str, control: str, value: Any) -> None:
        await self.request("write", {"page": page, "control": control, "value": value})

    def start(self, on_update: Callable[[], None]) -> None:
        self._task = asyncio.create_task(self._listen(on_update))

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass

    async def _listen(self, on_update: Callable[[], None]) -> None:
        delay = 2
        while True:
            try:
                async with self._session.ws_connect(self._base + "ws", headers=self._headers, heartbeat=30) as ws:
                    delay = 2
                    async for msg in ws:
                        if msg.type != aiohttp.WSMsgType.TEXT:
                            continue
                        data = msg.json()
                        if data.get("type") == "state":
                            self.state = data
                            self.available = True
                            on_update()
            except asyncio.CancelledError:
                raise
            except Exception as err:  # noqa: BLE001 - keep reconnecting whatever happens
                _LOGGER.debug("PelletPilot WebSocket: %s", err)
            if self.available:
                self.available = False
                on_update()
            await asyncio.sleep(delay)
            delay = min(delay * 2, 60)
