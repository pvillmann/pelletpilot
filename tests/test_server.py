"""End-to-end tests of the app server against the built-in demo stove (no ESP, no Home Assistant)."""

import asyncio

import pytest
from aiohttp.test_utils import TestClient, TestServer

from pelletpilot.engine import Engine
from pelletpilot.server import build_app
from pelletpilot.sim import SimTransport
from pelletpilot.store import Store


def run(coro):
    return asyncio.run(coro)


async def _client(tmp_path):
    store = Store(tmp_path)
    engine = Engine(SimTransport(), store, technician_minutes=15)
    await engine.start()
    client = TestClient(TestServer(build_app(engine)))
    await client.start_server()
    for _ in range(50):  # wait for the first info frame of the demo stove
        if engine.online:
            break
        await asyncio.sleep(0.1)
    return client, engine, {"Authorization": f"Bearer {store.token}"}


async def _close(client, engine):
    await client.close()
    await engine.stop()


def test_token_required(tmp_path):
    async def go():
        client, engine, auth = await _client(tmp_path)
        try:
            assert (await client.get("/api/health")).status == 200
            assert (await client.get("/api/state")).status == 401
            assert (await client.get("/api/state", headers={"Authorization": "Bearer wrong"})).status == 401
            res = await client.get("/api/state", headers=auth)
            assert res.status == 200
            assert (await res.json())["online"] is True
            # Ingress trust only inside Home Assistant (SUPERVISOR_TOKEN), never from a header alone
            assert (await client.get("/api/state", headers={"X-Ingress-Path": "/x"})).status == 401
        finally:
            await _close(client, engine)
    run(go())


def test_everyday_write_and_readback(tmp_path):
    async def go():
        client, engine, auth = await _client(tmp_path)
        try:
            res = await client.post("/api/write", json={"page": "home", "control": "puffer_setpoint", "value": 72}, headers=auth)
            assert res.status == 200, await res.text()
            await asyncio.sleep(0.3)
            assert engine.data["info"]["puffer_setpoint"] == 72
        finally:
            await _close(client, engine)
    run(go())


def test_pin_technician_backup_restore(tmp_path):
    async def go():
        client, engine, auth = await _client(tmp_path)
        try:
            await client.post("/api/refresh", json={"what": "pages"}, headers=auth)
            before = engine.data["pages"][3][0]
            # Locked: parameter pages and raw commands are refused
            res = await client.post("/api/page", json={"page": 3, "index": 0, "value": before + 10}, headers=auth)
            assert (await res.json())["error"] == "technician_required"
            assert (await (await client.post("/api/command", json={"command": "C|RecuperoInfo"}, headers=auth)).json())["error"] == "technician_required"
            # PIN: must be set first, then wrong PIN is refused
            assert (await (await client.post("/api/unlock", json={"pin": "1234"}, headers=auth)).json())["error"] == "pin_not_set"
            assert (await client.post("/api/pin", json={"pin": "12"}, headers=auth)).status == 400
            assert (await client.post("/api/pin", json={"pin": "2468"}, headers=auth)).status == 200
            assert (await client.post("/api/pin", json={"pin": "1111"}, headers=auth)).status == 400  # current PIN needed
            assert (await (await client.post("/api/unlock", json={"pin": "1357"}, headers=auth)).json())["error"] == "wrong_pin"
            assert (await client.post("/api/unlock", json={"pin": "2468"}, headers=auth)).status == 200
            assert engine.technician
            # Write a parameter: an automatic backup is taken first
            res = await client.post("/api/page", json={"page": 3, "index": 0, "value": before + 10}, headers=auth)
            assert res.status == 200, await res.text()
            await asyncio.sleep(0.3)
            assert engine.data["pages"][3][0] == before + 10
            backups = await (await client.get("/api/backups", headers=auth)).json()
            auto = [b for b in backups if b["reason"].startswith("auto")]
            assert auto
            diff = await (await client.get(f"/api/backups/{auto[0]['name']}", headers=auth)).json()
            assert any(c["from"] == before + 10 and c["to"] == before for c in diff["changes"])
            # Restore brings the old value back
            assert (await client.post(f"/api/backups/{auto[0]['name']}/restore", json={}, headers=auth)).status == 200
            await asyncio.sleep(0.3)
            assert engine.data["pages"][3][0] == before
            # Path traversal in backup names is refused
            assert (await client.get("/api/backups/..%2Fsettings.json", headers=auth)).status in (400, 404)
            # Lock again
            await client.post("/api/lock", json={}, headers=auth)
            assert not engine.technician
        finally:
            await _close(client, engine)
    run(go())


def test_protected_raw_commands_need_technician(tmp_path):
    async def go():
        client, engine, auth = await _client(tmp_path)
        try:
            with pytest.raises(Exception):
                await engine.send("C|WriteParametri|46|1")  # factory reset: protected
        finally:
            await _close(client, engine)
    run(go())


def test_pellets_api_and_demo_counter(tmp_path):
    async def go():
        client, engine, auth = await _client(tmp_path)
        try:
            assert engine.data["pellets"]["available"]  # the demo stove sends hours per power level
            res = await client.post("/api/pellets", json={"action": "configure", "kg_h_5": 3.6,
                                                          "total": 13423847.57}, headers=auth)
            assert res.status == 200, await res.text()
            assert (await res.json())["kg_h"][4] == 3.6
            res = await client.post("/api/pellets", json={"action": "refill", "kg": 15}, headers=auth)
            data = await res.json()
            assert data["tank_kg"] == 15
            assert (await client.post("/api/pellets", json={"action": "nonsense"}, headers=auth)).status == 400
            assert (await client.post("/api/pellets", json={"action": "refill", "kg": 1})).status == 401
        finally:
            await _close(client, engine)
    run(go())


def test_fan_options_follow_the_stove():
    from pelletpilot.catalog import fan_options

    values = lambda fan: [o["value"] for o in fan_options(fan)]  # noqa: E731
    assert values(None) == [0, 1, 2, 3, 4, 5, 6]  # parameters not read yet: everything
    assert values({"fitted": True, "min": 1, "max": 5, "auto": 1, "off": 1}) == [0, 1, 2, 3, 4, 5, 6]
    assert values({"fitted": True, "min": 2, "max": 4, "auto": 0, "off": 0}) == [2, 3, 4]


def test_writing_a_fan_that_is_not_fitted_is_refused(tmp_path):
    async def go():
        client, engine, auth = await _client(tmp_path)
        try:
            engine.data["params"] = {"fans": [
                {"fitted": True, "min": 1, "max": 5, "auto": 1, "off": 0},
                {"fitted": False, "min": 1, "max": 5, "auto": 0, "off": 0},
                {"fitted": False, "min": 1, "max": 5, "auto": 0, "off": 0}]}
            res = await client.post("/api/write", json={"page": "fans", "control": "fan_ducted_1", "value": 3}, headers=auth)
            assert (await res.json())["error"] == "not_fitted"
            res = await client.post("/api/write", json={"page": "fans", "control": "fan_front", "value": 0}, headers=auth)
            assert (await res.json())["error"].startswith("out_of_range")  # OFF not allowed for this fan
            res = await client.post("/api/write", json={"page": "fans", "control": "fan_front", "value": 6}, headers=auth)
            assert res.status == 200
        finally:
            await _close(client, engine)
    run(go())


def test_power_level_only_in_manual_regulation(tmp_path):
    async def go():
        client, engine, auth = await _client(tmp_path)
        try:
            assert engine.data["info"]["manual_mode"] is False  # the demo stove regulates automatically
            res = await client.post("/api/write", json={"page": "home", "control": "power_level", "value": 3}, headers=auth)
            assert (await res.json())["error"] == "not_in_this_mode"
            await client.post("/api/write", json={"page": "home", "control": "auto_mode", "value": 0}, headers=auth)
            await asyncio.sleep(0.3)
            assert engine.data["info"]["manual_mode"] is True
            res = await client.post("/api/write", json={"page": "home", "control": "power_level", "value": 3}, headers=auth)
            assert res.status == 200, await res.text()
        finally:
            await _close(client, engine)
    run(go())
