# Changelog

## 0.2.0

- Two stages: the ESP firmware brings the everyday entities and the auger counter (stage 1); app + integration
  offer at least the same (stage 2). Verified on a real stove: 38 of 38 values identical.
- Pellets in kg in the app: auger counter from the ESP, counter resets carried over, refill/cleaning,
  calibration; services `pelletpilot.pellet_refill` and `pelletpilot.pellet_configure` (takeover of an existing count).
- Buffer hysteresis in °C: the cells count in half degrees (verified by measurements on a stove).
- Integration: about 90 entities (settings pages, operating data, alarms, pellets); probe NTC3 named neutrally.
- ESP firmware: encrypted OTA instead of a password.

## 0.1.0

First version.

- ESP firmware: bridge for the serial protocol, protected commands only in technician mode, write guard after boot.
- App: web UI with all functions of the MCZ app (home, fans, menus, chrono painter, technician pages, terminal),
  technician PIN, automatic backups with diff and restore, demo stove, Home Assistant ingress and discovery,
  standalone Docker.
- Integration: config flow (discovery or manual), live entities for everyday use, reauth.
