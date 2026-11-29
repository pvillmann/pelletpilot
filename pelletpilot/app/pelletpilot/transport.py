"""Ways to reach the stove: the ESP over the ESPHome native API, or the built-in simulator."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
import logging

_LOGGER = logging.getLogger(__name__)

FrameCallback = Callable[[str, str], None]  # (frame, command)


class Transport:
    """Base class: start(), send(), technician()."""

    name = "base"

    def __init__(self) -> None:
        self.connected = False
        self.device: dict = {}
        self._on_frame: FrameCallback | None = None
        self._on_status: Callable[[], None] | None = None
        self._on_value: Callable[[str, float], None] | None = None
        # Sensor values the ESP measures itself (auger counter, WiFi signal, uptime), by object id
        self.values: dict[str, float] = {}

    def set_callbacks(self, on_frame: FrameCallback, on_status: Callable[[], None],
                      on_value: Callable[[str, float], None] | None = None) -> None:
        self._on_frame, self._on_status, self._on_value = on_frame, on_status, on_value

    def _value(self, object_id: str, value: float) -> None:
        self.values[object_id] = value
        if self._on_value:
            self._on_value(object_id, value)

    def _status(self, connected: bool) -> None:
        if connected != self.connected:
            self.connected = connected
            if self._on_status:
                self._on_status()

    async def start(self) -> None:
        raise NotImplementedError

    async def stop(self) -> None:
        pass

    async def send(self, command: str) -> None:
        raise NotImplementedError

    async def technician(self, state: bool) -> None:
        raise NotImplementedError


class EspTransport(Transport):
    """ESP with the mcz_maestro component and the bridge actions (mcz_command, mcz_technician).

    Uses the encrypted ESPHome native API, like Home Assistant. Both can be connected at once.
    Frames arrive as the event esphome.mcz_frame that the ESP fires for every reply.
    """

    name = "esp"

    def __init__(self, host: str, port: int, key: str | None, password: str | None = None) -> None:
        super().__init__()
        self._host, self._port, self._key, self._password = host, port, key or None, password or ""
        self._client = None
        self._services: dict = {}
        self._sensors: dict[int, str] = {}  # entity key -> object id
        self._task: asyncio.Task | None = None
        self._stop = asyncio.Event()

    async def start(self) -> None:
        self._task = asyncio.create_task(self._run(), name="esp connection")

    async def stop(self) -> None:
        self._stop.set()
        if self._client:
            await self._client.disconnect()
        if self._task:
            self._task.cancel()

    async def _run(self) -> None:
        from aioesphomeapi import APIClient, APIConnectionError

        delay = 5
        while not self._stop.is_set():
            # Home Assistant provides the time to the ESP, not this client
            client = APIClient(self._host, self._port, self._password, noise_psk=self._key,
                               client_info="PelletPilot", provide_time=False)
            disconnected = asyncio.Event()

            async def stopped(_expected: bool) -> None:
                disconnected.set()

            try:
                await client.connect(login=True, on_stop=stopped)
                info = await client.device_info()
                self.device = {"name": info.name, "model": info.model, "mac": info.mac_address,
                               "esphome": info.esphome_version, "project": info.project_name}
                entities, services = await client.list_entities_services()
                self._services = {s.name: s for s in services}
                from aioesphomeapi import SensorInfo

                self._sensors = {e.key: e.object_id for e in entities if isinstance(e, SensorInfo)}
                missing = [n for n in ("mcz_command", "mcz_technician") if n not in self._services]
                if missing:
                    _LOGGER.error("ESP %s has no action %s: update its configuration (see docs)",
                                  info.name, ", ".join(missing))
                client.subscribe_service_calls(self._on_service_call)
                client.subscribe_states(self._on_state)
                self._client = client
                self._status(True)
                _LOGGER.info("Connected to ESP %s (%s)", info.name, self._host)
                delay = 5
                await disconnected.wait()
            except (APIConnectionError, OSError, TimeoutError) as err:
                _LOGGER.warning("ESP %s: %s, retrying in %s s", self._host, err, delay)
            finally:
                self._client = None
                self._status(False)
                try:
                    await client.disconnect()
                except Exception:  # noqa: BLE001
                    pass
            try:
                await asyncio.wait_for(self._stop.wait(), delay)
            except TimeoutError:
                pass
            delay = min(delay * 2, 60)

    def _on_state(self, state) -> None:
        object_id = self._sensors.get(state.key)
        if object_id and not getattr(state, "missing_state", False) and state.state == state.state:  # not NaN
            self._value(object_id, float(state.state))

    def _on_service_call(self, call) -> None:
        if call.service == "esphome.mcz_frame" and self._on_frame:
            self._on_frame(call.data.get("frame", ""), call.data.get("command", ""))

    async def _execute(self, name: str, data: dict) -> None:
        if not self._client or name not in self._services:
            raise ConnectionError("ESP not connected" if not self._client else f"ESP has no action {name}")
        result = self._client.execute_service(self._services[name], data)
        if asyncio.iscoroutine(result):
            await result

    async def send(self, command: str) -> None:
        await self._execute("mcz_command", {"command": command})

    async def technician(self, state: bool) -> None:
        await self._execute("mcz_technician", {"state": state})
