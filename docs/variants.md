# Ways to use PelletPilot

[Deutsch](variants.de.md)

PelletPilot consists of building blocks. Which ones you need depends on how far you want to go.

```
 How the stove is reached (one of)          The hub                    In Home Assistant
 ─────────────────────────────────          ───────                    ─────────────────
 A  ESP firmware on the cloud module  ──┐
 B  MCZ "Wi-Fi Home" hotspot (as is)  ──┼──►  PelletPilot app  ──────►  PelletPilot integration
 C  MCZ cloud                         ──┘     (web UI, logic)           (+ dashboard card, later)

 A  ESP firmware on the cloud module  ─────────────────────────────►  ESPHome integration (stage 1)
```

## The variants

| # | Stove interface | App | Home Assistant gets | Status |
|---|---|---|---|---|
| 1 | **A** ESP firmware | – | ESPHome integration: the ESP's own entities | ✅ available ("stage 1") |
| 2 | **A** ESP firmware | ✅ | PelletPilot integration: everything from 1, plus pellets in kg, warnings, settings pages | ✅ available, **recommended** ("stage 2") |
| 3 | **B** MCZ Wi-Fi Home hotspot | ✅ | PelletPilot integration | 🛠 planned |
| 4 | **C** MCZ cloud | ✅ | PelletPilot integration | 🛠 planned, low priority |
| – | **B** hotspot, without the app | – | – | not part of PelletPilot. The community integration [hass-mcz-maestro](https://github.com/Aohzan/hass-mcz-maestro) talks to the hotspot directly. |
| – | **C** cloud, without the app | – | – | not part of PelletPilot (that is what the MCZ app does). |

**Why the integration always goes through the app:** the app knows the protocol, keeps the state, makes backups
and does the pellet bookkeeping. The integration only shows what the app knows. This keeps one place for the logic,
and the web UI and Home Assistant always agree. In Home Assistant OS the app is one click; elsewhere it is one
Docker container.

### A · ESP firmware (recommended)

The cloud module "WIFI2" in the stove gets new firmware once (USB adapter, about 30 minutes, see
[flashing](flashing.md)). After that, updates go over WiFi.

- Everything works, tested on a real stove.
- Changes arrive immediately (push), no polling.
- Dangerous commands are blocked by the ESP as well, not only by the app.
- The auger counter runs on the ESP and keeps counting while the network is down (information only; pellets in kg come from the hours per power level the stove counts itself).
- The ESP joins your home WiFi, nothing else changes at the stove.

### B · MCZ "Wi-Fi Home" hotspot (planned)

No hardware work: the stove's own local module (J3) stays as it is. A device with WiFi joins the stove's hotspot,
e.g. a Raspberry Pi (WiFi → stove, LAN → home network) running the app as a Docker container, or the WiFi of the
Home Assistant host.

- Expected: almost all functions, because the module passes the same commands through as the ESP does. Each command
  still has to be verified on a stove.
- Polling instead of push; the hotspot is known to drop regularly and allows one client at a time.
- Pellet consumption in kg expected: it comes from the hours per power level the stove counts itself (to be verified).

### C · MCZ cloud (planned)

No hardware at all, only the stove's serial number and MAC (as in the MCZ app). Data leaves the house, and it only
works while the MCZ servers do. The lowest-effort start, not the goal of the project.

## What each variant can do

| | 1 · ESP only | 2 · ESP + app | 3 · Hotspot + app ¹ | 4 · Cloud + app ¹ |
|---|:---:|:---:|:---:|:---:|
| Temperatures, state, alarms | ✅ | ✅ | ✅ | ✅ |
| On/off, set points, fans, regulation | ✅ | ✅ | ✅ | ✅ |
| Eco stop, sleep, chrono, season, antifreeze | partly | ✅ | ✅ | ✅ |
| System temperatures and hysteresis | ✅ | ✅ | ✅ | ✅ |
| Chrono week plan (painted in the web UI) | – | ✅ | ✅ | ✅ |
| Recipes, pellet sensor, burn pot cleaning | partly | ✅ | ✅ | ✅ |
| Technician menu (PIN): parameter pages, component test, database | – | ✅ | ✅ | ✅ |
| Backups before every change, diff, restore | – | ✅ | ✅ | ✅ |
| Web UI (sidebar, phone, desktop) | – | ✅ | ✅ | ✅ |
| Auger revolution counter | ✅ | ✅ | – | – |
| Pellets in kg: consumption, tank, since cleaning | do it yourself in HA | ✅ | ✅ | ✅ |
| Pellet warnings (limits in kg, optional level sensor) | – | ✅ | ✅ | ✅ |
| Live updates without polling | ✅ | ✅ | – | – |
| Dangerous commands also blocked in the module | ✅ | ✅ | – | – |
| Firmware updates over WiFi | ✅ | ✅ | – | – |
| No hardware work at the stove | – | – | ✅ | ✅ |
| Local, no internet | ✅ | ✅ | ✅ | – |

¹ planned; expected values, to be verified on a stove.

**Rule of the project:** with the app you never get less than without it. Everything the ESP gives Home Assistant
directly (variant 1) is also in the PelletPilot integration (variant 2). Verified on a real stove: 38 of 38 values
identical.

## Screenshots

The app's web UI, here with the built-in demo stove (the app starts with it when no stove is configured).

| Phone | | |
|---|---|---|
| ![Home](images/screenshots/mobile-home.png) | ![Pellets](images/screenshots/mobile-pellets.png) | ![Chrono](images/screenshots/mobile-chrono.png) |
| Home: flame, buffer ring, set points, tank | Pellets: tank, consumption, refill, warnings, calibration | Chrono: paint the week plan with T1–T3 |
| ![PIN](images/screenshots/mobile-pin.png) | | |
| Technician PIN (chosen on first use) | | |

Desktop (dark):

![Desktop home](images/screenshots/desktop-home.png)
![Parameter page](images/screenshots/desktop-parameters.png)
![Backup diff](images/screenshots/desktop-backup-diff.png)

Parameter pages of the technician menu, and the comparison of a backup with the current values before a restore.
