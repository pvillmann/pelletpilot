"""HTTP server: web UI, REST API and a WebSocket that pushes every change.

Authentication: requests through Home Assistant ingress come from the Supervisor and are
already authenticated by Home Assistant. Every other request needs the API token
(header "Authorization: Bearer <token>", or ?token= for the WebSocket).
"""

from __future__ import annotations

import asyncio
import ipaddress
import json
import logging
import os
from pathlib import Path

from aiohttp import WSMsgType, web

from . import __version__
from .catalog import catalog
from .engine import Engine, StoveError

_LOGGER = logging.getLogger(__name__)
WEB = Path(__file__).parent.parent / "web"
ENGINE = web.AppKey("engine", Engine)
SUPERVISOR = ipaddress.ip_address("172.30.32.2")


IN_HOME_ASSISTANT = bool(os.environ.get("SUPERVISOR_TOKEN"))


def _is_ingress(request: web.Request) -> bool:
    """Only as a Home Assistant app: requests the Supervisor forwards from ingress."""
    if not IN_HOME_ASSISTANT:
        return False
    try:
        return ipaddress.ip_address(request.remote or "") == SUPERVISOR and "X-Ingress-Path" in request.headers
    except ValueError:
        return False


@web.middleware
async def auth_middleware(request: web.Request, handler):
    path = request.path
    public = path == "/" or path.startswith("/static/") or path in ("/api/health", "/manifest.webmanifest")
    if public or _is_ingress(request):
        return await handler(request)
    engine: Engine = request.app[ENGINE]
    header = request.headers.get("Authorization", "")
    token = header[7:] if header.startswith("Bearer ") else request.query.get("token", "")
    if not token or not engine.store.check_token(token):
        raise web.HTTPUnauthorized(text=json.dumps({"error": "unauthorized"}), content_type="application/json")
    return await handler(request)


@web.middleware
async def error_middleware(request: web.Request, handler):
    try:
        return await handler(request)
    except StoveError as err:
        return web.json_response({"error": str(err)}, status=400)
    except (ValueError, KeyError, TypeError) as err:
        return web.json_response({"error": f"invalid: {err}"}, status=400)


async def _no_stale_ui(request: web.Request, response: web.StreamResponse) -> None:
    """After an update the browser must not keep the old UI: revalidate (cheap 304 when unchanged)."""
    if request.path.startswith("/static/"):
        response.headers["Cache-Control"] = "no-cache"


def build_app(engine: Engine) -> web.Application:
    app = web.Application(middlewares=[error_middleware, auth_middleware])
    app.on_response_prepare.append(_no_stale_ui)
    app[ENGINE] = engine
    r = app.router
    r.add_get("/", index)
    r.add_static("/static/", WEB, show_index=False)
    r.add_get("/api/health", health)
    r.add_get("/api/info", info)
    r.add_get("/api/catalog", get_catalog)
    r.add_get("/api/state", state)
    r.add_get("/api/token", token)
    r.add_get("/api/ws", websocket)
    r.add_post("/api/write", write)
    r.add_post("/api/page", page_write)
    r.add_post("/api/chrono", chrono_write)
    r.add_post("/api/refresh", refresh)
    r.add_post("/api/pin", set_pin)
    r.add_post("/api/unlock", unlock)
    r.add_post("/api/lock", lock)
    r.add_post("/api/command", command)
    r.add_post("/api/pellets", pellets)
    r.add_get("/api/backups", backups)
    r.add_post("/api/backups", backup_create)
    r.add_get("/api/backups/{name}", backup_diff)
    r.add_post("/api/backups/{name}/restore", backup_restore)
    return app


async def index(request: web.Request) -> web.Response:
    html = (WEB / "index.html").read_text(encoding="utf-8")
    # Under ingress the UI lives below /api/hassio_ingress/<token>/: relative URLs need the base
    base = request.headers.get("X-Ingress-Path", "")
    html = html.replace("<head>", f'<head><base href="{base}/">', 1)
    return web.Response(text=html, content_type="text/html", headers={"Cache-Control": "no-cache"})


async def health(request: web.Request) -> web.Response:
    engine: Engine = request.app[ENGINE]
    return web.json_response({"ok": True, "connected": engine.connected, "online": engine.online, "version": __version__})


async def info(request: web.Request) -> web.Response:
    engine: Engine = request.app[ENGINE]
    return web.json_response({"version": __version__, "id": engine.store.instance_id, "transport": engine.transport.name,
                              "device": engine.transport.device, "pin_set": engine.store.pin_set,
                              "ingress": _is_ingress(request)})


async def token(request: web.Request) -> web.Response:
    """The API token for the Home Assistant integration (only for already authenticated users)."""
    return web.json_response({"token": request.app[ENGINE].store.token})


async def get_catalog(request: web.Request) -> web.Response:
    return web.json_response(catalog())


async def state(request: web.Request) -> web.Response:
    return web.json_response(request.app[ENGINE].snapshot(technician_view=True))


async def websocket(request: web.Request) -> web.WebSocketResponse:
    engine: Engine = request.app[ENGINE]
    ws = web.WebSocketResponse(heartbeat=30)
    await ws.prepare(request)
    queue: asyncio.Queue = asyncio.Queue(maxsize=50)

    def changed(keys: set[str]) -> None:
        if not queue.full():
            queue.put_nowait(sorted(keys))

    remove = engine.add_listener(changed)
    try:
        await ws.send_json({"type": "state", "changed": [], **engine.snapshot(technician_view=True)})
        sender = asyncio.create_task(_ws_sender(ws, queue, engine))
        async for msg in ws:
            if msg.type in (WSMsgType.CLOSE, WSMsgType.ERROR):
                break
        sender.cancel()
    finally:
        remove()
    return ws


async def _ws_sender(ws: web.WebSocketResponse, queue: asyncio.Queue, engine: Engine) -> None:
    while not ws.closed:
        keys = await queue.get()
        await asyncio.sleep(0.05)  # coalesce bursts
        while not queue.empty():
            keys += queue.get_nowait()
        await ws.send_json({"type": "state", "changed": sorted(set(keys)), **engine.snapshot(technician_view=True)})


async def _body(request: web.Request) -> dict:
    return await request.json() if request.can_read_body else {}


async def write(request: web.Request) -> web.Response:
    b = await _body(request)
    await request.app[ENGINE].write_control(str(b["page"]), str(b["control"]), b.get("value"))
    return web.json_response({"ok": True})


async def page_write(request: web.Request) -> web.Response:
    b = await _body(request)
    await request.app[ENGINE].write_page_field(int(b["page"]), int(b["index"]), int(b["value"]))
    return web.json_response({"ok": True})


async def chrono_write(request: web.Request) -> web.Response:
    b = await _body(request)
    slots = [int(s) for s in b["slots"]]
    if len(slots) != 48 or any(s not in (0, 1, 2, 3) for s in slots):
        raise ValueError("48 slots with values 0-3")
    await request.app[ENGINE].write_chrono_day(int(b["day"]), slots)
    return web.json_response({"ok": True})


async def refresh(request: web.Request) -> web.Response:
    b = await _body(request)
    await request.app[ENGINE].refresh(str(b.get("what", "all")))
    return web.json_response({"ok": True})


async def set_pin(request: web.Request) -> web.Response:
    b = await _body(request)
    await request.app[ENGINE].set_pin(str(b["pin"]), b.get("current"))
    return web.json_response({"ok": True})


async def unlock(request: web.Request) -> web.Response:
    b = await _body(request)
    await request.app[ENGINE].unlock(str(b["pin"]))
    return web.json_response({"ok": True})


async def lock(request: web.Request) -> web.Response:
    await request.app[ENGINE].lock()
    return web.json_response({"ok": True})


async def pellets(request: web.Request) -> web.Response:
    """Pellet bookkeeping: {"action": "refill", "kg": 15} | {"action": "cleaned"} |
    {"action": "configure", "kg_h_1": 1.02, ..., "kg_start": 0.41, "tank_kg": ..., "since_cleaning_kg": ..., "burnt": ...}"""
    b = await _body(request)
    await request.app[ENGINE].pellet_action(str(b.pop("action")), b)
    return web.json_response(request.app[ENGINE].data["pellets"])


async def command(request: web.Request) -> web.Response:
    engine: Engine = request.app[ENGINE]
    if not engine.technician:
        raise StoveError("technician_required")
    b = await _body(request)
    frame = await engine.send(str(b["command"]).strip())
    return web.json_response({"type": frame.type, "fields": frame.fields} if frame else {})


async def backups(request: web.Request) -> web.Response:
    return web.json_response(await asyncio.to_thread(request.app[ENGINE].store.list_backups))


async def backup_create(request: web.Request) -> web.Response:
    engine: Engine = request.app[ENGINE]
    await engine.refresh("settings")
    await engine.refresh("pages")
    name = await engine.backup("manual")
    return web.json_response({"name": name})


async def backup_diff(request: web.Request) -> web.Response:
    engine: Engine = request.app[ENGINE]
    backup = await asyncio.to_thread(engine.store.load_backup, request.match_info["name"])
    return web.json_response({"backup": {k: backup.get(k) for k in ("time", "reason", "firmware", "database")},
                              "changes": engine.backup_diff(backup)})


async def backup_restore(request: web.Request) -> web.Response:
    count = await request.app[ENGINE].restore(request.match_info["name"])
    return web.json_response({"written": count})
