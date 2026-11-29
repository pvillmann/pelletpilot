<p align="center"><img src="pelletpilot/icon.svg" width="88" alt=""></p>
<h1 align="center">PelletPilot</h1>
<p align="center"><b>Your MCZ Maestro pellet stove in Home Assistant. Local, complete, without the MCZ cloud.</b></p>
<p align="center"><a href="README.de.md">Deutsch</a></p>

<p align="center"><img src="docs/images/screenshots/mobile-home.png" width="200" alt=""> <img src="docs/images/screenshots/mobile-pellets.png" width="200" alt=""> <img src="docs/images/screenshots/mobile-chrono.png" width="200" alt=""></p>

PelletPilot replaces the MCZ cloud with three small pieces that run in your own network:

```
 Stove mainboard ──serial── ESP (cloud module, new firmware) ──WiFi── PelletPilot app ── Home Assistant
                                                                       web UI in the sidebar
                                                                       + integration (entities)
```

| Piece | What it does |
|---|---|
| **ESP firmware** ([esphome/](esphome/)) | The cloud module "WIFI2" in the stove gets ESPHome. It only passes the serial protocol through. No new hardware in the stove. |
| **PelletPilot app** ([pelletpilot/](pelletpilot/)) | Home Assistant app (formerly "add-on") or plain Docker container. Talks to the ESP, knows the protocol, keeps backups, and brings its own web UI with everything the MCZ app can do, including the technician menu. |
| **Integration** ([custom_components/pelletpilot](custom_components/pelletpilot/)) | Install via HACS. Finds the app by itself and creates the everyday entities: on/off, set points, fans, temperatures, state, burn pot cleaning. |

## What you get

- **Everything the MCZ app can do**, as a web UI in the Home Assistant sidebar, on the phone as on the desktop,
  light and dark, German and English: on/off, set points, fans, chrono week plan, eco stop, sleep, recipes,
  auger load, burn pot cleaning, alarms, operating hours, versions.
- **Technician menu behind a PIN**: all parameter pages of the stove, component test, database (factory reset).
  The technician mode switches itself off after 15 minutes.
- **Automatic backups** before every parameter change, with a diff view and one-click restore.
- **Pellet reminder**: tank warnings from the calculated content and a ready-made blueprint for a phone notification.
- **Entities for automations**: the integration gives you `switch`, `number`, `select`, `sensor` and `button`
  entities, pushed live (no polling).
- **Safety in the ESP too**: dangerous commands (parameters, factory reset, component test) are refused by the
  ESP itself unless the technician mode is on. Writes are blocked for 20 s after a reboot.

## Which variant?

| | Stove interface | App | Status |
|---|---|---|---|
| **1** | ESP firmware on the stove's cloud module | – (ESPHome integration only) | ✅ available |
| **2** | ESP firmware | ✅ + PelletPilot integration | ✅ available, **recommended** |
| **3** | MCZ "Wi-Fi Home" hotspot, no hardware work | ✅ | 🛠 planned |
| **4** | MCZ cloud | ✅ | 🛠 planned |

With the app you never get less than without it (verified on a stove: 38 of 38 values identical), plus the web UI,
technician menu, backups and pellets in kg. Details, feature table and screenshots: **[docs/variants.md](docs/variants.md)**.

## Installation

1. **Flash the ESP** in the stove: [step-by-step guide](docs/flashing.md) (needs a USB-serial adapter and a
   3.3 V regulator, ~30 minutes).
2. **Install the app**: In Home Assistant go to *Settings → Apps → App store → ⋮ → Repositories* and add
   `https://github.com/pvillmann/pelletpilot`. Install **PelletPilot**, enter the IP address of the ESP and its
   API key under *Configuration*, start it. PelletPilot appears in the sidebar.
   No stove yet? Leave the address empty: the app starts with a simulated demo stove.
3. **Install the integration**: In HACS add `https://github.com/pvillmann/pelletpilot` as a custom repository
   (type *Integration*), install **PelletPilot**, restart Home Assistant. The stove is then offered under
   *Settings → Devices & services* (found automatically).

<details>
<summary>Without Home Assistant OS (Docker, LXC, Raspberry Pi)</summary>

```bash
git clone https://github.com/pvillmann/pelletpilot && cd pelletpilot
# edit docker-compose.yml: IP address and API key of the ESP
docker compose up -d
```

Open `http://<host>:8099`. The API token is in `data/settings.json` and in the web UI under *More*.
In Home Assistant add the integration manually: host of the Docker machine, port 8099, API token.
</details>

## Security

- **Inside Home Assistant** the web UI is only reachable through Home Assistant (ingress, admins only).
  Port 8099 is closed unless you open it.
- **Outside** every request needs the API token (`Authorization: Bearer …`).
- The **ESP API is encrypted** (Noise, 32-byte key). OTA updates are encrypted with the same key.
- The **technician PIN** is stored only as a salted hash (PBKDF2, 200 000 rounds).

Details: [docs/security.md](docs/security.md)

## Compatibility

Developed and tested on an MCZ hydro stove with an M°HYDRO 1.44 mainboard (firmware 1.10.10) and the WiFi board
"PANNEL EMERG. REV:08.21" (modules RemoteService 1.2.5 / WiFiHome 1.2.4). Other Maestro stoves with the same
WiFi board should work; the menus adapt to what the stove reports. Reports from other models are welcome.

## Background

- [docs/protocol.md](docs/protocol.md): the serial protocol, reverse engineered from the MCZ app
- [docs/parity.md](docs/parity.md): every function of the MCZ app and where to find it in PelletPilot
- [docs/variants.md](docs/variants.md): all variants, feature table, screenshots
- [docs/roadmap.md](docs/roadmap.md): planned work (hotspot and cloud as alternatives to the ESP, firmware updates from the app, dashboard card)

## Credits

The ESPHome component builds on [lexyan/mcz-maestro-esphome](https://github.com/lexyan/mcz-maestro-esphome),
the first protocol knowledge on
[Aohzan/hass-mcz-maestro](https://github.com/Aohzan/hass-mcz-maestro). Icons: [Material Design Icons](https://pictogrammers.com/library/mdi/) (Apache-2.0).

Not affiliated with MCZ Group S.p.A. "MCZ" and "Maestro" are trademarks of their owners.

License: [GPL-3.0](LICENSE)
