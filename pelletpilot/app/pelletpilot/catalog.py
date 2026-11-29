"""What the MCZ Maestro app can do, described as data.

The panel renders these pages, the entity platforms create entities from them and the
bridge executes their writes. Commands, cells and ranges come from the MCZ Maestro app
(see docs/app-protocol.md). Sources:

    info.<key>     information frame, keys of protocol.Info.as_dict()
    extra.<key>    extra frame (RecuperoParametriExtra|11), keys of protocol.EXTRA_FIELDS
    params.<key>   parameter frame (RecuperoParametri)

Writes:

    {"param": n, "scale": s}      WriteParametri|n|value*s
    {"cell": n, "bytes": b}       WriteBancaDati|n|b|hex(value)      technician
    {"diag": n}                   Diagnostica|n|value                technician
    {"command": "C|..."}          fixed command
"""

from __future__ import annotations

import json
from functools import cache
from pathlib import Path

DATA = Path(__file__).parent / "data"

ON_OFF = [{"value": 1, "label": {"de": "Ein", "en": "On"}}, {"value": 0, "label": {"de": "Aus", "en": "Off"}}]


def _l(de: str, en: str) -> dict:
    return {"de": de, "en": en}


def _temp(key, label, source, param, lo, hi, step=0.5):
    return {"id": key, "type": "number", "label": label, "source": source, "unit": "°C", "min": lo, "max": hi,
            "step": step, "write": {"param": param, "scale": 2}}


def _hyst(key, label, extra, cell, lo=0, hi=20, scale=1, unit="", entity_label=None):
    """Hysteresis cell. scale>1 would mean the cell counts in fractions of a degree (shown in K, written x scale).
    The buffer hysteresis cells count in whole degrees (raw 20 = 20 K, verified on a stove).
    Without a verified unit the raw value is shown without a unit."""
    return {"id": key, "type": "number", "label": label, "source": f"extra.{extra}", "unit": unit, "min": lo / scale,
            "max": hi / scale, "step": 1 / scale, "scale": scale, "write": {"cell": cell, "bytes": 1, "scale": scale},
            **({"entity_label": entity_label} if entity_label else {})}


FANS = [{"value": v, "label": _l(t, t)} for v, t in ((0, "OFF"), (1, "1"), (2, "2"), (3, "3"), (4, "4"), (5, "5"), (6, "AUTO"))]


def fan_options(fan: dict | None) -> list[dict]:
    """The speeds a fitted fan allows, as the MCZ app shows them: OFF and AUTO only if the stove permits them,
    levels between its min and max. Without parameters (not read yet) all options."""
    if not fan:
        return FANS
    lo, hi = fan.get("min") or 1, fan.get("max") or 5
    return [o for o in FANS if (o["value"] == 0 and fan.get("off")) or (o["value"] == 6 and fan.get("auto"))
            or lo <= o["value"] <= hi]

# --------------------------------------------------------------------------- pages
PAGES: dict[str, dict] = {
    "home": {
        "label": _l("Start", "Home"),
        "icon": "mdi:fireplace",
        "controls": [
            {"id": "state", "type": "state"},
            {"id": "power", "type": "toggle", "label": _l("Ofen", "Stove"), "source": "info.state",
             "on_states": "on", "write": {"param": 34, "on": 1, "off": 40}},
            {"id": "puffer_temperature", "type": "value", "label": _l("Puffer", "Buffer"), "source": "info.puffer_temperature", "unit": "°C"},
            {"id": "boiler_temperature", "type": "value", "label": _l("Kessel", "Boiler"), "source": "info.boiler_temperature", "unit": "°C"},
            {"id": "room_temperature", "type": "value", "label": _l("Raum", "Room"), "source": "info.room_temperature", "unit": "°C"},
            {"id": "fume_temperature", "type": "value", "label": _l("Abgas", "Flue gas"), "source": "info.fume_temperature", "unit": "°C"},
            _temp("puffer_setpoint", _l("Puffer Soll", "Buffer setpoint"), "info.puffer_setpoint", 52, 40, 80, 1),
            _temp("boiler_setpoint", _l("Kessel Soll", "Boiler setpoint"), "info.boiler_setpoint", 51, 5, 90, 1),
            _temp("tank_setpoint", _l("Boiler Soll (NTC 3)", "Tank setpoint (NTC 3)"), "info.tank_setpoint", 53, 20, 80, 1),
            _temp("sanitary_setpoint", _l("Warmwasser Soll", "Sanitary setpoint"), "info.sanitary_setpoint", 54, 20, 80, 1),
            _temp("room_setpoint", _l("Raum Soll", "Room setpoint"), "info.room_setpoint", 42, 5, 35),
            # "enabled_if": usable only in this state (here: manual regulation), unlike "available" (fitted or not).
            # The MCZ app hides the power setting in automatic regulation; the stove ignores it there.
            {"id": "power_level", "type": "number", "label": _l("Leistungsstufe (manuell)", "Power level (manual)"),
             "source": "info.power_level", "enabled_if": "info.manual_mode",
             "min": 1, "max": 5, "step": 1, "write": {"param": 36, "scale": 1, "offset": 10}},
            {"id": "auto_mode", "type": "select", "label": _l("Regelung", "Regulation"), "source": "info.auto_mode",
             "options": [{"value": 1, "label": _l("Auto", "Auto")}, {"value": 0, "label": _l("Manuell", "Manual")}],
             "write": {"param": 40}},
        ],
    },
    "fans": {
        "label": _l("Lüfter", "Fans"),
        "icon": "mdi:fan",
        "controls": [
            {"id": "fan_front", "type": "select", "label": _l("Frontlüfter", "Front fan"), "source": "info.fan_front", "options": FANS, "fan": 0, "available": "params.fans.0.fitted", "write": {"param": 37}},
            {"id": "fan_ducted_1", "type": "select", "label": _l("Kanalventilator 1", "Ducted fan 1"), "source": "info.fan_ducted_1", "options": FANS, "fan": 1, "available": "params.fans.1.fitted", "write": {"param": 38}},
            {"id": "fan_ducted_2", "type": "select", "label": _l("Kanalventilator 2", "Ducted fan 2"), "source": "info.fan_ducted_2", "options": FANS, "fan": 2, "available": "params.fans.2.fitted", "write": {"param": 39}},
            {"id": "silent_mode", "type": "toggle", "label": _l("Silent-Modus", "Silent mode"), "source": "info.silent_mode", "available": "params.silent_available", "write": {"param": 45, "on": 1, "off": 0}},
        ],
    },
    # ---------------------------------------------------------------- Grundeinstellung
    "datetime": {
        "label": _l("Datum/Uhrzeit", "Date/time"),
        "icon": "mdi:clock-edit",
        "controls": [
            {"id": "clock", "type": "value", "label": _l("Uhr des Ofens", "Stove clock"), "source": "info.clock"},
            {"id": "sync_time", "type": "button", "label": _l("Mit Home Assistant stellen", "Set from Home Assistant"), "entity_label": _l("Uhrzeit setzen", "Set stove clock"), "write": {"set_time": True}},
        ],
    },
    "units": {
        "label": _l("°C / °F", "°C / °F"),
        "icon": "mdi:temperature-celsius",
        "controls": [{"id": "fahrenheit", "type": "select", "label": _l("Einheit", "Unit"), "source": "info.fahrenheit",
                      "options": [{"value": 0, "label": _l("°C", "°C")}, {"value": 1, "label": _l("°F", "°F")}], "write": {"param": 49}}],
    },
    "board_inputs": {
        "label": _l("Eingänge Steuerkarte", "Board inputs"),
        "icon": "mdi:import",
        "controls": [
            {"id": "room_input", "type": "value", "label": _l("Raumeingang", "Room input"), "source": "extra.room_input"},
            {"id": "input_ntc2", "type": "value", "label": "NTC2", "source": "extra.input_ntc2"},
            {"id": "input_ntc3", "type": "value", "label": "NTC3", "source": "extra.input_ntc3"},
            {"id": "input_ntc4", "type": "value", "label": "NTC4", "source": "extra.input_ntc4"},
            {"id": "input_flow", "type": "value", "label": _l("Durchfluss", "Flow"), "source": "extra.input_flow"},
            {"id": "inputs_hint", "type": "hint", "label": _l(
                "Belegung der Eingänge ändern geht nur im Techniker-Modus (Datenbank-Zellen der Steuerkarte).",
                "Changing the input assignment needs the technician mode (board database cells).")},
        ],
    },
    "wifi_probe": {
        "label": _l("WiFi-Fühler", "WiFi probe"),
        "icon": "mdi:thermometer-bluetooth",
        "available": "info.wifi_probe_any",  # the page only exists when at least one probe is paired
        "controls": [
            *[c for n in range(3) for c in (
                {"id": f"probe_{n + 1}", "type": "value", "label": _l(f"Fühler {n + 1}", f"Probe {n + 1}"),
                 "source": f"info.wifi_probes.{n}", "unit": "°C", "available": f"info.wifi_probes_connected.{n}"},
                {"id": f"probe_{n + 1}_lost", "type": "hint", "danger": True,
                 "label": _l(f"Fühler {n + 1}: keine Verbindung (Batterie, Reichweite)", f"Probe {n + 1}: no connection (battery, range)"),
                 "available": f"info.wifi_probes_fitted.{n}", "unavailable_if": f"info.wifi_probes_connected.{n}"},
            )],
            {"id": "probe_interval", "type": "number", "available": "info.wifi_probe_any", "label": _l("Intervall", "Interval"), "source": "probes.interval", "unit": "min", "min": 1, "max": 30, "step": 1, "write": {"param": 110}},
            {"id": "probe_summer_interval", "type": "number", "available": "info.wifi_probe_any", "label": _l("Intervall Sommer", "Summer interval"), "source": "probes.summer_interval", "unit": "min", "min": 1, "max": 60, "step": 1, "write": {"param": 111}},
            {"id": "probe_offset", "type": "number", "available": "info.wifi_probe_any", "label": _l("Offset", "Offset"), "source": "probes.offset", "min": 0, "max": 255, "step": 1, "write": {"param": 144}},
        ],
    },
    "sounds": {
        "label": _l("Töne", "Sounds"),
        "icon": "mdi:volume-high",
        "controls": [{"id": "sounds", "type": "toggle", "label": _l("Töne", "Sounds"), "source": "info.sounds", "write": {"param": 50, "on": 1, "off": 0}}],
    },
    # ---------------------------------------------------------------- Funktionen
    "eco_stop": {
        "label": _l("Eco Stop", "Eco stop"),
        "icon": "mdi:leaf",
        "controls": [
            {"id": "eco_stop", "type": "toggle", "label": _l("Eco Stop", "Eco stop"), "source": "info.eco_stop", "write": {"param": 41, "on": 1, "off": 0}},
            {"id": "eco_stop_delay", "type": "number", "label": _l("Verzögerung", "Delay"), "entity_label": _l("Eco-Stop Verzögerung", "Eco stop delay"), "source": "extra.eco_stop_delay", "unit": "s", "min": 60, "max": 1800, "step": 60, "write": {"cell": 148, "bytes": 2}},
            _hyst("eco_stop_hysteresis_down", _l("Hysterese unten", "Hysteresis down"), "eco_stop_hysteresis_down", 294, hi=5, unit="K",
                  entity_label=_l("Eco-Stop Hysterese unten", "Eco stop hysteresis down")),
            _hyst("eco_stop_hysteresis_up", _l("Hysterese oben", "Hysteresis up"), "eco_stop_hysteresis_up", 295,
                  entity_label=_l("Eco-Stop Hysterese oben", "Eco stop hysteresis up")),
        ],
    },
    "sleep": {
        "label": _l("Sleep", "Sleep"),
        "icon": "mdi:sleep",
        "controls": [
            {"id": "sleep", "type": "number", "label": _l("Ausschalten in", "Switch off in"), "entity_label": _l("Sleep", "Sleep"), "source": "info.sleep", "unit": "min", "min": 0, "max": 1440, "step": 10, "write": {"param": 57}},
            {"id": "sleep_off", "type": "button", "label": _l("Sleep beenden", "Cancel sleep"), "write": {"param": 57, "value": 0}},
        ],
    },
    "chrono": {
        "label": _l("Chrono", "Chrono"),
        "icon": "mdi:calendar-clock",
        "controls": [
            {"id": "chrono", "type": "toggle", "label": _l("Chronothermostat", "Chronothermostat"), "source": "info.chrono", "write": {"param": 1111, "on": 1, "off": 0}},
            {"id": "chrono_t1", "type": "number", "label": "T1", "entity_label": "Chrono T1", "source": "chrono.t1", "unit": "°C", "min": 5, "max": 33, "step": 1, "write": {"param": 1108}},
            {"id": "chrono_t2", "type": "number", "label": "T2", "entity_label": "Chrono T2", "source": "chrono.t2", "unit": "°C", "min": 6, "max": 34, "step": 1, "write": {"param": 1109}},
            {"id": "chrono_t3", "type": "number", "label": "T3", "entity_label": "Chrono T3", "source": "chrono.t3", "unit": "°C", "min": 7, "max": 35, "step": 1, "write": {"param": 1110}},
            {"id": "chrono_week", "type": "chrono"},
        ],
    },
    # ---------------------------------------------------------------- Einstellungen
    "auger_load": {
        "label": _l("Schnecke aktivieren", "Load auger"),
        "icon": "mdi:screw-lag",
        "controls": [
            {"id": "auger_hint", "type": "hint", "label": _l(
                "Füllt Pellets in die Brennschale. Nur bei kaltem, ausgeschaltetem Ofen.",
                "Feeds pellets into the brazier. Only with the stove off and cold.")},
            {"id": "auger_on", "type": "button", "label": _l("Schnecke starten", "Start auger"), "write": {"param": 34, "value": 49}, "confirm": True},
            {"id": "auger_off", "type": "button", "label": _l("Stopp", "Stop"), "write": {"param": 34, "value": 0}},
        ],
    },
    "recipes": {
        "label": _l("Rezepturen", "Recipes"),
        "icon": "mdi:tune-variant",
        "controls": [
            {"id": "air_recipe", "type": "select", "label": _l("Rezept Luft", "Air recipe"), "source": "extra.air_recipe",
             "options": [{"value": i, "label": _l(f"{i - 2:+d}", f"{i - 2:+d}")} for i in range(5)], "write": {"cell": 459, "bytes": 1}},
            {"id": "pellet_recipe", "type": "select", "label": _l("Rezept Pellet", "Pellet recipe"), "source": "extra.pellet_recipe",
             "options": [{"value": i, "label": _l(f"{i - 3:+d}", f"{i - 3:+d}")} for i in range(7)], "write": {"cell": 460, "bytes": 1}},
            {"id": "adaptive", "type": "select", "label": _l("Adaptiver Modus", "Adaptive mode"), "source": "info.profile",
             "available": "params.adaptive_available",
             "options": [{"value": 10, "label": _l("Ein", "On")}, {"value": 0, "label": _l("Aus", "Off")}], "write": {"param": 149}},
        ],
    },
    "season": {
        "label": _l("Sommer / Winter", "Summer / winter"),
        "icon": "mdi:sun-snowflake-variant",
        "controls": [{"id": "summer_mode", "type": "select", "label": _l("Betrieb", "Mode"), "entity_label": _l("Sommer/Winter", "Summer/winter"), "source": "info.summer_mode",
                      "options": [{"value": 0, "label": _l("Winter", "Winter")}, {"value": 1, "label": _l("Sommer", "Summer")}], "write": {"param": 58}}],
    },
    "pellet_sensor": {
        "label": _l("Pellet-Sensor", "Pellet sensor"),
        "icon": "mdi:grain",
        "controls": [
            {"id": "pellet_sensor_hint", "type": "hint", "label": _l(
                "Füllstandsensor im Tank (Zubehör von MCZ). Meldet, wenn die Pellets fast aufgebraucht sind. Ohne Sensor ausgeschaltet lassen.",
                "Level sensor in the tank (MCZ accessory). Reports when the pellets are running low. Leave off without a sensor.")},
            {"id": "pellet_sensor", "type": "toggle", "label": _l("Pellet-Sensor", "Pellet sensor"), "source": "info.pellet_sensor", "write": {"param": 148, "on": 1, "off": 0}},
            {"id": "pellet_level", "type": "value", "label": _l("Füllstand laut Sensor", "Level by sensor"), "source": "pellets.sensor",
             "map": {"off": _l("Sensor aus", "Sensor off"), "ok": _l("OK", "OK"), "low": _l("Pellets fast aufgebraucht", "Pellets running low")}},
        ],
    },
    "brazier": {
        "label": _l("Brennschale reinigen", "Brazier cleaning"),
        "icon": "mdi:fire-circle",
        "controls": [
            {"id": "brazier", "type": "brazier"},
            {"id": "brazier_hint", "type": "hint", "label": _l(
                "Nur für MATIC-Öfen mit motorisierter Brennschale. Die Schale öffnet und schließt sich einmal.",
                "Only for MATIC stoves with a motorised brazier. It opens and closes once.")},
            {"id": "brazier_cleaning", "type": "button", "label": _l("Reinigung starten", "Start cleaning"), "write": {"param": 151, "value": 1}, "confirm": True},
        ],
    },
    "antifreeze": {
        "label": _l("Frostschutz", "Antifreeze"),
        "icon": "mdi:snowflake-alert",
        "controls": [{"id": "antifreeze", "type": "toggle", "label": _l("Frostschutz", "Antifreeze"), "source": "info.antifreeze", "write": {"param": 154, "on": 1, "off": 0}}],
    },
    "system_temperatures": {
        "label": _l("T. Anlage", "System temperatures"),
        "icon": "mdi:thermometer-lines",
        "controls": [
            {"id": "boiler_off_temperature", "type": "number", "label": _l("Kessel aus ab", "Boiler off at"), "source": "extra.boiler_off_temperature", "unit": "°C", "min": 45, "max": 86, "step": 1, "write": {"cell": 515, "bytes": 1}},
            {"id": "boiler_on_temperature", "type": "number", "label": _l("Kessel ein ab", "Boiler on at"), "source": "extra.boiler_on_temperature", "unit": "°C", "min": 45, "max": 81, "step": 1, "write": {"cell": 516, "bytes": 1}},
            {"id": "pump_on_temperature", "type": "number", "label": _l("Umwälzpumpe ein ab", "Pump on at"), "source": "extra.pump_on_temperature", "unit": "°C", "min": 45, "max": 75, "step": 1, "write": {"cell": 517, "bytes": 1}},
            _hyst("room_hysteresis_down", _l("Raum Hysterese unten", "Room hysteresis down"), "room_hysteresis_down", 288),
            _hyst("room_hysteresis_up", _l("Raum Hysterese oben", "Room hysteresis up"), "room_hysteresis_up", 289),
            _hyst("boiler_hysteresis_down", _l("Kessel Hysterese unten", "Boiler hysteresis down"), "boiler_hysteresis_down", 296),
            _hyst("boiler_hysteresis_up", _l("Kessel Hysterese oben", "Boiler hysteresis up"), "boiler_hysteresis_up", 297),
            _hyst("puffer_hysteresis_down", _l("Puffer Hysterese unten", "Buffer hysteresis down"), "puffer_hysteresis_down", 298, unit="K"),
            _hyst("puffer_hysteresis_up", _l("Puffer Hysterese oben", "Buffer hysteresis up"), "puffer_hysteresis_up", 299, unit="K"),
            _hyst("tank_hysteresis_down", _l("Boiler Hysterese unten", "Tank hysteresis down"), "tank_hysteresis_down", 300),
            _hyst("tank_hysteresis_up", _l("Boiler Hysterese oben", "Tank hysteresis up"), "tank_hysteresis_up", 301),
        ],
    },
    "outputs": {
        "label": _l("Ausgänge Steuerkarte", "Board outputs"),
        "icon": "mdi:export",
        "technician": True,
        "controls": [
            {"id": "relay_aux", "type": "number", "label": _l("Relais AUX (Funktion)", "Relay AUX (function)"), "source": "extra.relay_aux", "min": 0, "max": 255, "step": 1, "write": {"cell": 365, "bytes": 1}},
            {"id": "output_temperature_threshold", "type": "number", "label": _l("Schwelle Ausgang", "Output threshold"), "source": "extra.output_temperature_threshold", "unit": "°C", "min": 50, "max": 80, "step": 1, "write": {"cell": 583, "bytes": 1}},
        ],
    },
    # ---------------------------------------------------------------- Tech-Menü
    "active": {
        "label": _l("Active ON/OFF", "Active ON/OFF"),
        "icon": "mdi:sine-wave",
        "technician": True,
        "controls": [
            {"id": "active_mode", "type": "toggle", "label": _l("Active", "Active"), "source": "info.active_mode", "write": {"param": 35, "on": 1, "off": 0}},
            {"id": "active_value", "type": "value", "label": _l("Active-Wert", "Active value"), "source": "info.active_value"},
            {"id": "active_temperature", "type": "value", "label": _l("Active-Temperatur", "Active temperature"), "source": "info.active_temperature", "unit": "°C"},
            {"id": "active_reset", "type": "button", "label": _l("Active zurücksetzen", "Reset Active"), "write": {"param": 2, "value": 255}, "confirm": True},
        ],
    },
    "diagnostics": {
        "label": _l("Bauteiltest", "Component test"),
        "icon": "mdi:test-tube",
        "technician": True,
        "danger": True,
        "controls": [
            {"id": "diag_hint", "type": "hint", "danger": True, "label": _l(
                "Steuert Gebläse, Schnecke, Zünder, Pumpe und Ventil direkt an. Nur bei ausgeschaltetem, kaltem Ofen und wenn du davor stehst. Danach Diagnose beenden.",
                "Drives fans, auger, igniter, pump and valve directly. Only with the stove off and cold and while you stand in front of it. End the test afterwards.")},
            {"id": "diag_on", "type": "button", "label": _l("Diagnose starten", "Start test"), "write": {"diag": 100, "value": 1}, "confirm": True},
            {"id": "diag_off", "type": "button", "label": _l("Diagnose beenden", "End test"), "write": {"diag": 100, "value": 0}},
            {"id": "diag_fume", "type": "number", "label": _l("Abgasgebläse U/min", "Flue fan rpm"), "source": "info.fume_fan_rpm", "min": 0, "max": 3000, "step": 50, "write": {"diag": 0}},
            {"id": "diag_auger", "type": "number", "label": _l("Schnecke U/min", "Auger rpm"), "source": "info.auger_rpm", "min": 0, "max": 4000, "step": 50, "write": {"diag": 1}},
            {"id": "diag_active", "type": "number", "label": "Active", "source": "info.active_value", "min": 0, "max": 500, "step": 10, "write": {"diag": 6}},
            {"id": "diag_igniter", "type": "toggle", "label": _l("Zünder", "Igniter"), "source": "info.igniter", "write": {"diag": 2, "on": 1, "off": 0}},
            {"id": "diag_fan_front", "type": "number", "label": _l("Frontlüfter %", "Front fan %"), "min": 0, "max": 100, "step": 10, "write": {"diag": 3}},
            {"id": "diag_fan_1", "type": "number", "label": _l("Kanal 1 %", "Ducted 1 %"), "min": 0, "max": 100, "step": 10, "write": {"diag": 4}},
            {"id": "diag_fan_2", "type": "number", "label": _l("Kanal 2 %", "Ducted 2 %"), "min": 0, "max": 100, "step": 10, "write": {"diag": 5}},
            {"id": "diag_pump", "type": "number", "label": _l("Pumpe %", "Pump %"), "source": "info.pump_pwm", "min": 0, "max": 100, "step": 10, "write": {"diag": 8}},
            {"id": "diag_valve", "type": "select", "label": _l("3-Wege-Ventil", "3-way valve"), "source": "info.valve_3way",
             "options": [{"value": 0, "label": _l("Heizung", "Heating")}, {"value": 1, "label": _l("Warmwasser", "Hot water")}], "write": {"diag": 9}},
        ],
    },
    # Selecting a database is WriteParametri|46|<number>: it loads the factory values of
    # that database, the same command as the factory reset of the app
    "database": {
        "label": _l("Datenbank wählen", "Select database"),
        "icon": "mdi:database-cog",
        "technician": True,
        "danger": True,
        "controls": [{"id": "database", "type": "database"}],
    },
    "factory_reset": {
        "label": _l("Reset zu Werkseinstellung", "Factory reset"),
        "icon": "mdi:restore-alert",
        "technician": True,
        "danger": True,
        "controls": [
            {"id": "factory_hint", "type": "hint", "danger": True, "label": _l(
                "Setzt alle Parameter der gewählten Datenbank auf Werkseinstellung. Rezepte, Hysteresen und eigene Werte gehen verloren.",
                "Resets every parameter of the selected database. Recipes, hysteresis and own values are lost.")},
            {"id": "factory_reset", "type": "button", "label": _l("Werkseinstellung laden", "Load factory settings"), "write": {"param": 46, "value_from": "info.database"}, "confirm": True, "danger": True},
        ],
    },
    "service": {
        "label": _l("Reset Service-Stunden", "Reset service hours"),
        "icon": "mdi:wrench-clock",
        "technician": True,
        "controls": [
            {"id": "hours_to_service", "type": "value", "label": _l("Stunden bis Service", "Hours to service"), "source": "info.hours_to_service", "unit": "h"},
            {"id": "service_reset", "type": "button", "label": _l("Service-Zähler zurücksetzen", "Reset service counter"), "write": {"param": 43, "value": 0}, "confirm": True},
        ],
    },
    "alarms": {
        "label": _l("Letzte Alarme", "Last alarms"),
        "icon": "mdi:alarm-light",
        "controls": [
            {"id": "alarms", "type": "alarms"},
            {"id": "alarm_reset", "type": "button", "label": _l("Alarm quittieren", "Reset alarm"), "write": {"param": 1, "value": 255}},
        ],
    },
    "hours": {
        "label": _l("Betriebsstunden", "Operating hours"),
        "icon": "mdi:timer-outline",
        "controls": [
            {"id": "hours_total", "type": "value", "label": _l("Gesamt", "Total"), "source": "info.hours_total", "unit": "h"},
            *[{"id": f"hours_power_{n}", "type": "value", "label": _l(f"Leistung {n}", f"Power {n}"), "source": f"info.hours_power.{n - 1}", "unit": "h"} for n in range(1, 6)],
            {"id": "ignitions", "type": "value", "label": _l("Zündungen", "Ignitions"), "source": "info.ignitions"},
            {"id": "minutes_to_shutdown", "type": "value", "label": _l("Minuten bis Abschaltung", "Minutes to shutdown"), "source": "info.minutes_to_shutdown", "unit": "min"},
        ],
    },
    "versions": {
        "label": _l("Software-Versionen", "Software versions"),
        "icon": "mdi:chip",
        "controls": [{"id": "versions", "type": "versions"}],
    },
    "info": {
        "label": _l("Info", "Info"),
        "icon": "mdi:information-outline",
        "controls": [{"id": "info_table", "type": "info"}],
    },
    "terminal": {
        "label": _l("Terminal", "Terminal"),
        "icon": "mdi:console",
        "technician": True,
        "danger": True,
        "controls": [{"id": "terminal", "type": "terminal"}],
    },
}

# Database pages of the "Parameter" menu, generated from the app (data/maestro_spec.json)
PARAMETER_PAGE_ICONS = {2: "mdi:fan", 3: "mdi:screw-lag", 4: "mdi:timer-cog", 5: "mdi:thermometer-high", 6: "mdi:sine-wave", 8: "mdi:fan-chevron-up"}
PARAMETER_PAGE_LABELS = {
    2: _l("Abgasgebläse", "Flue fan"), 3: _l("Förderschnecke", "Auger"), 4: _l("Zeiten", "Times"),
    5: _l("Temperaturen", "Temperatures"), 6: _l("Active+ Werte", "Active+ values"), 8: _l("Raumlüfter", "Room fans"),
}
# The app divides page 4 by 1000 when reading but writes the input unscaled: the unit is not
# clear, so the page stays read-only until verified on a stove.
READ_ONLY_PAGES = {4}

# Menu tree, as in the app (settings menu) plus home and fans
MENU = [
    {"id": "home", "page": "home"},
    {"id": "fans", "page": "fans"},
    {"id": "setbase", "label": _l("Grundeinstellung", "Basic settings"), "icon": "mdi:cog",
     "items": ["datetime", "units", "board_inputs", "wifi_probe", "sounds"]},
    {"id": "functions", "label": _l("Funktionen", "Functions"), "icon": "mdi:star-cog",
     "items": ["eco_stop", "sleep", "chrono"]},
    {"id": "settings", "label": _l("Einstellungen", "Settings"), "icon": "mdi:tune",
     "items": ["auger_load", "recipes", "season", "pellet_sensor", "brazier", "system_temperatures", "antifreeze"]},
    {"id": "technician", "label": _l("Tech. Menü", "Technician menu"), "icon": "mdi:account-hard-hat", "technician": True,
     "items": ["parameters", "active", "system_temperatures", "outputs", "diagnostics", "database", "factory_reset",
               "service", "alarms", "hours", "terminal"]},
    {"id": "versions", "page": "versions"},
    {"id": "info", "page": "info"},
]


@cache
def app_spec() -> dict:
    return json.loads((DATA / "maestro_spec.json").read_text(encoding="utf-8"))


@cache
def states() -> dict[int, dict]:
    return {int(k): v for k, v in json.loads((DATA / "states.json").read_text(encoding="utf-8")).items()}


@cache
def parameter_pages() -> dict[int, dict]:
    """Database pages: {page: {label, icon, read_only, divisor, fields: [...]}}."""
    out = {}
    for key, page in app_spec()["db_pages"].items():
        number = int(key)
        out[number] = {
            "label": PARAMETER_PAGE_LABELS.get(number, page.get("title", {})),
            "icon": PARAMETER_PAGE_ICONS.get(number, "mdi:database"),
            "read_only": number in READ_ONLY_PAGES,
            "divisor": page.get("divisor", 1),
            "fields": page["fields"],
        }
    return out


@cache
def catalog() -> dict:
    """Everything the panel needs to draw the app (read once, then cached)."""
    return {"menu": MENU, "pages": PAGES, "parameter_pages": parameter_pages(), "states": states()}


def is_technician_write(write: dict) -> bool:
    """Same rule as the ESP bridge: the component test, most database cells and a few
    parameters need the technician mode. The user cells of the app do not."""
    from .protocol import USER_CELLS

    if "diag" in write:
        return True
    if "cell" in write:
        return write["cell"] not in USER_CELLS
    return write.get("param") in (0, 46, 55)
