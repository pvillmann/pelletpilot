"""Constants for the PelletPilot integration."""

DOMAIN = "pelletpilot"
DEFAULT_PORT = 8099
# Pages of the app whose controls become entities. Technician pages stay in the app (PIN).
MAIN_PAGES = ("home", "fans", "brazier")
SETTING_PAGES = ("datetime", "sounds", "eco_stop", "sleep", "chrono", "season", "antifreeze",
                 "system_temperatures", "recipes", "pellet_sensor", "alarms")
# Not in Home Assistant on purpose: auger_load (feeds pellets / sends "off"), technician pages
ENTITY_PAGES = MAIN_PAGES + SETTING_PAGES

# Read-only values: key -> (source(s) in the app state, unit, icon, state class, diagnostic)
# Keys are the unique ids / translation keys; sources are paths in the app's data.
VALUES = {
    "state_code": ("info.state", None, "mdi:numeric", "measurement", False),
    "active_value": ("info.active_value", None, "mdi:weather-windy", "measurement", False),
    "active_setpoint": ("info.active_or_fume_rpm", None, "mdi:weather-windy", "measurement", False),
    "active_temperature": ("info.active_temperature", "°C", None, "measurement", True),
    "pump": ("info.pump_pwm", None, "mdi:pump", "measurement", False),
    "auger_rpm": ("info.auger_rpm", "rpm", "mdi:screw-lag", "measurement", False),
    "auger_rpm_set": ("info.auger_rpm_set", "rpm", "mdi:screw-lag", "measurement", True),
    "fume_fan_rpm": ("info.fume_fan_rpm", "rpm", "mdi:fan", "measurement", False),
    "power_level_actual": ("info.power_actual", None, "mdi:fire", "measurement", False),  # from the state code
    "board_temperature": ("info.board_temperature", "°C", None, "measurement", True),
    "minutes_to_shutdown": ("info.minutes_to_shutdown", "min", "mdi:timer-sand", "measurement", False),
    "hours_total": ("info.hours_total", "h", "mdi:clock-outline", "total_increasing", False),
    "hours_level_1": ("info.hours_power.0", "h", "mdi:clock-outline", "total_increasing", True),
    "hours_level_2": ("info.hours_power.1", "h", "mdi:clock-outline", "total_increasing", True),
    "hours_level_3": ("info.hours_power.2", "h", "mdi:clock-outline", "total_increasing", True),
    "hours_level_4": ("info.hours_power.3", "h", "mdi:clock-outline", "total_increasing", True),
    "hours_level_5": ("info.hours_power.4", "h", "mdi:clock-outline", "total_increasing", True),
    "hours_to_service": ("info.hours_to_service", "h", "mdi:wrench-clock", "measurement", False),
    "ignitions": ("info.ignitions", None, "mdi:counter", "total_increasing", False),
    "profile": ("info.profile", None, "mdi:tune", None, True),
    "database": ("info.database", None, "mdi:database", None, True),
    "pellet_sensor_code": ("info.pellet_sensor", None, "mdi:barrel", None, True),
    "firmware": ("info.firmware", None, "mdi:chip", None, True),
    # Optional WiFi room probes: created only for paired probes (see sensor.py)
    "wifi_probe_1": ("info.wifi_probes.0", "°C", "mdi:thermometer-bluetooth", "measurement", False),
    "wifi_probe_2": ("info.wifi_probes.1", "°C", "mdi:thermometer-bluetooth", "measurement", False),
    "wifi_probe_3": ("info.wifi_probes.2", "°C", "mdi:thermometer-bluetooth", "measurement", False),
    "stove_clock": ("info.clock", None, "mdi:clock", None, True),
    # Measured by the ESP itself (PelletPilot firmware names, then names of early German setups)
    "wifi_signal": (("esp.wifi_signal", "esp.wifi-signal", "esp.wlan_signal", "esp.wlan-signal"), "dBm", None, "measurement", True),
    "esp_uptime": (("esp.uptime", "esp.laufzeit"), "s", "mdi:timer-outline", "total_increasing", True),
    # Pellets (app bookkeeping on top of the ESP's auger counter)
    "auger_revolutions": ("pellets.revolutions", "rev", "mdi:screw-lag", "total_increasing", True),
    "pellets_total": ("pellets.total_kg", "kg", "mdi:grain", "total_increasing", False),
    "pellets_tank": ("pellets.tank_kg", "kg", "mdi:barrel", "measurement", False),
    "pellets_since_cleaning": ("pellets.since_cleaning_kg", "kg", "mdi:broom", "measurement", False),
    "pellets_suggested_rev_per_kg": ("pellets.suggested_rev_per_kg", None, "mdi:scale-balance", None, True),
}
# Temperature probes shown as normal measurements (name neutral: what NTC3 measures depends on the installation)
PROBE_VALUES = {"tank_temperature": "ntc3_temperature"}
RUNNING_STATES = {1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 31, 40, 41, 42, 43, 45, 46}
