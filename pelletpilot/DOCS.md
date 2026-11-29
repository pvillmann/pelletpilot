# PelletPilot

Local control of MCZ Maestro pellet stoves. The app talks to the ESP in the stove and shows a web UI in the
sidebar with everything the MCZ app can do, including the technician menu.

## Configuration

| Option | Meaning |
|---|---|
| **ESP address** | IP address or host name of the ESP in the stove. Empty = demo mode with a simulated stove. |
| **ESP API encryption key** | The `api: encryption: key:` from the ESP's ESPHome configuration. |
| ESP API port / password | Only if you changed them. Usually leave empty. |
| **Technician mode (minutes)** | The technician mode turns itself off after this time. |

How to put the firmware on the ESP: [flashing guide](https://github.com/pvillmann/pelletpilot/blob/main/docs/flashing.md).

## Home Assistant entities

Install the **PelletPilot** integration from HACS. Home Assistant then finds this app by itself
(*Settings → Devices & services → Discovered*).

## Technician menu

The first time you open a technician page you choose a PIN (4–8 digits). It protects parameters, component test
and factory reset. Before every parameter change the app makes a backup (*Technician → Backups*).

## Access outside Home Assistant

Under *Network* you can publish port 8099. Every request then needs the API token
(shown in the web UI under *More*).
