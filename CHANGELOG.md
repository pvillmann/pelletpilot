# Changelog

## 0.3.0

- **Pellet consumption from the hours per power level** instead of the auger revolutions. The auger speed the
  stove reports is the set point of the current level, not a measurement: counting revolutions was only another
  weighting of the hours per level, and on a real stove one revolution at power 5 moves about 20 % more pellets
  than at power 1. Now: kg = hours at power 1–5 × kg/h per level + starts × kg per start (ignition + going out).
  The stove keeps these counters itself, so nothing is lost while the network is down. Starting values from a
  real hydro stove (22 sacks between two runs to empty): 1.02 / 1.66 / 2.30 / 2.94 / 3.58 kg/h, 0.41 kg per start.
- All six values are adjustable (web UI, Home Assistant number entities, `pelletpilot.pellet_configure`).
  Changes apply from then on; tank, total and "since cleaning" never jump.
- The level sensor suggests a **correction factor** for all values (was: revolutions per kg).
- Update from 0.2.x: tank content and "since cleaning" are carried over automatically. Auger revolutions are
  still counted and shown (information only). Sensor "Suggested calibration (rev/kg)" is replaced by
  "Suggested correction factor"; `pellet_configure` takes `kg_h_1`…`kg_h_5`, `kg_start`, `tank_kg`,
  `since_cleaning_kg`, `burnt` (removed: `rev_per_kg`, `refill_kg`, `refill_at`, `clean_at`).
- Works without the ESP's auger counter, so later also with the hotspot and cloud interfaces.

## 0.2.7

- Fix: the buffer hysteresis cells count in **whole degrees**, not half degrees (raw 20 = 20 K). 0.2.0–0.2.6
  showed half the value (10 K instead of 20 K) and would have written twice the value. Verified on a stove:
  three re-ignitions from standby at set point − 20 (47.5 °C at set point 68). Applies to the app and the ESP
  component (`puffer_hysteresis_down/up` back to 0–20 °C, step 1).

## 0.2.6

- WiFi room probes (MCZ accessory) only when paired: the page appears only with at least one probe, each probe
  only when paired; "paired but no connection" (raw 254) is shown as a hint instead of a wrong 127 °C.
  Home Assistant gets a temperature sensor per paired probe.

## 0.2.5

- Power level: the value the stove reports in its info frame is the *setting* for manual regulation ("P1–P5"),
  not the current level. "Power level (manual)" is only shown/usable with manual regulation (as in the MCZ app;
  in automatic regulation the stove ignores it), writes are refused otherwise. "Power level actual" now comes from
  the state code (heating at level 1–5, else 0); the home page shows that one.

## 0.2.4

- Only what the stove has: fans that are not fitted (e.g. ducted fans on a hydro stove) and the silent mode
  (if not supported) are hidden in the web UI and do not become Home Assistant entities, as in the MCZ app.
  Each fan only offers the speeds the stove allows (OFF/AUTO/min–max); the fan page disappears without fans.

## 0.2.3

- Web UI: the stove switch on the home page was invisible (no size outside flex rows).
- Browsers revalidate the UI files, so an update is visible without clearing the cache.
- Docs: all variants (ESP, ESP + app, hotspot, cloud) with a feature table and screenshots.

## 0.2.2

- Pellet warnings from the calculated tank content, with or without a level sensor: "Pellets low" (below the
  warning limit, or the sensor trips) and "Refill pellets now" (below the minimum). Limits in the app and as
  number entities in Home Assistant. No time forecast on purpose: consumption depends on weather and house.
- Blueprint "PelletPilot: pellet reminder" (notification to the phone).

## 0.2.1

- Optional pellet level sensor (MCZ accessory): state off / OK / running low like the MCZ app (10/11); event when
  the reserve is reached; optional correction of the tank estimate to the reserve; suggested calibration
  (revolutions per kg) from "refill → sensor trips". Not tested on a stove with the sensor yet.
- Pellets page in the web UI: tank, consumption, refill, cleaned, calibration, reserve; tank on the home page.
- "Pellets empty" is "Pellets running low" (the sensor is a reserve sensor).

## 0.2.0

- Two stages: the ESP firmware brings the everyday entities and the auger counter (stage 1); app + integration
  offer at least the same (stage 2). Verified on a real stove: 38 of 38 values identical.
- Pellets in kg in the app: auger counter from the ESP, counter resets carried over, refill/cleaning,
  calibration; services `pelletpilot.pellet_refill` and `pelletpilot.pellet_configure` (takeover of an existing count).
- Buffer hysteresis in °C: the cells count in half degrees (wrong, corrected in 0.2.7: whole degrees).
- Integration: about 90 entities (settings pages, operating data, alarms, pellets); probe NTC3 named neutrally.
- ESP firmware: encrypted OTA instead of a password.

## 0.1.0

First version.

- ESP firmware: bridge for the serial protocol, protected commands only in technician mode, write guard after boot.
- App: web UI with all functions of the MCZ app (home, fans, menus, chrono painter, technician pages, terminal),
  technician PIN, automatic backups with diff and restore, demo stove, Home Assistant ingress and discovery,
  standalone Docker.
- Integration: config flow (discovery or manual), live entities for everyday use, reauth.
