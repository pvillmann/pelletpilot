"""The stove server: state, command/reply matching, writes, technician mode, backups."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
import logging
from typing import Any

from . import protocol as p
from .catalog import catalog, fan_options, is_technician_write, parameter_pages
from .pellets import COUNTER_IDS, Pellets
from .store import Store
from .transport import Transport

_LOGGER = logging.getLogger(__name__)

REPLY_TIMEOUT = 6
REFRESH_SETTINGS = 3600
REFRESH_PAGES = 6 * 3600


class StoveError(Exception):
    """Refused or unanswered command, shown to the user."""


def utcnow() -> datetime:
    return datetime.now(UTC)


class Engine:
    def __init__(self, transport: Transport, store: Store, technician_minutes: int = 15) -> None:
        self.transport = transport
        self.store = store
        self.technician_minutes = technician_minutes
        self.technician_until: datetime | None = None
        self.data: dict[str, Any] = {
            "info": {}, "params": {}, "extra": {}, "chrono": {}, "alarms": [], "versions": {},
            "database_names": {}, "probes": {}, "pages": {}, "esp": {}, "pellets": {},
        }
        self.last_frame: datetime | None = None
        self.log: list[dict] = []
        self._pending: dict[str, list[asyncio.Future]] = {}
        self._listeners: list[Callable[[set[str]], None]] = []
        self._lock = asyncio.Lock()
        self._tasks: list[asyncio.Task] = []
        self.pellets = Pellets(lambda: store.section("pellets"), lambda d: store.save_section("pellets", d))
        self.data["pellets"] = self.pellets.snapshot()
        transport.set_callbacks(self._on_frame, lambda: self._notify({"connection"}), self._on_value)

    # ---------------------------------------------------------------- lifecycle
    async def start(self) -> None:
        await self.transport.start()
        self._tasks.append(asyncio.create_task(self._scheduler(), name="refresh"))

    async def stop(self) -> None:
        for task in self._tasks:
            task.cancel()
        await self.transport.stop()

    async def _scheduler(self) -> None:
        last_settings = last_pages = 0.0
        loop = asyncio.get_running_loop()
        while True:
            if self.transport.connected:
                now = loop.time()
                if not self.data["params"] or now - last_settings > REFRESH_SETTINGS:
                    await self.refresh("settings")
                    await self.refresh("chrono")
                    await self.refresh("alarms")
                    await self.refresh("versions")
                    last_settings = now
                if not self.data["pages"] or now - last_pages > REFRESH_PAGES:
                    await self.refresh("pages")
                    last_pages = now
            await asyncio.sleep(10)

    # ---------------------------------------------------------------- state
    @property
    def connected(self) -> bool:
        return self.transport.connected

    @property
    def online(self) -> bool:
        """Connected and the mainboard answers."""
        return self.connected and self.last_frame is not None and utcnow() - self.last_frame < timedelta(minutes=2)

    @property
    def technician(self) -> bool:
        if self.technician_until and utcnow() >= self.technician_until:
            self.technician_until = None
        return self.technician_until is not None

    def add_listener(self, listener: Callable[[set[str]], None]) -> Callable[[], None]:
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener) if listener in self._listeners else None

    def _notify(self, changed: set[str]) -> None:
        for listener in list(self._listeners):
            try:
                listener(changed)
            except Exception:  # noqa: BLE001
                _LOGGER.exception("listener failed")

    def snapshot(self, technician_view: bool = False) -> dict:
        return {
            "data": self.data,
            "connected": self.connected,
            "online": self.online,
            "transport": self.transport.name,
            "device": self.transport.device,
            "technician": self.technician,
            "technician_until": self.technician_until.isoformat() if self.technician else None,
            "pin_set": self.store.pin_set,
            "last_frame": self.last_frame.isoformat() if self.last_frame else None,
            "log": self.log[-40:] if technician_view and self.technician else [],
        }

    def resolve(self, source: str | None) -> Any:
        if not source:
            return None
        value: Any = self.data
        for part in source.split("."):
            if isinstance(value, dict):
                value = value.get(part if part in value else (int(part) if part.isdigit() else part))
            elif isinstance(value, list) and part.isdigit() and int(part) < len(value):
                value = value[int(part)]
            else:
                return None
        return value

    # ---------------------------------------------------------------- values measured by the ESP
    def _on_value(self, object_id: str, value: float) -> None:
        """Sensor values of the ESP itself: auger counter (pellets), WiFi signal, uptime."""
        self.data["esp"][object_id] = value
        changed = {"esp"}
        if object_id in COUNTER_IDS:
            self.pellets.update(value)
            self.data["pellets"] = self.pellets.snapshot()
            changed.add("pellets")
        self._notify(changed)

    async def pellet_action(self, action: str, values: dict) -> None:
        if action == "refill":
            self.pellets.refill(float(values["kg"]))
        elif action == "cleaned":
            self.pellets.cleaned()
        elif action == "configure":
            self.pellets.configure(values)
        else:
            raise ValueError(f"unknown action {action}")
        self.data["pellets"] = self.pellets.snapshot()
        self._notify({"pellets"})

    # ---------------------------------------------------------------- frames
    def _on_frame(self, frame_text: str, command: str) -> None:
        now = utcnow()
        self.last_frame = now
        self.log.append({"time": now.isoformat(), "command": command, "frame": frame_text})
        del self.log[:-200]
        try:
            frame = p.parse_frame(frame_text)
        except p.ProtocolError:
            self._resolve(command, None)
            return
        changed = self._store_frame(frame, command)
        self._resolve(command, frame)
        if changed:
            self._notify(changed)

    def _store_frame(self, frame: p.Frame, command: str) -> set[str]:
        kind = frame.type
        if kind == p.TYPE_INFO:
            info = self.data["info"] = p.decode_info(frame).as_dict()
            burnt = self.pellets.info(info.get("hours_power"), info.get("ignitions"))
            if self.pellets.sensor_code(info.get("pellet_sensor")) or burnt:
                self.data["pellets"] = self.pellets.snapshot()
                return {"info", "pellets"}
            return {"info"}
        if kind == p.TYPE_DATABASE and command.startswith("C|RecuperoBancaDati|"):
            page = int(command.rsplit("|", 1)[1])
            self.data["pages"][page] = p.decode_database(frame)
            return {f"page.{page}"}
        decoder = p.DECODERS.get(kind)
        if decoder:
            key = {p.TYPE_PARAMS: "params", p.TYPE_EXTRA: "extra", p.TYPE_CHRONO: "chrono", p.TYPE_ALARMS: "alarms",
                   p.TYPE_VERSIONS: "versions", p.TYPE_DATABASE_NAMES: "database_names", p.TYPE_PROBES: "probes"}[kind]
            self.data[key] = decoder(frame)
            return {key}
        return set()

    def _resolve(self, command: str, frame: p.Frame | None) -> None:
        for fut in self._pending.pop(command, []):
            if not fut.done():
                fut.set_result(frame)

    # ---------------------------------------------------------------- commands
    async def send(self, command: str, wait: bool = True) -> p.Frame | None:
        try:
            p.validate_command(command)
        except p.ProtocolError as err:
            raise StoveError(str(err)) from err
        if p.is_protected(command) and not self.technician:
            raise StoveError("technician_required")
        if not self.connected:
            raise StoveError("offline")
        async with self._lock:
            fut: asyncio.Future = asyncio.get_running_loop().create_future()
            self._pending.setdefault(command, []).append(fut)
            try:
                await self.transport.send(command)
                if not wait:
                    return None
                return await asyncio.wait_for(fut, REPLY_TIMEOUT)
            except TimeoutError as err:
                raise StoveError(f"no_reply: {command}") from err
            except ConnectionError as err:
                raise StoveError(str(err)) from err
            finally:
                futures = self._pending.get(command, [])
                if fut in futures:
                    futures.remove(fut)

    async def refresh(self, what: str = "all") -> None:
        reads: list[str] = []
        if what in ("all", "settings"):
            reads += [p.CMD_PARAMS, p.CMD_EXTRA, p.CMD_PROBES]
        if what in ("all", "chrono"):
            reads.append(p.CMD_CHRONO)
        if what in ("all", "alarms"):
            reads.append(p.CMD_ALARMS)
        if what in ("all", "versions"):
            reads += [p.CMD_VERSIONS, p.CMD_DATABASE_NAMES]
        if what in ("all", "pages"):
            reads += [p.read_database(n) for n in parameter_pages()]
        if what.startswith("page."):
            reads.append(p.read_database(int(what.split(".")[1])))
        if what == "info":
            reads.append(p.CMD_INFO)
        for command in reads:
            try:
                await self.send(command)
            except StoveError as err:
                _LOGGER.debug("refresh %s: %s", command, err)

    def find_control(self, page_id: str, control_id: str) -> tuple[dict, dict]:
        page = catalog()["pages"].get(page_id)
        control = next((c for c in (page or {}).get("controls", []) if c["id"] == control_id), None)
        if not page or not control or "write" not in control:
            raise StoveError("unknown_control")
        return page, control

    async def write_control(self, page_id: str, control_id: str, value: Any) -> None:
        _, control = self.find_control(page_id, control_id)
        if control.get("enabled_if") and not self.resolve(control["enabled_if"]):
            raise StoveError("not_in_this_mode")  # e.g. power level while the stove regulates automatically
        if "fan" in control and value is not None:
            fans = (self.data.get("params") or {}).get("fans") or []
            fan = fans[control["fan"]] if control["fan"] < len(fans) else None
            if fan is not None and not fan.get("fitted"):
                raise StoveError("not_fitted")
            if int(value) not in {o["value"] for o in fan_options(fan)}:
                raise StoveError("out_of_range: fan option")
        if control.get("type") == "number" and value is not None and not control["min"] <= float(value) <= control["max"]:
            raise StoveError(f"out_of_range: {control['min']}-{control['max']}")
        await self.write(control["write"], value)

    async def write(self, write: dict, value: Any = None) -> None:
        if is_technician_write(write) and not self.technician:
            raise StoveError("technician_required")
        if write.get("set_time"):
            command = p.set_date_time(datetime.now().astimezone())
        elif "diag" in write:
            command = p.diagnostics(write["diag"], int(write.get("value", value)))
        elif "cell" in write:
            await self.backup("auto: before cell " + str(write["cell"]))
            command = p.write_database(write["cell"], write.get("bytes", 1), int(round(float(value) * write.get("scale", 1))))
        elif "command" in write:
            command = write["command"]
        else:
            if "value" in write:
                value = write["value"]
            elif "value_from" in write:
                value = self.resolve(write["value_from"])
            elif "on" in write:
                value = write["on"] if value else write["off"]
            if value is None:
                raise StoveError("no_value")
            number = float(value) * write.get("scale", 1) + write.get("offset", 0)
            command = p.write_parameter(write["param"], int(round(number)))
        await self.send(command, wait=False)
        if "cell" in write:
            await asyncio.sleep(0.5)
            await self.send(p.CMD_EXTRA)

    async def write_page_field(self, page: int, index: int, value: int) -> None:
        pages = parameter_pages()
        if page not in pages:
            raise StoveError("unknown_page")
        spec = next((f for f in pages[page]["fields"] if f["index"] == index), None)
        if spec is None:
            raise StoveError("unknown_field")
        if pages[page]["read_only"]:
            raise StoveError("read_only")
        if not spec["min"] <= value <= spec["max"]:
            raise StoveError(f"out_of_range: {spec['min']}-{spec['max']}")
        if not self.technician:
            raise StoveError("technician_required")
        await self.backup(f"auto: before page {page} field {index}")
        await self.send(p.write_database(spec["cell"], spec["bytes"], int(value)), wait=False)
        await asyncio.sleep(0.5)
        await self.send(p.read_database(page))

    async def write_chrono_day(self, day: int, slots: list[int]) -> None:
        await self.send(p.write_chrono_day(day, slots), wait=False)
        await asyncio.sleep(0.5)
        await self.send(p.CMD_CHRONO)

    # ---------------------------------------------------------------- technician
    async def set_pin(self, pin: str, current: str | None = None) -> None:
        if self.store.pin_set and not self.store.check_pin(current or ""):
            raise StoveError("wrong_pin")
        if not (4 <= len(pin) <= 12 and pin.isdigit()):
            raise StoveError("pin_format")
        await asyncio.to_thread(self.store.set_pin, pin)
        self._notify({"technician"})

    async def unlock(self, pin: str) -> None:
        if not self.store.pin_set:
            raise StoveError("pin_not_set")
        if not await asyncio.to_thread(self.store.check_pin, pin):
            raise StoveError("wrong_pin")
        await self.transport.technician(True)
        self.technician_until = utcnow() + timedelta(minutes=self.technician_minutes)
        self._notify({"technician"})

    async def lock(self) -> None:
        self.technician_until = None
        try:
            await self.transport.technician(False)
        except ConnectionError:
            pass
        self._notify({"technician"})

    # ---------------------------------------------------------------- backups
    async def backup(self, reason: str = "manual") -> str | None:
        """Snapshot of every user-changeable value: extra frame, parameter pages, chrono."""
        if not self.data["pages"] and not self.data["extra"]:
            return None
        snapshot = {
            "time": utcnow().isoformat(),
            "reason": reason,
            "firmware": self.data["info"].get("firmware"),
            "database": self.data["info"].get("database"),
            "extra": {k: v for k, v in self.data["extra"].items() if k != "raw"},
            "pages": {str(k): v for k, v in self.data["pages"].items()},
            "chrono": self.data["chrono"],
        }
        return await asyncio.to_thread(self.store.save_backup, snapshot)

    def backup_diff(self, backup: dict) -> list[dict]:
        """Cells whose value differs from the backup: what a restore would write."""
        changes = []
        pages = parameter_pages()
        for page_no, values in backup.get("pages", {}).items():
            page = pages.get(int(page_no))
            current = self.data["pages"].get(int(page_no)) or []
            if not page or page["read_only"]:
                continue
            for field in page["fields"]:
                i = field["index"]
                if i < len(values) and i < len(current) and values[i] is not None and values[i] != current[i]:
                    changes.append({"cell": field["cell"], "bytes": field["bytes"], "from": current[i], "to": values[i],
                                    "page": int(page_no), "label": field["label"]})
        for idx, (key, cell, size) in p.EXTRA_FIELDS.items():
            old, new = backup.get("extra", {}).get(key), self.data["extra"].get(key)
            if cell and old is not None and new is not None and old != new:
                changes.append({"cell": cell, "bytes": size, "from": new, "to": old, "page": "extra", "label": {"en": key}})
        return changes

    async def restore(self, name: str) -> int:
        if not self.technician:
            raise StoveError("technician_required")
        backup = await asyncio.to_thread(self.store.load_backup, name)
        changes = self.backup_diff(backup)
        await self.backup(f"auto: before restore of {name}")
        for change in changes:
            await self.send(p.write_database(change["cell"], change["bytes"], int(change["to"])), wait=False)
            await asyncio.sleep(0.3)
        await self.refresh("settings")
        await self.refresh("pages")
        return len(changes)
