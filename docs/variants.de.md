# Wie man PelletPilot einsetzen kann

[English](variants.md)

PelletPilot besteht aus Bausteinen. Welche du brauchst, hängt davon ab, wie weit du gehen willst.

```
 Wie der Ofen erreicht wird (eins davon)    Die Zentrale               In Home Assistant
 ───────────────────────────────────────    ────────────               ─────────────────
 A  ESP-Firmware auf dem Cloud-Modul  ──┐
 B  MCZ-„Wi-Fi Home“-Hotspot (original) ┼──►  PelletPilot-App  ──────►  PelletPilot-Integration
 C  MCZ-Cloud                         ──┘     (Web-UI, Logik)           (+ Dashboard-Karte, später)

 A  ESP-Firmware auf dem Cloud-Modul  ─────────────────────────────►  ESPHome-Integration (Stufe 1)
```

## Die Varianten

| # | Anbindung an den Ofen | App | Home Assistant bekommt | Stand |
|---|---|---|---|---|
| 1 | **A** ESP-Firmware | – | ESPHome-Integration: die Entitäten des ESP selbst | ✅ verfügbar („Stufe 1“) |
| 2 | **A** ESP-Firmware | ✅ | PelletPilot-Integration: alles aus 1, dazu Pellets in kg, Warnungen, Einstellseiten | ✅ verfügbar, **empfohlen** („Stufe 2“) |
| 3 | **B** MCZ-Wi-Fi-Home-Hotspot | ✅ | PelletPilot-Integration | 🛠 geplant |
| 4 | **C** MCZ-Cloud | ✅ | PelletPilot-Integration | 🛠 geplant, niedrige Priorität |
| – | **B** Hotspot, ohne App | – | – | nicht Teil von PelletPilot. Die Community-Integration [hass-mcz-maestro](https://github.com/Aohzan/hass-mcz-maestro) spricht direkt mit dem Hotspot. |
| – | **C** Cloud, ohne App | – | – | nicht Teil von PelletPilot (das macht die MCZ-App). |

**Warum die Integration immer über die App geht:** Die App kennt das Protokoll, hält den Zustand, macht Backups und
führt die Pellet-Buchhaltung. Die Integration zeigt nur, was die App weiß. So gibt es einen Ort für die Logik, und
Web-UI und Home Assistant zeigen immer dasselbe. In Home Assistant OS ist die App ein Klick, sonst ein Docker-Container.

### A · ESP-Firmware (empfohlen)

Das Cloud-Modul „WIFI2“ im Ofen bekommt einmal eine neue Firmware (USB-Adapter, ca. 30 Minuten, siehe
[Flash-Anleitung](flashing.de.md)). Danach gehen Updates per WLAN.

- Alles funktioniert, an einem echten Ofen getestet.
- Änderungen kommen sofort an (Push), kein Abfragen im Takt.
- Gefährliche Befehle sperrt zusätzlich der ESP selbst, nicht nur die App.
- Der Schneckenzähler läuft auf dem ESP und zählt auch bei Netzausfall weiter (nur zur Anzeige; die Pellets in kg kommen aus den Stunden je Leistungsstufe, die der Ofen selbst zählt).
- Der ESP hängt in deinem Heim-WLAN, sonst ändert sich am Ofen nichts.

### B · MCZ-„Wi-Fi Home“-Hotspot (geplant)

Kein Umbau: Das eigene lokale Modul des Ofens (J3) bleibt, wie es ist. Ein Gerät mit WLAN verbindet sich mit dem
Ofen-Hotspot, z. B. ein Raspberry Pi (WLAN → Ofen, LAN → Heimnetz) mit der App als Docker-Container, oder das WLAN des
Home-Assistant-Rechners.

- Erwartet: fast alle Funktionen, weil das Modul dieselben Befehle durchreicht wie der ESP. Jeder Befehl muss aber
  noch am Ofen geprüft werden.
- Abfragen im Takt statt Push; der Hotspot bricht bekanntlich regelmäßig ab und erlaubt nur einen Client.
- Pelletverbrauch in kg erwartet: Er kommt aus den Stunden je Leistungsstufe, die der Ofen selbst zählt (noch zu prüfen).

### C · MCZ-Cloud (geplant)

Gar keine Hardware, nur Seriennummer und MAC des Ofens (wie in der MCZ-App). Daten verlassen das Haus, und es geht nur,
solange die MCZ-Server laufen. Der einfachste Einstieg, nicht das Ziel des Projekts.

## Was welche Variante kann

| | 1 · nur ESP | 2 · ESP + App | 3 · Hotspot + App ¹ | 4 · Cloud + App ¹ |
|---|:---:|:---:|:---:|:---:|
| Temperaturen, Zustand, Alarme | ✅ | ✅ | ✅ | ✅ |
| Ein/Aus, Sollwerte, Lüfter, Regelung | ✅ | ✅ | ✅ | ✅ |
| Eco-Stop, Sleep, Chrono, Sommer/Winter, Frostschutz | teilweise | ✅ | ✅ | ✅ |
| Anlagentemperaturen und Hysterese | ✅ | ✅ | ✅ | ✅ |
| Wochenplan (in der Web-UI gemalt) | – | ✅ | ✅ | ✅ |
| Rezepte, Pellet-Sensor, Brennschalenreinigung | teilweise | ✅ | ✅ | ✅ |
| Techniker-Menü (PIN): Parameterseiten, Bauteiltest, Datenbank | – | ✅ | ✅ | ✅ |
| Backups vor jeder Änderung, Vergleich, Wiederherstellung | – | ✅ | ✅ | ✅ |
| Web-UI (Seitenleiste, Handy, Desktop) | – | ✅ | ✅ | ✅ |
| Schneckenzähler | ✅ | ✅ | – | – |
| Pellets in kg: Verbrauch, Tank, seit Reinigung | selbst in HA rechnen | ✅ | ✅ | ✅ |
| Pellet-Warnungen (Grenzen in kg, optionaler Füllstandsensor) | – | ✅ | ✅ | ✅ |
| Live-Updates ohne Abfragen | ✅ | ✅ | – | – |
| Gefährliche Befehle auch im Modul gesperrt | ✅ | ✅ | – | – |
| Firmware-Updates per WLAN | ✅ | ✅ | – | – |
| Kein Eingriff am Ofen | – | – | ✅ | ✅ |
| Lokal, ohne Internet | ✅ | ✅ | ✅ | – |

¹ geplant; erwartete Werte, am Ofen noch zu prüfen.

**Regel des Projekts:** Mit der App bekommst du nie weniger als ohne. Alles, was der ESP Home Assistant direkt liefert
(Variante 1), steckt auch in der PelletPilot-Integration (Variante 2). Am echten Ofen geprüft: 38 von 38 Werten identisch.

## Screenshots

Die Web-Oberfläche der App, hier mit dem eingebauten Demo-Ofen (mit dem startet die App, solange kein Ofen eingetragen ist).

| Handy | | |
|---|---|---|
| ![Start](images/screenshots/mobile-home.png) | ![Pellets](images/screenshots/mobile-pellets.png) | ![Chrono](images/screenshots/mobile-chrono.png) |
| Start: Flamme, Puffer-Ring, Sollwerte, Tank | Pellets: Tank, Verbrauch, Auffüllen, Warnungen, Kalibrierung | Chrono: Wochenplan mit T1–T3 malen |
| ![PIN](images/screenshots/mobile-pin.png) | | |
| Techniker-PIN (beim ersten Mal selbst festgelegt) | | |

Desktop (dunkel):

![Desktop Start](images/screenshots/desktop-home.png)
![Parameterseite](images/screenshots/desktop-parameters.png)
![Backup-Vergleich](images/screenshots/desktop-backup-diff.png)

Parameterseiten des Techniker-Menüs und der Vergleich eines Backups mit den aktuellen Werten vor dem Wiederherstellen.
