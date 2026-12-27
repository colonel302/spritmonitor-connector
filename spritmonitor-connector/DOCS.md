# Spritmonitor Connector

Erkennt Ladesessions aus den mbapi2020-Sensoren und trägt jede abgeschlossene
Session als Ladevorgang zu Spritmonitor ein (kWh, km-Stand, SOC, Ø-Leistung,
Dauer, optional Preis).

## Status

**Experimentell** — `stage: experimental` in der config.yaml; Home Assistant
markiert das Add-on accordingly. Falls der Marker in der HA-UI fehlt:
Einstellungen → Add-ons → Repositories → dieses Repository neu laden.

## Token

1. **App-Token:** ist bereits vorkonfiguriert (offizieller Community-Token
   seit Feb 2025, keine Anfrage nötig) — musst du nichts tun.
2. **Bearer-Token** erstellen: auf spritmonitor.de einloggen → Passwort-Seite
   (`my_account/change_password.html`) → neuen Access-Bearer-Token erzeugen.
3. **Bearer-Token eintragen:** in den App-Optionen (`sm_bearer_token`) oder
   in der secrets-Datei `/data/.config/secrets.json` (Vorlage:
   `.config/secrets.example.json`). Die secrets-Datei hat Vorrang.

## Optionen

Die HA-Options-UI ist ein YAML-Editor ohne Formular-Markierungen; die
Reihenfolge in `config.yaml` und hier ist deshalb: zuerst die Felder, die du
anpassen musst, danach die Optionalen. Pflicht-Markierung: `*`.

**Batteriekapazität** (Quelle in Priorität): 1. `battery_capacity_entity`
(manuelle Übersteuerung), 2. Spritmonitor direkt — `tankvolume` aus
`getconfig.json`, nur bei `fuelconfiguration: 5` (Elektro), beim Start
gelesen, 3. statische `battery_capacity_kwh`.

### 1 — Deine Felder (bitte anpassen)

| | Option | Standard | Bedeutung |
|---|---|---|---|
| * | `charging_power_entity` | `sensor.mein_auto_ladeleistung` | Ladeleistung in kW — Grundlage der Session-Erkennung |
| * | `soc_entity` | `sensor.mein_auto_soc` | Batteriestand in % — daraus wird die geladene Menge (kWh) berechnet |
| * | `odometer_entity` | `sensor.mein_auto_odometer` | km-Stand — wird pro Session übertragen |
| * | `sm_bearer_token` | leer | Dein Bearer-Token (alternativ secrets-Datei; Datei hat Vorrang) |

### 2 — Optionale Werte (Defaults funktionieren meist)

| | Option | Standard | Bedeutung |
|---|---|---|---|
| | `coupler_entity` | leer | Wenn gesetzt, endet eine Session sofort beim Ausstecken |
| | `battery_capacity_entity` | leer | Manuelle Übersteuerung: Entity mit nutzbarer Kapazität in kWh; hat Vorrang |
| | `battery_capacity_kwh` | 85 | Fallback: numerische nutzbare Kapazität (falls keine Sensor-Entity existiert) |
| | `poll_interval` | 60 | Abfrageintervall in Sekunden (30–600) |
| | `start_power_kw` / `end_power_kw` / `end_grace_minutes` | 1.0 / 0.5 / 10 | Session-Erkennungsschwellen |
| | `min_session_kwh` | 0.5 | Kleinere Sessions werden verworfen |
| | `energy_entity` | leer | Alternativer Energiezähler (kWh) |
| | `timezone` | Europe/Berlin | Zeitzone |
| | `tire_type` / `driving_style` / `climate_on` / `streets` / `auto_upload` / `heating` | auto / normal / true / city,autobahn,land / false / auto | Fahrzeugprofil für Spritmonitor |
| | `sm_app_token` | vorkonfiguriert | Offizieller Community-App-Token |
| | `secrets_file` | `/data/.config/secrets.json` | Pfad zur secrets-Datei |
| | `sm_vehicle_id` / `sm_tank_id` | 0 / 0 | Fahrzeug-/Tank-IDs laut Spritmonitor-Konto |
| | `price_per_kwh` | 0.0 | Wenn > 0, wird als Kosten übergeben |
| | `history_start` / `history_end` / `history_only` | leer / leer / false | Historischer Abgleich |
| | `gui_push_url` / `gui_push_token` | leer / leer | Web-GUI-Archiv (siehe unten) |
| | `api_port` / `api_token` | 8091 / leer | API für die Web-GUI |

### Web-GUI-Archiv (optional, seit 26.12.6)

Die Web-GUI kann die Lade-Sessions persistent in einer SQLite-Datenbank
ablegen und zeigt sie auch dann an, wenn der Connector gerade leer ist
oder gar nicht läuft (z. B. nach einer Add-on-Deinstallation). Dafür pusht
der Connector jede erkannte/aktualisierte Session an die GUI.

Einrichtung:

1. In der Web-GUI den Ingest-Token holen: im Container
   `/data/.ingest_token` lesen (oder env `INGEST_TOKEN` setzen).
2. Im Add-on `gui_push_url` (z. B. `http://192.168.101.241:8091`) und
   `gui_push_token` eintragen und das Add-on neu starten.

Ohne gesetzte URL passiert nichts (Feature bleibt still inaktiv).

## Passwort vergessen / Wiederherstellung

Der Login-Schutz laesst sich bewusst nur **serverseitig** aufheben —
wer keinen Serverzugriff hat, kommt nicht an das Konto. Drei Wege
(Reihenfolge: Dateivorrang — `.auth.json` schlaegt die Env):

1. **CLI im Container** (interaktiv, schreibt einen neuen Hash):
   `docker compose run --rm -it spritmonitor-gui python app.py --set-password`
2. **Schutzdatei loeschen** → GUI laeuft wieder im offenen LAN-Modus;
   danach neues Passwort ueber *Einstellungen* setzen:
   `docker compose exec spritmonitor-gui rm /data/.auth.json`
3. **Env-Hash** `GUI_PASSWORD_HASH` in der Compose-Umgebung pflegen
   (gilt, solange keine `.auth.json` existiert; Hash erzeugen mit
   `python -c "from werkzeug.security import generate_password_hash; print(generate_password_hash('WORT'))"`)

## Ausblick: Passkey (WebAuthn)

Idee notiert, bewusst **nicht** umgesetzt (Entscheidung 25.12.2026): ein
Passkey waere phishing-resistent und macht das „Passwort vergessen" fast
ueberfluessig — bräuchte aber eine neue Dependency (`webauthn`), eine
Registrierung pro Geraet/Browser und weiter einen serverseitigen
Wiederherstellungspfad fuer Geraeteverlust. Fuer ein Ein-Personen-Tool
aktuell unverhaeltnismaeossig; spaeter gern als **zweite** Login-Methode.

## Historischer Abgleich

`history_start` / `history_end` (Format `JJJJ-MM-TT HH:MM`) setzen und Add-on
starten. Optional `history_only: true` für einen einmaligen Lauf.
Duplikate sind durch deterministische `clientid` + lokale Upload-Liste verhindert.

Details: siehe README im Repository-Root.