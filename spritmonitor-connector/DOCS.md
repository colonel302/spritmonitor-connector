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