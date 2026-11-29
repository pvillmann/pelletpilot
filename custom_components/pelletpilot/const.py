"""Constants for the PelletPilot integration."""

DOMAIN = "pelletpilot"
DEFAULT_PORT = 8099
# Pages of the app whose controls become entities. Technician pages stay in the app.
ENTITY_PAGES = ("home", "fans", "brazier")
# Extra read-only values (diagnostics)
DIAGNOSTIC_VALUES = {
    "minutes_to_shutdown": ("min", "mdi:timer-sand"),
    "hours_total": ("h", "mdi:clock-outline"),
    "hours_to_service": ("h", "mdi:wrench-clock"),
    "ignitions": (None, "mdi:counter"),
    "firmware": (None, "mdi:chip"),
    "board_temperature": ("°C", "mdi:thermometer"),
}
# Temperature probes shown as normal measurements (name neutral: what NTC3 measures depends on the installation)
PROBE_VALUES = {"tank_temperature": "ntc3_temperature"}
RUNNING_STATES = {1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 31, 40, 41, 42, 43, 45, 46}
