# ESP im Ofen flashen

[English](flashing.md)

PelletPilot braucht einen ESP im Ofen, der das serielle Protokoll der Hauptplatine ins WLAN weiterreicht.
Dafür musst du **keinen neuen Chip einbauen**: Die WiFi-Platine der Maestro-Öfen trägt zwei ESP8266-Module.
Eines davon, das **Cloud-Modul „WIFI2“ (J5)**, bekommt eine neue Firmware. Das andere Modul (J3, der Hotspot
für die MCZ-App im lokalen Modus) bleibt unverändert.

> ⚠️ **Auf eigene Gefahr.** Du arbeitest an einem Heizgerät. Ofen aus, abkühlen lassen, **Netzstecker ziehen**.
> Mit dem Backup aus Schritt 4 kannst du jederzeit zur Original-Firmware zurück. Danach funktioniert die
> MCZ-Cloud-App nicht mehr, die Bedienung am Ofen-Display bleibt unverändert.

## Was du brauchst

| Teil | Hinweis |
|---|---|
| USB-Seriell-Adapter mit **3,3-V-Pegel** | z. B. FT232RL- oder CP2102-Modul. Bei Adaptern mit Steckbrücke: auf **3.3V** stellen, sonst bekommt der ESP 5 V auf RX. |
| **3,3-V-Festspannungsregler** (Modul mit AMS1117-3.3) | Der ESP zieht beim WLAN-Start Spitzen von über 300 mA. Der 3,3-V-Pin der meisten USB-Adapter liefert nur ~50 mA, das reicht nicht. Den Regler speist du mit den 5 V vom Adapter. |
| 5–6 Dupont-Kabel (Buchse/Stecker), ein Jumper | |
| Lötkolben oder eine feine Prüfspitze | Für die 3,3-V-Versorgung an einer Durchkontaktierung („Via“), siehe unten |
| Multimeter | Zum Prüfen von 3,3 V und GND, bevor du etwas anschließt |
| PC mit [esptool](https://docs.espressif.com/projects/esptool/) und [ESPHome](https://esphome.io) | `pipx install esptool esphome` |

## 1. WiFi-Platine ausbauen

1. Netzstecker ziehen.
2. Die WiFi-Platine sitzt hinter der kleinen Leiste „maestro / wi-fi“ (Taster und zwei LEDs) an der Rückseite,
   in einem schwarzen Kunststoffhalter. Ein graues Flachbandkabel (rote Ader = Pin 1) steckt in einem
   2×10-Wannenstecker mit Verriegelung.
3. Flachband abziehen, Platine aus dem Halter nehmen (oben 2 Schrauben, unten Rastnasen).

Auf der Platine siehst du zwei Espressif-Module (ESP-WROOM-02D): **J5 „WIFI2“** = Cloud-Modul (das flashen wir)
und **J3 „WIFI1“** = lokaler Hotspot.

## 2. Anschlüsse finden

![Stecker](images/Connecteur.png)

| Was | Wo |
|---|---|
| **Pin 1** der 2×10-Leiste | am Ende bei J5 und den LEDs D3/D4 |
| **Pin 3 = TX** des Cloud-Moduls | gleiche Reihe wie Pin 1, eine Position weiter |
| **Pin 4 = RX** | gegenüber von Pin 3 |
| **Pin 5 = GND** | gleiche Reihe wie Pin 1 und 3. Prüfen: Durchgang zum Metallschirm von J5 |
| **3,3 V „WiFi Cloud“** | Via zwischen C6 und dem großen hellbraunen Kondensator neben dem Aufdruck „C10“ |
| **GND/GPIO0** | 2-polige Stiftleiste neben dem Aufdruck „R0A“ |

![3,3-V-Via](images/vias-3v3-esp.png) ![GPIO0](images/GPIO0.png)

**Vor dem Anschließen messen:** Die 3,3-V-Via muss Durchgang zu Pin 1 von J5 haben (das 3V3-Pad neben der Antenne)
und darf **keinen** Durchgang zu GND haben.

> Die +5 V am Flachbandstecker **nicht** verwenden: Die Hauptplatine schaltet die beiden ESPs über Transistoren
> nacheinander zu. Die Via versorgt nur das Cloud-Modul direkt.

## 3. Verkabeln

```
USB-Adapter          Regler AMS1117          WiFi-Platine
  5V  ─────────────── IN
  GND ─────────────── GND ────────────────── Pin 5 (GND)
                      OUT (3,3 V) ────────── Via „WiFi Cloud“
  TXD ─────────────────────────────────────── Pin 4 (RX)
  RXD ─────────────────────────────────────── Pin 3 (TX)
                                              Jumper auf R0A (GPIO0 → GND = Flash-Modus)
```

- TX und RX werden **gekreuzt**.
- Alle Teile brauchen eine **gemeinsame Masse**.
- Vor dem Anschließen am Regler-Ausgang messen: **3,3 V**.

## 4. Original sichern

Zuerst den Regler-Ausgang anstecken, damit der ESP im Flash-Modus startet. Dann:

```bash
esptool --port /dev/ttyUSB0 flash-id
esptool --port /dev/ttyUSB0 read-flash 0 ALL backup-wifi2.img
```

- Erwartet: ESP8266EX, 2 MB Flash. Lies das Backup **zweimal** und vergleiche die Prüfsummen (`sha256sum`).
- Bewahre das Backup gut auf. Es kann das alte WLAN-Passwort im Klartext enthalten.
- Nach jedem esptool-Befehl startet der ESP neu. Zieh die 3,3 V kurz ab und steck sie wieder an,
  oder hänge `--before no-reset-no-sync --after no-reset-stub` an die Befehle.
- Unter Linux brauchst du Zugriff auf den Port: Benutzer in die Gruppe `dialout`, oder `sg dialout -c 'esptool …'`.

## 5. PelletPilot-Firmware aufspielen

1. `esphome/pelletpilot-esp.yaml` und `esphome/secrets.example.yaml` aus diesem Repo kopieren.
   `secrets.example.yaml` in `secrets.yaml` umbenennen und ausfüllen (WLAN, API-Schlüssel mit `openssl rand -base64 32`).
2. Bauen und flashen:

```bash
esphome run pelletpilot-esp.yaml --device /dev/ttyUSB0
```

3. Jumper von R0A abziehen, 3,3 V kurz trennen: Der ESP startet normal und verbindet sich mit dem WLAN.
   Im Router oder mit `esphome logs pelletpilot-esp.yaml` siehst du die IP-Adresse.
4. Tipp: Gib dem ESP im Router eine **feste IP-Adresse** (DHCP-Reservierung).

> Über die serielle Schnittstelle gibt die Firmware nichts aus, denn die gehört dem Ofen. Logs und Updates
> laufen danach nur noch über WLAN (`esphome logs`, `esphome run` per OTA).

## 6. Einbauen

1. Lötstelle bzw. Kabel an der Via entfernen, Jumper ab.
2. Platine in den Halter, Flachband stecken (rote Ader = Pin 1), Netzstecker rein.
3. Nach ~20 s fragt der ESP alle 15 s die Hauptplatine ab.

> ⚠️ **Nach dem Wiedereinbau die Sollwerte am Ofen prüfen.** Bei einem Test stand der Puffer-Sollwert danach
> auf dem Minimum (40 °C), der Ofen zündete deshalb nicht.

## 7. PelletPilot verbinden

In der PelletPilot-App unter *Konfiguration* die IP-Adresse des ESP und den API-Schlüssel eintragen. Fertig.

## Zurück zur Original-Firmware

Platine ausbauen, Jumper auf R0A, 3,3 V an die Via, dann:

```bash
esptool --port /dev/ttyUSB0 write-flash --flash-mode dout --flash-size 2MB 0x0 backup-wifi2.img
```

## Fehlersuche

| Problem | Ursache |
|---|---|
| `esptool` findet keinen Chip | TX/RX vertauscht, Jumper nicht gesteckt, 3,3 V fehlen oder brechen ein (Regler zu schwach), keine gemeinsame Masse |
| ESP startet ständig neu | Versorgung zu schwach: eigenen 3,3-V-Regler verwenden, nicht den Pin des Adapters |
| ESP kommt nicht ins WLAN, Fallback-Hotspot erscheint | Im Router war das alte Cloud-Modul gesperrt (gleiche MAC-Adresse). Sperre aufheben. Mesh-/Controller-Systeme brauchen danach ggf. ein „Force Provision“. |
| App zeigt „Keine Verbindung zum Ofen“, ESP ist online | Flachband falsch herum oder nicht eingerastet; Ofen hat keinen Strom |

Bilder: aus dem Projekt [lexyan/mcz-maestro-esphome](https://github.com/lexyan/mcz-maestro-esphome) (GPL-3.0).
