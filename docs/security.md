# Security

PelletPilot controls a heating appliance. These are the layers that protect it.

## Network paths

| Path | Protection |
|---|---|
| Browser → app (inside Home Assistant) | Home Assistant ingress. Only logged-in Home Assistant **administrators** see the panel. The app trusts ingress requests only when it runs as a Home Assistant app (`SUPERVISOR_TOKEN` set) **and** the request comes from the Supervisor (172.30.32.2). A forged `X-Ingress-Path` header from elsewhere is not enough. |
| Browser / integration → app (direct, port 8099) | API token, 256 bit, created on first start, stored in `/data/settings.json` (mode 0600). Compared in constant time. Port 8099 is not published in Home Assistant unless you set it under *Network*. |
| App → ESP | ESPHome native API with **Noise encryption** (32-byte pre-shared key). Without the key nobody in your WiFi can talk to the ESP. |
| Firmware updates | ESPHome OTA, encrypted with the API key. |

The app speaks plain HTTP. If you open port 8099 beyond your home network, put a reverse proxy with TLS in front of it
(or better: don't, use the Home Assistant app).

## Technician mode

- Parameter pages, raw commands, component test and database/factory reset need the technician mode.
- It is unlocked with a **PIN** of 4–8 digits that you choose on first use. Only a salted PBKDF2-SHA256 hash
  (200 000 rounds) is stored. Changing the PIN needs the current PIN.
- It switches itself off after the configured time (default 15 minutes) and when the app restarts.
- **The ESP enforces it too**: protected commands are refused by the firmware unless the technician mode is on
  there as well (it times out on its own and is off after every reboot). A bug or a stolen API token alone cannot
  send a factory reset.
- Everyday settings the MCZ app offers without a PIN (set points, fans, chrono, eco stop, recipes, …) are
  allowed without the technician mode, exactly as in the MCZ app.

## Backups

Before every parameter write the app reads the current values and saves them under `/data/backups` (the last 200).
Restores also take a backup first, so a restore can be undone.

## What PelletPilot does not do

- No connection to the internet, no telemetry, no cloud.
- No automatic writes on start: the ESP blocks all writes for 20 s after boot, the app writes only on request.

## Reporting a vulnerability

Please open a private security advisory on GitHub instead of a public issue.
