# Spritmonitor Connector

Erkennt Ladesessions aus den mbapi2020-Sensoren und trägt jede abgeschlossene
Session als Ladevorgang zu Spritmonitor ein (kWh, km-Stand, SOC, Ø-Leistung,
Dauer, optional Preis).

## Token

1. App-Token anfordern: <https://www.spritmonitor.de/de/request_apptoken.html>
2. Bearer-Token erstellen: <https://www.spritmonitor.de/de/my_account/change_password.html>
3. **Lokale Datei** `/data/.config/secrets.json` anlegen (Vorlage: `.config/secrets.example.json`):
   ```json
   {
     "sm_bearer_token": "DEIN_TOKEN",
     "sm_app_token": "DEINE_APP_ID"
   }
   ```
   Pfad per Option `secrets_file` änderbar. **Niemals committen!**

## Historischer Abgleich

`history_start` / `history_end` (Format `JJJJ-MM-TT HH:MM`) setzen und Add-on
starten. Optional `history_only: true` für einen einmaligen Lauf.
Duplikate sind durch deterministische `clientid` + lokale Upload-Liste verhindert.

Details: siehe README im Repository-Root.