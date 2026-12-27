# Schritt-für-Schritt-Anleitung: Spritmonitor Connector

## 1. Voraussetzungen

| Voraussetzung | Details |
|---|---|
| **Home Assistant** | Installation mit Supervisor (HAOS, nicht Container/Core) |
| **Mercedes-Konto** | Gültiges Fahrer-Assistance-Paket oder mbapi2020-Unterstützung |
| **Spritmonitor-Konto** | Kostenloses Konto unter [spritmonitor.de](https://www.spritmonitor.de) |
| **Integration „MercedesME 2020"** | In HA installiert (mbapi2020), mit Fahrzeug verbunden |

## 2. Mercedes-Daten in Home Assistant prüfen

### 2.1 Integration einrichten (falls noch nicht vorhanden)

1. **HA → Einstellungen → Geräte & Dienste → Integration hinzufügen**
2. Nach „MercedesME 2020" suchen und installieren
3. Mercedes-Konto-Daten eingeben (Login, Passwort, Region)
4. Fahrzeug auswählen und SENSOREN aktivieren:
   - `Ladeleistung` (charging_power)
   - `State of Charge` (SOC, Batteriestand in %)
   - `Odometer` (km-Stand)
   - Optional: `Charge Inlet Coupler` (Stecker connection)

### 2.2 Entity-IDs herausfinden

1. **HA → Einstellungen → Geräte & Dienste → Entitäten**
2. Nach „Mercedes" oder deinem Fahrzeugnamen suchen
3. Notiere dir die **Entity-IDs** der folgenden Sensoren:
   - `sensor.mein_auto_ladeleistung` (oder ähnlich — je nach Fahrzeugname)
   - `sensor.mein_auto_soc` (Batteriestand)
   - `sensor.mein_auto_odometer` (km-Stand)
   - Optional: `sensor.mein_auto_ladeanschluss` (Stecker-Status)

**Tipp:** Die Entity-IDs sehen oft so aus: `sensor.<fahrzeug_kennung>_<attribut>`  
Beispiel: `sensor.auto_charging_power` → Fahrzeug-Kennung = `auto`, Attribut = `charging_power`

## 3. Spritmonitor-Token besorgen

### 3.1 App-Token (offizieller Community-Token)

Spritmonitor stellt seit **Februar 2025** einen dedizierten, offiziellen
App-Token bereit — eine individuelle Anfrage ist **nicht mehr nötig**.
Den früheren Request-Link gibt es nicht mehr bzw. er ist abgeschaltet.

Verwende diesen Token (bestätigt durch Spritmonitor-Mitarbeiter im
[HA-Community-Forum](https://community.home-assistant.io/t/rest-sensor-for-spritmonitor-de-vehicle-fuel-and-cost-tracker/766137)):

```
190e3b1080a39777f369a4e9875df3d7
```

### 3.2 Bearer-Token erstellen

1. Einloggen auf [spritmonitor.de](https://www.spritmonitor.de)
2. Zur Passwort-Seite deines Kontos (`my_account/change_password.html`) — dort
   lässt sich ein neuer **Access-Bearer-Token** erzeugen
3. Neuen Token erstellen, z. B. „HA Connector"
4. **Bearer-Token** kopieren

**Wichtig:** Bewahre beide Token sicher auf — sie werden gleich in die secrets-Datei eingetragen.

## 4. App installieren

### Variante A: Über GitHub (empfohlen)

1. **HA → Einstellungen → Apps → App installieren**
2. Menü (⋮) → **Repositories** → URL eintragen: `https://github.com/colonel302/spritmonitor-connector`
3. „Spritmonitor Connector" installieren

### Variante B: Local App

1. Repository klonen oder ZIP herunterladen
2. Ordner `spritmonitor-connector/` nach `/config/local/apps/` kopieren
3. **HA → Apps → App installieren → ⋮ → „Check for updates"**
4. Unter „Local apps" erscheint „Spritmonitor Connector" → installieren

## 5. Konfiguration

Die Einstellungen machst du unter **Apps → Spritmonitor Connector → Konfiguration**.
Pflichtfelder sind mit **✓** markiert, der Rest hat sinnvolle Defaults.

### 5.1 Fahrzeug-Sensoren (MB2020)

| Option | Pflicht | Standard | Bedeutung |
|---|---|---|---|
| `charging_power_entity` | ✓ | `sensor.mein_auto_ladeleistung` | Ladeleistung in kW — Grundlage der Session-Erkennung |
| `soc_entity` | ✓ | `sensor.mein_auto_soc` | Batteriestand in % — daraus wird die geladene Menge (kWh) berechnet |
| `battery_capacity_entity` | — | leer | Übersteuerung: Entity mit nutzbarer Batteriekapazität in kWh (z. B. `number.*`); ohne Entity liest der Add-on `tankvolume` aus `getconfig.json` (Elektro), Fallback `battery_capacity_kwh` |
| `odometer_entity` | ✓ | `sensor.mein_auto_odometer` | km-Stand — wird pro Session als km-Stand + Strecke übertragen |
| `coupler_entity` | — | leer | Steckverbindung-Status. Wenn gesetzt, endet eine Session sofort beim Ausstecken |

### 5.2 Batterie & Session-Erkennung

| Option | Pflicht | Standard | Bedeutung |
|---|---|---|---|
| `battery_capacity_kwh` | — | `85` | Nutzbare Batteriekapazität in kWh. Grundlage: geladene kWh = ΔSOC % × Kapazität / 100. Standard `85` passt zu einem 85-kWh-Akku — bei abweichender Kapazität eigenen Wert eintragen |
| `poll_interval` | — | `60` | Sekunden zwischen den Sensor-Abfragen (30–600) |
| `start_power_kw` | — | `1.0` | Ab welcher Ladeleistung eine Session startet (kW) |
| `end_power_kw` | — | `0.5` | Unter welche Leistung die Session als „beendet" gilt (kW) |
| `end_grace_minutes` | — | `10` | Wie lange Unterpegel andauern darf, bevor die Session endet (Minuten) |
| `min_session_kwh` | — | `0.5` | Sessions mit weniger kWh werden verworfen |

### 5.3 Spritmonitor-Zugang

| Option | Pflicht | Standard | Bedeutung |
|---|---|---|---|
| `sm_bearer_token` | ✓ | leer | **Dein** Bearer-Token (Schritt 3.2). Ohne ihn startet das Add-on nicht |
| `sm_app_token` | — | vorkonfiguriert | Offizieller Community-App-Token — musst du **nicht** ändern |
| `sm_vehicle_id` | — | `0` | `0` = erstes Fahrzeug im Konto (Auto-Erkennung). Echte ID nur bei mehreren Fahrzeugen nötig |
| `sm_tank_id` | — | `0` | `0` = erster Tank des Fahrzeugs. Echte ID nur bei mehreren Tanks nötig |
| `price_per_kwh` | — | `0.0` | Stromanbieter-Preis in €/kWh. Wenn > 0 wird `Menge × Preis` als Kosten übertragen. Bei Laternenparken besser `0` lassen und den Gesamtbetrag über die Web-GUI nachtragen |

### 5.4 Historischer Abgleich (optional)

| Option | Pflicht | Standard | Bedeutung |
|---|---|---|---|
| `history_start` | — | leer | Startzeitpunkt für Backfill, Format `JJJJ-MM-TT HH:MM` (z. B. `2024-01-01 00:00`) |
| `history_end` | — | leer | Endzeitpunkt für Backfill, Format `JJJJ-MM-TT HH:MM` (z. B. `2024-06-30 23:59`) |
| `history_only` | — | `false` | `true` = nur Backfill, dann Stop (kein Live-Modus) |

**Hinweis:** Das Format muss manuell als Text eingegeben werden (`JJJJ-MM-TT HH:MM`).
Ein Datumsauswahlfeld ist in der HA-Oberfläche leider nicht verfügbar — der
Supervisor akzeptiert für App-Optionen kein `date`-Schema.

### 5.5 Web-GUI / API

| Option | Pflicht | Standard | Bedeutung |
|---|---|---|---|
| `api_port` | — | `8091` | Port der HTTP-API für die Web-GUI |
| `api_token` | — | leer | Optional: schützt die API. Wenn gesetzt, muss die Web-GUI denselben Token in `CONNECTOR_TOKEN` haben |
| `gui_push_url` | — | leer | Web-GUI-Archiv (seit 26.12.6): Basis-URL der GUI, z. B. `http://192.168.101.241:8091`. Ist sie gesetzt, pusht das Add-on jede Session an die GUI und archiviert sie dort in SQLite — die Daten ueberleben auch eine Add-on-Deinstallation |
| `gui_push_token` | — | leer | Ingest-Token der GUI. Selbst erzeugen (z. B. `openssl rand -hex 24`) und auf dem GUI-Server in der `.env` als `INGEST_TOKEN` hinterlegen (compose-Mapping beachten); Details in `spritmonitor-connector/DOCS.md`, Abschnitt „Web-GUI-Archiv", und in der `.env.example` des GUI-Repos |

### 5.6 Erweitert (Pfade)

| Option | Pflicht | Standard | Bedeutung |
|---|---|---|---|
| `secrets_file` | — | `/data/.config/secrets.json` | Pfad zur secrets-Datei (Alternative zur UI-Eingabe; hat Vorrang) |
| `timezone` | — | `Europe/Berlin` | Zeitzone für Datumsangaben und Backfill |

### Token: zwei Wege

**a) Über die UI (empfohlen):** `sm_bearer_token` in den App-Optionen eintragen.
Der App-Token ist bereits vorkonfiguriert.

**b) Über eine secrets-Datei:** `/data/.config/secrets.json` anlegen
(Vorlage: `secrets.example.json`). Die Datei hat Vorrang vor den UI-Werten
und wird durch `.gitignore` geschützt. Inhalt:
```json
{
  "sm_bearer_token": "DEIN_BEARER_TOKEN",
  "sm_app_token": "190e3b1080a39777f369a4e9875df3d7"
}
```

### Individuelle Werte über config.json (optional)

Falls du viele Parameter auf einmal setzen willst, kannst du auch
`/data/.config/config.json` anlegen (Vorlage: `config.example.json`).
Diese Datei **überschreibt** die App-Optionen. Für den Normalfall reichen
die UI-Optionen aber völlig.

## 6. App starten und testen

1. **HA → Apps → Spritmonitor Connector**
2. **Konfiguration prüfen:** Token + Entity-IDs gesetzt? (siehe Abschnitt 5)
3. **App starten**
4. **Logs beobachten:** Sollte melden:
   ```
   Lokale Konfiguration geladen: /data/.config/config.json
   Spritmonitor Connector laeuft. Poll=60s, Batterie=85.0 kWh, Fahrzeug=...
   ```

### 6.1 Test-Ladesession simulieren

1. Auto anschließen (oder Sensor-Werte manuell in HA ändern)
2. Warten bis Session erkannt wird (Log: „Ladesession gestartet")
3. Nach Ende der Session: Log sollte zeigen:
   ```
   Ladesession beendet: 45.23 kWh (SOC 20->85%), 120 min, Ø 22.6 kW
   Spritmonitor: Ladevorgang gespeichert (id=12345, 45.23 kWh)
   ```

## 7. Historische Daten nachladen (optional)

Falls du Ladesessions aus der Vergangenheit haben möchtest, die noch nicht in Spritmonitor sind:

1. **App konfigurieren:**
   - `history_start`: z. B. `2024-01-01 00:00`
   - `history_end`: z. B. `2024-06-30 23:59`
   - `history_only`: `true` (nur Backfill, dann Stop)
2. **App starten**
3. Logs beobachten:
   ```
   Backfill: analysiere History von 2024-01-01 00:00:00+01:00 bis 2024-06-30 23:59:00+01:00 ...
   Backfill abgeschlossen: 15 neue(r) Ladevorgang/ves hochgeladen, 18 Session(s) gefunden.
   ```

**Duplikatschutz:** Jede Session hat eine deterministische `clientid` — Spritmonitor speichert dieselbe ID nur einmal.

## 8. Troubleshooting

### „KEINE secrets-Datei gefunden" / Token-Fehler beim Start

→ Bearer-Token in den App-Optionen (`sm_bearer_token`) eintragen oder
secrets-Datei anlegen (siehe Abschnitt 5).

### „Spritmonitor lehnte ab: {...}"

→ Token falsch oder abgelaufen. Token neu erstellen (Schritt 3).

### Keine Ladesession wird erkannt

→ Entity-IDs prüfen (Schritt 2.2). Eventuell heißt die Entität bei dir anders.  
In HA: **Entwicklerwerkzeuge → Zustände** → nach „charging_power" oder „soc" suchen.

### Recorder-History zu kurz für Backfill

→ In `configuration.yaml` muss der Recorder den Zeitraum umfassen:
```yaml
recorder:
  purge_keep_days: 365  # mindestens so lang wie history_start zurückliegt
```

## 9. Web-GUI (optional)

Zusaetzlich zur App-Konfiguration kann auf einem Server eine **Web-GUI** laufen,
mit der du erkannte Sessions anzeigst, den **Gesamtbetrag** pro Session
nachtraegst (fuer Laternenparker ohne fixen Tarif), Sessions loeschst und
einen historischen Sync startest.

Details und Installation: eigenes Repo
<https://github.com/colonel302/spritmonitor-web-gui> (seit Release 26.12.1).
Die App stellt dafuer eine HTTP-API auf Port **8091** bereit
(`api_port` / `api_token`).

**Archiv-Fallback (seit 26.12.6):** Mit `gui_push_url` + `gui_push_token`
(Optionen oben, Abschnitt 5.5) pusht das Add-on jede erkannte Session an die
GUI, wo sie in SQLite archiviert wird. Die GUI zeigt die Daten auch danach
noch an, wenn der Connector leer ist oder gar nicht mehr läuft. Den Token
erzeugst du selbst auf dem GUI-Server und hinterlegst ihn in der GUI-`.env`
(`INGEST_TOKEN`) — Schritt-fuer-Schritt in der `DOCS.md` des Connector-Repos
und in der `.env.example` des GUI-Repos.

## 10. Quellen

- [Spritmonitor API-Dokumentation](https://api.spritmonitor.de/)
- [MercedesME 2020 Integration](https://www.home-assistant.io/integrations/mbapi2020/)
- [Spritmonitor: Elektrofahrzeuge tracken](https://www.spritmonitor.de/de/elektrofahrzeuge.html)