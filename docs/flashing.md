# Flashing the ESP in the stove

[Deutsch](flashing.de.md)

PelletPilot needs an ESP in the stove that passes the serial protocol of the mainboard on to your WiFi.
You **do not need a new chip**: the WiFi board of Maestro stoves carries two ESP8266 modules. One of them, the
**cloud module "WIFI2" (J5)**, gets new firmware. The other one (J3, the hotspot for the MCZ app in local mode)
stays as it is.

> ⚠️ **At your own risk.** This is a heating appliance. Stove off, let it cool down, **unplug it**.
> With the backup from step 4 you can always go back to the original firmware. Afterwards the MCZ cloud app
> no longer works; the stove's own display works as before.

## What you need

| Part | Note |
|---|---|
| USB-serial adapter with **3.3 V levels** | e.g. an FT232RL or CP2102 board. If it has a jumper, set it to **3.3V**, otherwise the ESP gets 5 V on RX. |
| **3.3 V fixed voltage regulator** (AMS1117-3.3 module) | The ESP draws peaks above 300 mA when WiFi starts. The 3.3 V pin of most USB adapters gives ~50 mA, which is not enough. Feed the regulator from the adapter's 5 V. |
| 5–6 jumper wires, one jumper | |
| Soldering iron or a fine probe | for the 3.3 V supply at a via, see below |
| Multimeter | to check 3.3 V and GND before connecting anything |
| PC with [esptool](https://docs.espressif.com/projects/esptool/) and [ESPHome](https://esphome.io) | `pipx install esptool esphome` |

## 1. Remove the WiFi board

1. Unplug the stove.
2. The WiFi board sits behind the small "maestro / wi-fi" strip (button and two LEDs) at the back, in a black
   plastic holder. A grey ribbon cable (red wire = pin 1) is plugged into a latched 2×10 box header.
3. Unplug the ribbon, take the board out of the holder (2 screws at the top, clips at the bottom).

The board carries two Espressif modules (ESP-WROOM-02D): **J5 "WIFI2"** = cloud module (this one gets flashed)
and **J3 "WIFI1"** = local hotspot.

## 2. Find the contacts

![Connector](images/Connecteur.png)

| What | Where |
|---|---|
| **Pin 1** of the 2×10 header | at the end near J5 and the LEDs D3/D4 |
| **Pin 3 = TX** of the cloud module | same row as pin 1, one position further |
| **Pin 4 = RX** | opposite pin 3 |
| **Pin 5 = GND** | same row as pins 1 and 3. Check: continuity to the metal shield of J5 |
| **3.3 V "WiFi Cloud"** | via between C6 and the large light-brown capacitor next to the "C10" print |
| **GND/GPIO0** | 2-pin header next to the "R0A" print |

![3.3 V via](images/vias-3v3-esp.png) ![GPIO0](images/GPIO0.png)

**Measure before connecting:** the 3.3 V via must have continuity to pin 1 of J5 (the 3V3 pad next to the antenna)
and **no** continuity to GND.

> Do **not** use the +5 V on the ribbon header: the mainboard switches the two ESPs on one after the other
> through transistors. The via feeds only the cloud module directly.

## 3. Wiring

```
USB adapter          AMS1117 regulator       WiFi board
  5V  ─────────────── IN
  GND ─────────────── GND ────────────────── pin 5 (GND)
                      OUT (3.3 V) ────────── via "WiFi Cloud"
  TXD ─────────────────────────────────────── pin 4 (RX)
  RXD ─────────────────────────────────────── pin 3 (TX)
                                              jumper on R0A (GPIO0 → GND = flash mode)
```

- TX and RX are **crossed**.
- All parts need a **common ground**.
- Measure the regulator output before connecting: **3.3 V**.

## 4. Back up the original

Connect the regulator output last, so the ESP starts in flash mode. Then:

```bash
esptool --port /dev/ttyUSB0 flash-id
esptool --port /dev/ttyUSB0 read-flash 0 ALL backup-wifi2.img
```

- Expected: ESP8266EX, 2 MB flash. Read the backup **twice** and compare the checksums (`sha256sum`).
- Keep the backup safe. It may contain your old WiFi password in plain text.
- The ESP restarts after every esptool command. Unplug the 3.3 V briefly, or add
  `--before no-reset-no-sync --after no-reset-stub` to the commands.
- On Linux you need access to the port: add your user to the `dialout` group, or use `sg dialout -c 'esptool …'`.

## 5. Flash the PelletPilot firmware

1. Copy `esphome/pelletpilot-esp.yaml` and `esphome/secrets.example.yaml` from this repository.
   Rename `secrets.example.yaml` to `secrets.yaml` and fill it in (WiFi, API key from `openssl rand -base64 32`).
2. Build and flash:

```bash
esphome run pelletpilot-esp.yaml --device /dev/ttyUSB0
```

3. Remove the jumper from R0A, unplug the 3.3 V briefly: the ESP starts normally and joins your WiFi.
   Your router or `esphome logs pelletpilot-esp.yaml` shows its IP address.
4. Tip: give the ESP a **fixed IP address** in your router (DHCP reservation).

> The firmware prints nothing on the serial port, because it belongs to the stove. From now on, logs and
> updates go over WiFi (`esphome logs`, `esphome run` via OTA).

## 6. Put it back

1. Remove the wire from the via, remove the jumper.
2. Board back into the holder, plug in the ribbon (red wire = pin 1), plug in the stove.
3. After ~20 s the ESP polls the mainboard every 15 s.

> ⚠️ **Check the stove's set points after reassembly.** In one test the buffer set point was at its minimum
> (40 °C) afterwards, so the stove did not ignite.

## 7. Connect PelletPilot

In the PelletPilot app, under *Configuration*, enter the ESP's IP address and the API key. Done.

## Back to the original firmware

Remove the board, jumper on R0A, 3.3 V to the via, then:

```bash
esptool --port /dev/ttyUSB0 write-flash --flash-mode dout --flash-size 2MB 0x0 backup-wifi2.img
```

## Troubleshooting

| Problem | Cause |
|---|---|
| `esptool` finds no chip | TX/RX swapped, jumper missing, 3.3 V missing or collapsing (regulator too weak), no common ground |
| ESP keeps restarting | supply too weak: use a separate 3.3 V regulator, not the adapter's pin |
| ESP does not join WiFi, fallback hotspot appears | your router had blocked the old cloud module (same MAC address). Remove the block; mesh/controller systems may need a "force provision" afterwards. |
| App shows "No connection to the stove" while the ESP is online | ribbon reversed or not latched; stove has no power |

Pictures: from [lexyan/mcz-maestro-esphome](https://github.com/lexyan/mcz-maestro-esphome) (GPL-3.0).
