<p align="center"><img src="pelletpilot/icon.svg" width="88" alt=""></p>
<h1 align="center">PelletPilot</h1>
<p align="center"><b>Dein MCZ-Maestro-Pelletofen in Home Assistant. Lokal, vollständig, ohne MCZ-Cloud.</b></p>
<p align="center"><a href="README.md">English</a></p>

<p align="center"><img src="docs/images/screenshots/mobile-home.png" width="200" alt=""> <img src="docs/images/screenshots/mobile-pellets.png" width="200" alt=""> <img src="docs/images/screenshots/mobile-chrono.png" width="200" alt=""></p>

PelletPilot ersetzt die MCZ-Cloud durch drei kleine Bausteine in deinem eigenen Netz:

```
 Hauptplatine ──seriell── ESP (Cloud-Modul, neue Firmware) ──WLAN── PelletPilot-App ── Home Assistant
                                                                     Weboberfläche in der Seitenleiste
                                                                     + Integration (Entitäten)
```

| Baustein | Aufgabe |
|---|---|
| **ESP-Firmware** ([esphome/](esphome/)) | Das Cloud-Modul „WIFI2“ im Ofen bekommt ESPHome. Es reicht nur das serielle Protokoll durch. Keine neue Hardware im Ofen. |
| **PelletPilot-App** ([pelletpilot/](pelletpilot/)) | Home-Assistant-App (früher „Add-on“) oder normaler Docker-Container. Spricht mit dem ESP, kennt das Protokoll, legt Backups an und bringt eine eigene Weboberfläche mit allem mit, was die MCZ-App kann, inklusive Techniker-Menü. |
| **Integration** ([custom_components/pelletpilot](custom_components/pelletpilot/)) | Installation über HACS. Findet die App selbst und legt die Alltags-Entitäten an: Ein/Aus, Sollwerte, Lüfter, Temperaturen, Status, Brennschalenreinigung. |

## Was du bekommst

- **Alles, was die MCZ-App kann**, als Weboberfläche in der Seitenleiste von Home Assistant, auf dem Handy wie am
  PC, hell und dunkel, Deutsch und Englisch: Ein/Aus, Sollwerte, Lüfter, Wochenprogramm (Chrono), Eco-Stop,
  Sleep, Rezepte, Schneckenförderung, Brennschalenreinigung, Alarme, Betriebsstunden, Versionen.
- **Techniker-Menü hinter einer PIN**: alle Parameterseiten des Ofens, Bauteiltest, Datenbank (Werksreset).
  Der Techniker-Modus schaltet sich nach 15 Minuten selbst ab.
- **Automatische Backups** vor jeder Parameteränderung, mit Vergleichsansicht und Wiederherstellung per Klick.
- **Pellet-Erinnerung**: Tankwarnungen aus dem berechneten Inhalt und eine fertige Blueprint für eine Push-Nachricht.
- **Entitäten für Automationen**: `switch`, `number`, `select`, `sensor` und `button`, live gepusht (kein Polling).
- **Schutz auch im ESP**: Gefährliche Befehle (Parameter, Werksreset, Bauteiltest) lehnt der ESP selbst ab,
  solange der Techniker-Modus aus ist. Nach einem Neustart wird 20 s lang nichts geschrieben.

## Welche Variante?

| | Anbindung an den Ofen | App | Stand |
|---|---|---|---|
| **1** | ESP-Firmware auf dem Cloud-Modul des Ofens | – (nur ESPHome-Integration) | ✅ verfügbar |
| **2** | ESP-Firmware | ✅ + PelletPilot-Integration | ✅ verfügbar, **empfohlen** |
| **3** | MCZ-„Wi-Fi Home“-Hotspot, ohne Umbau | ✅ | 🛠 geplant |
| **4** | MCZ-Cloud | ✅ | 🛠 geplant |

Mit der App bekommst du nie weniger als ohne (am Ofen geprüft: 38 von 38 Werten identisch), dazu Web-UI,
Techniker-Menü, Backups und Pellets in kg. Details, Funktionstabelle und Screenshots: **[docs/variants.de.md](docs/variants.de.md)**.

## Installation

1. **ESP im Ofen flashen**: [Schritt-für-Schritt-Anleitung](docs/flashing.de.md) (USB-Seriell-Adapter und
   3,3-V-Regler nötig, ca. 30 Minuten).
2. **App installieren**: In Home Assistant *Einstellungen → Apps → App Store → ⋮ → Repositories*,
   `https://github.com/pvillmann/pelletpilot` hinzufügen. **PelletPilot** installieren, unter *Konfiguration* die
   IP-Adresse des ESP und seinen API-Schlüssel eintragen, starten. PelletPilot erscheint in der Seitenleiste.
   Noch kein Ofen umgebaut? Adresse leer lassen: Die App startet mit einem simulierten Demo-Ofen.
3. **Integration installieren**: In HACS `https://github.com/pvillmann/pelletpilot` als benutzerdefiniertes
   Repository (Typ *Integration*) hinzufügen, **PelletPilot** installieren, Home Assistant neu starten. Der Ofen
   wird dann unter *Einstellungen → Geräte & Dienste* angeboten (automatisch gefunden).

<details>
<summary>Ohne Home Assistant OS (Docker, LXC, Raspberry Pi)</summary>

```bash
git clone https://github.com/pvillmann/pelletpilot && cd pelletpilot
# docker-compose.yml anpassen: IP-Adresse und API-Schlüssel des ESP
docker compose up -d
```

`http://<host>:8099` öffnen. Das API-Token steht in `data/settings.json` und in der Oberfläche unter *Mehr*.
In Home Assistant die Integration von Hand hinzufügen: Host des Docker-Rechners, Port 8099, API-Token.
</details>

## Sicherheit

- **In Home Assistant** ist die Oberfläche nur über Home Assistant erreichbar (Ingress, nur Administratoren).
  Port 8099 ist zu, solange du ihn nicht öffnest.
- **Außerhalb** braucht jede Anfrage das API-Token (`Authorization: Bearer …`).
- Die **ESP-API ist verschlüsselt** (Noise, 32-Byte-Schlüssel). OTA-Updates sind mit demselben Schlüssel verschlüsselt.
- Die **Techniker-PIN** wird nur als gesalzener Hash gespeichert (PBKDF2, 200 000 Runden).

Details: [docs/security.md](docs/security.md)

## Kompatibilität

Entwickelt und getestet an einem MCZ-Hydro-Ofen mit Hauptplatine M°HYDRO 1.44 (Firmware 1.10.10) und der
WiFi-Platine „PANNEL EMERG. REV:08.21“ (Module RemoteService 1.2.5 / WiFiHome 1.2.4). Andere Maestro-Öfen mit
derselben WiFi-Platine sollten funktionieren; die Menüs richten sich nach dem, was der Ofen meldet.
Rückmeldungen zu anderen Modellen sind willkommen.

## Hintergrund

- [docs/protocol.md](docs/protocol.md): das serielle Protokoll, aus der MCZ-App rekonstruiert
- [docs/parity.md](docs/parity.md): jede Funktion der MCZ-App und wo sie in PelletPilot steckt
- [docs/variants.de.md](docs/variants.de.md): alle Varianten, Funktionstabelle, Screenshots
- [docs/roadmap.md](docs/roadmap.md): geplante Arbeiten (Hotspot und Cloud als Alternative zum ESP, Firmware-Updates aus der App, Dashboard-Karte)

Nicht verbunden mit der MCZ Group S.p.A. „MCZ“ und „Maestro“ sind Marken ihrer Inhaber. Lizenz: [GPL-3.0](LICENSE)
