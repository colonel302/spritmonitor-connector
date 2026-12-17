# Changelog

## v0.1.10

- Token koennen jetzt direkt in den App-Optionen eingetragen werden
  (`sm_bearer_token` / `sm_app_token`) — keine secrets-Datei noetig.
- Secrets-Datei hat weiterhin Vorrang, falls vorhanden.
- CHANGELOG.md ergaenzt (wird im Update-Dialog angezeigt).

## v0.1.9

- `load_secrets()` sucht jetzt auch `/data/secrets.json` als Fallback
  (Add-on-Ordner statt nur `.config/`).
- Changelog-Feld in `config.yaml` ergaenzt.

## v0.1.7

- Dockerfile legt `/data/.config/` + `secrets.example.json` beim
  Image-Build an.
- Spritmonitor-Token-Doku korrigiert: offizieller Community-Token
  statt totem Request-Link.

## v0.1.6

- App als `experimental` markiert (`stage: experimental`) — zeigt das
  Badge im HA App Store.

## v0.1.5

- Web-GUI-Konfiguration ueber lokale `.env`-Datei (`.env.example` als
  Vorlage, `.gitignore`-geschuetzt).

## v0.1.4

- `version`-Feld aus `docker-compose.yml` entfernt (obsolet in Compose V2).

## v0.1.3

- Web-GUI laeuft jetzt auf Port 8091 (8090 war belegt).
- `docker-compose.yml` und README erklaeren CONNECTOR_URL/CONNECTOR_TOKEN.

## v0.1.2

- Web-GUI zur Session-Verwaltung (Gesamtbetrag nachtragen, loeschen,
  Sync starten).
- Connector mit HTTP-API auf Port 8091 (`api_port` / `api_token`).
- Manuelle Kosteneintraege via `costs.json` (costnote API).

## v0.1.1

- Schritt-fuer-Schritt-Anleitung (`ANLEITUNG.md`).

## v0.1.0

- Erstes Release: Ladesessions aus MB2020 -> Spritmonitor,
  historischer Backfill, Secrets-/Config-Vorlagen.