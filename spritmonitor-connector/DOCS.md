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
| | `ac_max_kw` | 22 | Grenze AC/DC: Sessions mit mehr Leistung = DC (Schnellader). 22 = Drehstrom-Maximum; nur auf 11 stellen, wenn ausschließlich ein 11-kW-Lader existiert. Ohne gemessene Leistung wird die Durchschnittsleistung aus kWh/Dauer geschätzt und gegen diese Grenze gehalten (seit 26.12.17) |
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
| | `gui_push_url` / `gui_push_token` | leer / leer | Web-GUI-Archiv (siehe unten; Token selbst erzeugen und in der GUI-`.env` hinterlegen) |
| | `api_port` / `api_token` | 8091 / leer | API für die Web-GUI |

### Web-GUI-Archiv (optional, seit 26.12.6)

Die Web-GUI kann die Lade-Sessions persistent in einer SQLite-Datenbank
ablegen und zeigt sie auch dann an, wenn der Connector gerade leer ist
oder gar nicht läuft (z. B. nach einer Add-on-Deinstallation). Dafür pusht
der Connector jede erkannte/aktualisierte Session an die GUI
(`POST /api/ingest/sessions`, Token-Auth).

**`gui_push_url` — welche Adresse?**

- Empfohlen: die LAN-Adresse der GUI, z. B. `http://192.168.101.241:8091`
  (oder ein interner DNS-Name). Die Daten bleiben im Heimnetz, und es gibt
  weder TLS- noch NAT-Hürden.
- Die öffentliche Adresse (`https://sprit.colonels.eu`) funktioniert
  ebenfalls technisch — der Ingest-Endpoint ist über den Proxy erreichbar.
  Voraussetzung ist aber, dass der HA-Host diese Adresse tatsächlich
  erreichen kann (viele Router spiegeln die eigene öffentliche IP für LAN-
  Clients nicht zurück — NAT-Loopback) und das Zertifikat vertraut wird.
  Test vom HA-Host aus:
  `curl -s -o /dev/null -w "%{http_code}" https://sprit.colonels.eu/api/ingest/sessions`
  → `401` ist ein gutes Zeichen (Endpoint läuft, Token fehlt nur).

**`gui_push_token` — Token selbst erzeugen und in der `.env` hinterlegen
(empfohlen)**

Der Token wird nicht von Spritmonitor ausgegeben, sondern von deinem
eigenen Server. Die GUI liest ihn in dieser Reihenfolge:

1. env `INGEST_TOKEN` (in der `.env` des Compose-Verzeichnisses gesetzt),
2. Datei `/data/.ingest_token` (wird beim ersten Bedarf automatisch erzeugt).

So legst du den Token manuell fest:

1. Token erzeugen — einer der beiden Befehle genügt:
   - auf dem Server: `openssl rand -hex 24`
   - Windows/PowerShell: `[guid]::NewGuid().ToString("N") + [guid]::NewGuid().ToString("N")`
2. Im Server-Verzeichnis `/opt/spritmonitor-connector/web-gui/.env` die Zeile
   `INGEST_TOKEN=<wert>` eintragen (Root-Zugriff noetig).
3. Im selben Verzeichnis in der `docker-compose.yml` unter `environment:`
   diese Zeile ergaenzen:

       - INGEST_TOKEN=${INGEST_TOKEN:-}

   **Wichtig:** ohne diese Zeile erreicht der `.env`-Wert den Container
   nicht — compose reicht nur Variablen durch, die dort referenziert sind.
4. Anwenden: `docker compose up -d` (erzeugt den Container neu).
5. Pruefen: `docker exec spritmonitor-gui printenv INGEST_TOKEN` muss den
   Wert aus der `.env` ausgeben.
6. Dieselbe Werte in das HA-Add-on unter `gui_push_token` eintragen.

**Rotieren:** Wert in der `.env` ändern, `docker compose up -d`, und die
Add-on-Option aktualisieren.

**Fallback ohne `.env`:** Sind weder `INGEST_TOKEN` gesetzt noch die Datei
vorhanden, erzeugt die GUI bei der ersten Ingest-Anfrage automatisch einen
Token nach `/data/.ingest_token`. Lesen (Docker-Gruppe reicht):

    docker exec spritmonitor-gui cat /data/.ingest_token

**Einrichtung**

1. Token wie oben festlegen (empfohlen ueber die `.env`).
2. Im Add-on unter den Optionen (Abschnitt „Deine Optionen“ ganz oben)
   `gui_push_url` + `gui_push_token` eintragen und das Add-on neu starten.
   Beim ersten Start werden alle vorhandenen Sessions als Seed an die GUI
   gepusht.

Ohne gesetzte URL passiert nichts (Feature bleibt still inaktiv).

**Hinweis zur Reihenfolge:** Die HA-Options-UI zeigt bei bestehenden
Installationen die gespeicherte Reihenfolge der Optionen — ein Add-on-
Update ändert sie nicht. Wer umsortieren will, verschiebt die Zeilen im
HA-Options-Editor (der Editor ist frei formatierbar); frische
Installationen starten in der Repo-Reihenfolge.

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

## Dashboard-Button fuer den SM-Import (seit 26.12.15)

Der SM-Import («Ladehistorie von Spritmonitor laden») laesst sich aus HA
zweimal ausloesen:

1. **Option:** `import_sm_on_start: true` — der idempotente Import laeuft
   beim Add-on-Start (fuellt nur fehlende Felder, Dedupe wie ueblich).
2. **Dashboard-Button:** per `shell_command` + `input_button` + Automation,
   der Befehl triggert sofort dieselbe Command-Queue:

   ```yaml
   # configuration.yaml
   shell_command:
     spritmonitor_ladehistorie_import: >-
       curl -sf -X POST http://localhost:8091/command
       -H "Content-Type: application/json"
       -d '{"action": "import_sm"}'

   input_button:
     spritmonitor_ladehistorie:
       name: "Ladehistorie von Spritmonitor laden"

   automation:
     - alias: "Spritmonitor: Ladehistorie-Import triggern"
       trigger:
         - platform: state
           entity_id: input_button.spritmonitor_ladehistorie
       action:
         - service: shell_command.spritmonitor_ladehistorie_import
   ```

   Im Dashboard: Button-Karte fuer `input_button.spritmonitor_ladehistorie`.
   Ist in den Add-on-Optionen ein `api_token` gesetzt, den Header
   `-H "Authorization: Bearer <token>"` an curl anhaengen.

## Zeiten & Ladedauer (seit 26.12.7)

- Importierte Spritmonitor-Einträge enthalten kein Uhrzeit-Feld (die API
  liefert und akzeptiert nur das Datum). Das Add-on übernimmt deshalb
  die **echte Startzeit aus der HA-Historie**, wenn am jeweiligen Tag ein
  Ladevorgang erkannt wurde; andernfalls steht der Platzhalter 18:00
  (die HA-Historie reicht nur ~10 Tage zurück).
- Beides lässt sich in der Web-GUI manuell korrigieren: Ladedauer
  (`95`, `1:35` oder `1:35:20`) und Startzeit (`HH:MM` oder `HH:MM:SS`,
  das Datum bleibt). Rein lokale Korrekturen: die Dauer geht beim Upload
  als `charging_duration` (Minuten) an Spritmonitor; die Startzeit bleibt
  lokal, weil die API kein Zeit-Feld kennt.
## Historien-Import aus HA-Export-CSV (seit 26.12.16)

Die HA-Historie reicht beim Starten des Add-ons oft nicht weit genug
zurueck (Recorder-Purge); aeltere Sessions stehen dann mit dem
18:00-Platzhalter da. Ab 26.12.16 kann ein **HA-Export der SOC-
Historie** als CSV nachgeladen werden:

1. Export erzeugen (Spalten `entity_id,state,last_changed`; Stempel
   duerfen UTC sein) — z. B. ueber die REST-API
   `/api/history/period` mit einem Long-Lived-Token, oder manuell
   extrahiert.
2. Import ausloesen:

   ```bash
   curl -X POST http://<HA>:8091/command \
     -H "Authorization: Bearer <api_token>" \
     -H "Content-Type: application/json" \
     -d "{\"action\": \"import_ha_csv\", \"csv\": \"<CSV-Inhalt>\"}"
   ```

   (Alternativ einmal im HA-Add-on-Log pruefen: die Aktion meldet
   korrigierte Sessions und Tage ohne HA-Fenster.)
3. Regel: nur 18:00-Platzhalter ohne manuelle Zeit werden
   korrigiert; Start/Ende/Dauer/SOC folgen dem SOC-Anstiegs-Fenster
   der CSV (HA > manuell > SM); die Antwort listet `fixed` und
   `skipped_no_ha_window`.
