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

## Historischer Abgleich

`history_start` / `history_end` (Format `JJJJ-MM-TT HH:MM`) setzen und Add-on
starten. Optional `history_only: true` für einen einmaligen Lauf.
Duplikate sind durch deterministische `clientid` + lokale Upload-Liste verhindert.

Details: siehe README im Repository-Root.