"""Persistent data in /data: API token, technician PIN (hashed), backups of the stove settings."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import secrets


class Store:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.mkdir(parents=True, exist_ok=True)
        (self.path / "backups").mkdir(exist_ok=True)
        self._settings = self._read("settings.json") or {}
        changed = False
        if "token" not in self._settings:
            self._settings["token"] = secrets.token_urlsafe(32)
            changed = True
        if "instance_id" not in self._settings:
            self._settings["instance_id"] = secrets.token_hex(8)
            changed = True
        if changed:
            self._write("settings.json", self._settings)

    # ------------------------------------------------------------ files
    def _read(self, name: str):
        f = self.path / name
        return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None

    def _write(self, name: str, data) -> None:
        f = self.path / name
        tmp = f.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        os.chmod(tmp, 0o600)
        tmp.replace(f)

    def section(self, name: str) -> dict:
        """A named part of settings.json (e.g. "pellets"), as a copy."""
        return dict(self._settings.get(name) or {})

    def save_section(self, name: str, data: dict) -> None:
        self._settings[name] = data
        self._write("settings.json", self._settings)

    @property
    def instance_id(self) -> str:
        """Stable id of this installation (unique id of the Home Assistant config entry)."""
        return self._settings["instance_id"]

    # ------------------------------------------------------------ token
    @property
    def token(self) -> str:
        return self._settings["token"]

    def check_token(self, token: str) -> bool:
        return hmac.compare_digest(token.encode(), self.token.encode())

    def rotate_token(self) -> str:
        self._settings["token"] = secrets.token_urlsafe(32)
        self._write("settings.json", self._settings)
        return self.token

    # ------------------------------------------------------------ PIN
    @property
    def pin_set(self) -> bool:
        return "pin" in self._settings

    def set_pin(self, pin: str) -> None:
        salt = secrets.token_bytes(16)
        digest = hashlib.pbkdf2_hmac("sha256", pin.encode(), salt, 200_000)
        self._settings["pin"] = {"salt": salt.hex(), "hash": digest.hex()}
        self._write("settings.json", self._settings)

    def check_pin(self, pin: str) -> bool:
        stored = self._settings.get("pin")
        if not stored:
            return False
        digest = hashlib.pbkdf2_hmac("sha256", pin.encode(), bytes.fromhex(stored["salt"]), 200_000)
        return hmac.compare_digest(digest.hex(), stored["hash"])

    # ------------------------------------------------------------ backups
    def save_backup(self, snapshot: dict) -> str:
        name = re.sub(r"[^0-9T]", "", snapshot["time"][:19]) + ".json"
        self._write(f"backups/{name}", snapshot)
        files = sorted((self.path / "backups").glob("*.json"))
        for old in files[:-200]:  # keep the last 200
            old.unlink()
        return name

    def list_backups(self) -> list[dict]:
        out = []
        for f in sorted((self.path / "backups").glob("*.json"), reverse=True):
            try:
                data = json.loads(f.read_text(encoding="utf-8"))
                out.append({"name": f.name, "time": data.get("time"), "reason": data.get("reason")})
            except (OSError, ValueError):
                continue
        return out

    def load_backup(self, name: str) -> dict:
        if not re.fullmatch(r"\d{8}T\d{6}\.json", name):
            raise ValueError("bad backup name")
        return json.loads((self.path / "backups" / name).read_text(encoding="utf-8"))
