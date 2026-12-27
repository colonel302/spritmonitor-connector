# Spritmonitor Connector (Home Assistant Add-on)

Erkennt Ladesessions (z. B. Mercedes-Benz via mbapi2020) aus den Ladesensoren
(Ladeleistung, SOC, Odometer, optionale Steckverbindung) und trägt jede
abgeschlossene Session als Ladevorgang zu
[Spritmonitor](https://www.spritmonitor.de) ein:
Menge in kWh, km-Stand, SOC nach dem Laden, Durchschnittsleistung, Dauer und
optional Preis.

**Rhythmus:** event-getrieben — ein Eintrag pro Ladesession (kein Zeitupload).

## Voraussetzungen

- Home Assistant mit Supervisor
- mbapi2020-Integration („MercedesME 2020") mit Ladesensoren
  (Standard-Entitäten: `sensor.mein_auto_*`)
- Für den historischen Abgleich: Recorder-History muss den Zeitraum umfassen

## Token besorgen

1. **App-Token:** Spritmonitor stellt seit Februar 2025 einen dedizierten,
   offiziellen App-Token bereit — eine individuelle Anfrage ist nicht mehr nötig:
   ```
   190e3b1080a39777f369a4e9875df3d7
   ```
   (Bestätigung durch Spritmonitor-Mitarbeiter im
   [HA-Community-Forum](https://community.home-assistant.io/t/rest-sensor-for-spritmonitor-de-vehicle-fuel-and-cost-tracker/766137),
   Feb 2025.)
2. **Bearer-Token** erstellen: In Spritmonitor einloggen → Konto/seitenwechselseitig
   zur Passwort-Seite (`my_account/change_password.html`) → dort einen neuen
   Access-Bearer-Token erzeugen.
3. **Token eintragen** — zwei Möglichkeiten:

   **a) Über die UI (empfohlen):** In den App-Optionen (`sm_bearer_token`,
   `sm_app_token`) direkt eintragen. Keine Datei nötig, überlebt Updates.

   **b) Über eine secrets-Datei:** `/data/.config/secrets.json` anlegen
   (Vorlage: `secrets.example.json`). Pfad per `secrets_file`-Option änderbar.
   Die Datei wird durch `.gitignore` geschützt und nie committet.

   **Warnung (auf eigene Gefahr):** Die secrets-Datei liegt im Add-on-`/data`,
   also außerhalb des Home-Assistant-`/config`. Das **File-Editor**-Add-on
   erreicht dieses Verzeichnis nicht — die Einstellung „Enforce Basepath"
   wirkt nur auf die Navigation innerhalb des eigenen Container-Dateisystems
   (Container-Isolation), egal ob aktiv oder deaktiviert. Der zuverlässige
   Weg ist das offizielle **Terminal & SSH**-Add-on:

   1. `docker ps` → Container des Add-ons finden (auf HA OS i. d. R.
      `addon_spritmonitor-connector`)
   2. Host-Pfad von `/data` anzeigen:
      `docker inspect <container> --format '{{range .Mounts}}{{.Destination}} {{.Source}}{{"\n"}}{{end}}'`
   3. `docker exec -it <container> sh` → `/data/.config/secrets.json` mit
      `vi` bearbeiten bzw. anlegen (auf HA OS liegt `/data` typischerweise
      unter `/usr/share/hassio/…`, Schritt 2 zeigt den genauen Pfad)

   Änderungen außerhalb deines `/config` erfolgen auf eigene Gefahr — ein
   Fehlgriff kann das Add-on unbrauchbar machen. Lege vorher ein Backup an.
   Nach dem Bearbeiten das Add-on neu starten (secrets werden beim Start
   gelesen).

   **Reihenfolge:** secrets-Datei hat Vorrang; wenn nicht vorhanden, werden
   die Token aus den App-Optionen verwendet.

## Installation ueber den HA-Marketplace (Add-on-Store)

1. **Home Assistant → Einstellungen → Apps (Add-ons) → App-Store**
2. Menü oben rechts (⋮) → **Repositories**
3. URL einfügen: `https://github.com/colonel302/spritmonitor-connector` → **Save**
4. Zurück im App-Store: das Add-on erscheint unter dem Repository-Namen →
   **Installieren**

Das Repository-Manifest liegt am Repo-Root (`repository.yaml`, der
Supervisor liest zusätzlich kompatibilityhalber `repository.json`). Erscheint
das Add-on nicht: **Einstellungen → System → Logs** (Supervisor-Log).

**Local Add-on (ohne Repo):** Ordner `spritmonitor-connector/` nach
`/config/local/apps/` kopieren → Apps → ⋮ → „Check for updates" →
Abschnitt „Local apps".

## Konfiguration (Defaults, über die App-Optionen anpassbar)

- **Deine Felder (bitte anpassen):** `charging_power_entity`, `soc_entity`,
  `odometer_entity` und `sm_bearer_token` (alternativ secrets-Datei)
- `coupler_entity` (optional) — wenn gesetzt, endet eine Session sofort beim
  Ausstecken
- `battery_capacity_kwh` — nutzbare Batteriekapazität (z. B. 85), Grundlage der
  kWh-Schätzung (ΔSOC × Kapazität, ±2–4 %)
- `battery_capacity_entity` — optionale Übersteuerung: Entity mit der nutzbaren
  Kapazität in kWh (z. B. `number.*`/`sensor.*`); ohne Entity liest der Add-on
  `tankvolume` aus `getconfig.json` (Elektro, `fuelconfiguration: 5`) und
  fällt zuletzt auf `battery_capacity_kwh` zurück
- `start_power_kw: 1.0` / `end_power_kw: 0.5` / `end_grace_minutes: 10` — Session-Erkennung
- `min_session_kwh: 0.5` — kleinere Sessions werden verworfen
- `price_per_kwh: 0.0` — wenn > 0 wird `Menge × Preis` als Kosten übergeben

## Manuelle Kosteneintraege (Versicherung, Steuer, Waschanlage, ...)

Neben den automatischen Ladesessions kann der Connector auch **manuelle
Kosteneintraege** zu Spritmonitor uebertragen (Endpoint `costnote.json`,
offizielle API). Die Eintraege liegen in einer **lokalen Datei**
`/data/.config/costs.json` (nie im Repo, siehe `.gitignore`; Vorlage:
`.config/costs.example.json`):

```json
{
  "costs": [
    {
      "date": "01.03.2025",
      "costtype": 7,
      "price": 89.40,
      "currencyid": 0,
      "odometer": 12345,
      "note": "Kfz-Versicherung",
      "repeatinterval": 0
    }
  ]
}
```

- `costtype`: numerische ID (Liste via API `/costtypes.json`; im Sample-Code
  ist z. B. `7` = Versicherung)
- `currencyid`: `0` = EUR
- `repeatinterval`: Monate fuer Dauerkosten, `0` = einmalig
- Der Connector laedt neue Eintraege beim Start und zyklisch hoch;
  Duplikate werden durch deterministische `clientid` verhindert.

## Web-GUI fuer die Verwaltung (optional)

Zusaetzlich zur HA-Add-on-Installation kann auf einem Server eine **Web-GUI** laufen, mit der du:
- erkannte Ladesessions anzeigst
- den **Gesamtbetrag** pro Session nachtraegst (fuer Laternenparker ohne fixen Tarif)
- Sessions loeschst
- einen historischen Sync fuer einen bestimmten Zeitraum startest

Die GUI liegt seit Release 26.12.1 in einem eigenen Repo:
<https://github.com/colonel302/spritmonitor-web-gui> (Installation und
Voraussetzungen dort). Der Connector stellt dafuer eine HTTP-API auf Port
**8091** bereit (konfigurierbar via `api_port` / `api_token` in den
Add-on-Optionen).

**Archiv-Fallback (seit 26.12.6):** Mit den Add-on-Optionen `gui_push_url` +
`gui_push_token` pusht der Connector jede Session an die GUI; die GUI
archiviert sie in SQLite (eigenes Volume) und zeigt sie auch bei leerem oder
nicht erreichbarem Connector an. Token selbst erzeugen und auf dem
GUI-Server in der `.env` hinterlegen — Details in
[`DOCS.md`](spritmonitor-connector/DOCS.md), Abschnitt „Web-GUI-Archiv".

## Historische Daten nachladen

1. `history_start` / `history_end` setzen (Format `JJJJ-MM-TT HH:MM`)
2. Optional `history_only: true` → nur Backfill, dann Stop
3. Add-on starten, Logs beobachten

**Duplikatschutz:** pro Session eine deterministische `clientid` (aus Startzeit +
Start-SOC) — Spritmonitor speichert eine ID nur einmal (offizielles Idempotenz-Feature
der API). Zusätzlich lokale Upload-Liste in `/data/state.json`.

## Quellen

- <https://api.spritmonitor.de/> / <https://api.spritmonitor.de/doc>
- <https://github.com/FundF/Spritmonitor-API-sample-code>
- <https://www.spritmonitor.de/de/elektrofahrzeuge.html>

## Versionierung

Versionsschema `YY.MM.patch` (z. B. `26.12.1` in `config.yaml`).
Die Pre-Release-Historie ist archiviert und wird im Repo nicht mehr
geführt; der aktuelle Eintrag steht in [`CHANGELOG.md`](CHANGELOG.md).

## Lizenz

Dieses Repository (HA-Add-on) fuehrt derzeit **keine Lizenz**: alle Rechte
vorbehalten (all rights reserved). Wer den Code nutzen oder anpassen
moechte, fragt am besten ueber ein Issue an. Die optionale Web-GUI liegt
unter PolyForm Noncommercial 1.0.0 in einem eigenen Repo:
<https://github.com/colonel302/spritmonitor-web-gui>
