"""Configuration: Home Assistant app options (/data/options.json) or environment variables."""

from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path


@dataclass
class Config:
    esp_host: str = ""
    esp_port: int = 6053
    esp_key: str = ""          # API encryption key of the ESP (from its ESPHome configuration)
    esp_password: str = ""     # legacy API password, usually empty
    demo: bool = False         # built-in demo stove instead of an ESP
    port: int = 8099           # web UI and API (ingress port in Home Assistant)
    technician_minutes: int = 15
    log_level: str = "info"
    data_dir: str = "/data"

    @classmethod
    def load(cls) -> "Config":
        cfg = cls()
        options = Path(os.environ.get("PELLETPILOT_OPTIONS", "/data/options.json"))
        if options.exists():
            for key, value in json.loads(options.read_text()).items():
                if hasattr(cfg, key) and value not in (None, ""):
                    setattr(cfg, key, value)
        for key in cfg.__dataclass_fields__:
            env = os.environ.get(f"PELLETPILOT_{key.upper()}")
            if env is not None:
                kind = type(getattr(cfg, key))
                setattr(cfg, key, env.lower() in ("1", "true", "yes") if kind is bool else kind(env))
        if not cfg.esp_host:
            cfg.demo = True
        return cfg
