# Roadmap

Ideas and planned work. Each item becomes a GitHub issue once the repository is public.
The app is always the centre: everything talks to the stove through it.

```
                         ┌── Stove interface (choose one) ──┐
 Stove mainboard ── ... ─┤  A  original hotspot (J3), WiFi  ├── PelletPilot app ──┬── web UI (sidebar / browser)
                         │  B  ESP firmware on J5 (full)    │   (HA app / Docker) ├── integration → entities
                         │  C  MCZ cloud (no hardware)      │                     └── dashboard card
                         └──────────────────────────────────┘
```

## 1. Stove interfaces ("expansion stages")

All three paths carry the same text protocol (`C|<command>^`, see [protocol.md](protocol.md)). The modules in the
stove only pass it through. So the reachable feature set is nearly the same; what differs is effort, stability
and protection.

| | A · Hotspot (original firmware) | B · ESP firmware (recommended) | C · MCZ cloud |
|---|---|---|---|
| Hardware work | none | flash the cloud module once | none |
| What you need | a device with WiFi in range of the stove (Raspberry Pi: WiFi → stove hotspot, LAN → home network), or the Home Assistant host's own WiFi | USB-serial adapter + 3.3 V regulator for the first flash | internet, the stove's serial number and MAC (as in the MCZ app) |
| Features | expected: almost all (same commands as the MCZ app in local mode) — to be verified per command | all, tested | expected: almost all — to be verified |
| Live updates | polling | push from the ESP | polling via the cloud |
| Protection of dangerous commands | app only | app **and** ESP | app only |
| Stability | known weak spot: the J3 hotspot drops regularly; one client at a time | stable, in your own WiFi | depends on the MCZ servers |
| Local / private | yes | yes | no (the reason PelletPilot exists) |
| Firmware updates | — | OTA, later from the app | — |

### Issues

- [ ] **Transport A: direct WebSocket** `ws://192.168.120.1:81/` (`PING`/`PONG` keep-alive, reconnect, polling
      schedule). New `WebSocketTransport` next to `EspTransport`/`SimTransport`.
- [ ] **Transport A: guide for a Raspberry Pi bridge** (Docker, `wlan0` joins the stove hotspot, `eth0` to the
      home network, route only `192.168.120.0/24` via WiFi) and for the Home Assistant host's own WiFi.
- [ ] **Transport C: cloud** (socket.io `chiedo`/`rispondo` with serial number + MAC). Clear warning in the UI that
      data leaves the house. Optional, lowest priority.
- [ ] **Capabilities per transport**: the engine knows what a transport can do (push vs. polling, ESP-side
      protection, OTA) and the UI shows or hides features accordingly.
- [ ] **Verify every command per transport** on a real stove and record the result in [parity.md](parity.md).
- [ ] **Setup wizard in the app**: first start asks "How is your stove connected?" (demo / hotspot / ESP / cloud),
      finds the ESP by mDNS, tests the connection, explains the next step. No YAML for beginners.

## 2. ESP firmware

- [ ] **Firmware updates from the app**: prebuilt firmware per release (GitHub Releases + `manifest.json`).
      Option 1: the ESP fetches the update itself (ESPHome `update` / `ota: http_request`, button in the app).
      Option 2: the app pushes the binary with the ESPHome OTA protocol (password from the app options).
      Note: ESP8266 + HTTPS is tight on memory → prefer option 2 or HTTP from the app.
- [ ] **Prebuilt firmware without compiling**: WiFi via the fallback hotspot/captive portal or Improv, API key
      provisioned by the app. Then nobody needs ESPHome on their PC.
- [ ] **Flash in the browser** (ESP Web Tools / esptool-js): backup of the original firmware **and** flashing
      straight from a web page with Chrome/Edge and the USB adapter.
- [ ] Optional entities in the ESP firmware (for users without the app): kept out of the bridge firmware on
      purpose, offered as a second YAML.

## 3. App

- [x] Pellet consumption, tank level, refill, cleaning (0.2.0; from 0.3.0 from the hours per power level, adjustable kg/h per level and kg per start).
- [x] Optional pellet level sensor: running-low state, tank correction, suggested calibration (0.2.1).
- [ ] Verify the pellet level sensor on a stove that has one (values 0/10/11 from the MCZ app).
- [ ] Statistics per day/week in the web UI.
- [ ] Alarms as notifications (HA: event + repair issue; standalone: webhook / ntfy).
- [ ] History charts in the web UI (temperatures, power, state) without the HA recorder.
- [ ] Several stoves in one app.
- [ ] Diagnostics download (anonymised: no keys, no MAC, no serial) for bug reports.
- [ ] Units of database page 4 (times): verify on a stove, then make it writable.
- [ ] Adaptive mode value 1 is not representable yet.
- [ ] `docs/protocol.md` still links to the old `homeassistant/` folder.

## 4. Integration

- [ ] Configurable set of entities (hide what the stove does not have, e.g. sanitary water).
- [ ] `climate` entity for stoves where the room set point matters (not hydro).
- [ ] Services: `pelletpilot.send_command` (technician only), `pelletpilot.refresh`, `pelletpilot.backup`.
- [ ] Alarm event `pelletpilot_alarm` for automations.
- [ ] Diagnostics platform.

## 5. Dashboard card

- [ ] Lovelace card in this repository (HACS "dashboard"): flame, buffer ring, actual/set values, on/off with
      ignition lock, fans, burn pot state; tap opens the app. Auto-detects the PelletPilot entities.

## 6. Publishing

- [x] Public repository (29.11.2026).
- [ ] Prebuilt app images (ghcr.io) for aarch64/amd64, then `image:` back into `pelletpilot/config.yaml`
      (until then Home Assistant builds the image itself on install, about a minute).
- [ ] CI workflow (`.github/workflows/ci.yml` exists locally; pushing it needs a token with the `workflow` scope).
- [ ] Screenshots and a short video in the README.
- [ ] Submit to HACS default (integration + card) once stable.
