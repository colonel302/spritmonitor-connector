# Changelog — HA App (spritmonitor-connector)

## v0.1.23

- Backfill-Fix: SOC/Odometer werden jetzt in BEIDEN Richtungen
  gesucht. Vorher: Wenn der SOC-Sensor Sekunden vor Session-Ende
  letztmalig aktualisierte (haeufig bei Ladeende), wurde die
  Session mit 'ohne SOC-Daten' verworfen — statt hochgeladen zu
  werden (Fallback: letzter Sample VOR dem Session-Ende)

## v0.1.22

- 404-Handling: fehlende Entities werden nur EINMAL pro Entity mit
  klarem Hinweis gemeldet (ID geaendert? Optionen pruefen) statt
  Log-Flut jede Minute

## v0.1.21

- Diagnose-Endpoint /diagnose: meldet genau, was die Recorder-Historie
  fuer einen Zeitraum zurueckgibt (Samples, Zeitspanne, Max/Wert)

## v0.1.20

- AC/DC-Schwelle von 15 auf 30 kW erhoeht:
  22-kW-AC-Lader (Drehstrom) wird jetzt korrekt als AC erkannt

## v0.1.19

- AC/DC-Erkennung: charge_info wird automatisch gesetzt
  (Spitzenleistung > 15 kW = dc, sonst ac)

## v0.1.18

- attributes-Feld: Reifenart (auto: Okt-Mrz=Winter, Apr-Sep=Sommer; manuell: tire_type),
  Fahrstil (Standard normal; manuell: driving_style), Klima (Standard an; manuell: climate_on)

## v0.1.17

- /vehicle-Endpoint: tachometer + trip aus vehicles.json (tripsum)

## v0.1.16

- /vehicle-Endpoint liefert jetzt auch 'config' (getconfig.json:
  Fahrzeugart, Kraftstoff, Modellname, Getriebe, Baujahr, Leistung, Batterie)

## v0.1.15

- Bild-URL: Fallback auf https://www.spritmonitor.de/pics/vehicle/{id}.jpg
- /vehicle-Endpoint liefert jetzt auch make + model

## v0.1.14

- Fahrzeugname: nutzt jetzt 'sign' (Kennzeichen) statt 'name' — vehicles.json liefert make/model/sign
- Bild: prueft image_url, image, picture

## v0.1.13

- Bugfix: NameError 'opts is not defined' in resolve_vehicle_tank
  (Fahrzeugdaten werden jetzt ueber self.vehicle_name/image gespeichert)

## v0.1.12

- /vehicle-Endpoint: Fahrzeugdaten (Name/Kennzeichen/Bild) fuer Web-GUI
- resolve_vehicle_tank merkt sich Name + Bild des Fahrzeugs

## v0.1.11

- ports: 8091/tcp exponiert — API von aussen erreichbar (fuer Web-GUI auf anderem Server)

## v0.1.10

- Web-GUI: Port-Doku korrigiert (8091 statt 8090), API-Kommentar praezisiert
- Versionierung getrennt: HA-App und Web-GUI haben eigene VERSION-Dateien

## v0.1.9

- run.sh: Shebang zurueck auf #!/bin/sh (python:alpine hat kein bashio/with-contenv)
  (behebt 'exec /run.sh: no such file or directory')

## v0.1.8

- run.sh: LF-Zeilenenden erzwungen (.gitattributes + normalisiert)
  (behebt 'exec /run.sh: no such file or directory')

## v0.1.7

- Dockerfile: run.sh mit LF-Zeilenenden (sed 's/\r\$//') — behebt 'exec /run.sh: no such file or directory'

## v0.1.6

- run.sh: mit-contenv bashio — SUPERVISOR_TOKEN wird jetzt korrekt geerbt
  (behebt 'Not permitted API access' / HTTP 401 beim Sensor-Zugriff)

## v0.1.5

- homeassistant_api: true — Add-on darf jetzt auf die HA-Core-API zugreifen
  (behebt HTTP 401 beim Auslesen der Sensoren)

## v0.1.4

- Bugfix: Tanks werden jetzt ueber /vehicle/{id}/tanks.json geholt
  (vehicles.json liefert sie nicht immer — IndexError behoben)

## v0.1.3

- Bugfix: IndexError wenn Fahrzeug keine Tanks hat — jetzt klare Fehlermeldung

## v0.1.2

- Bugfix: resolve_vehicle_tank behandelt jetzt List- und Dict-Antworten der API
- Top-Level-Fehlerfänger mit Traceback-Ausgabe im Log
- Token-Fehlermeldung praezisiert (nur sm_bearer_token fehlt)

## v0.1.1

- ANLEITUNG.md: vollstaendige Konfigurationsreferenz (alle Optionen mit Pflicht/Standard/Beschreibung)
- App-Terminologie (Apps statt Add-ons)
- history_start/history_end: Schema-Korrektur (str? statt date? — Supervisor akzeptiert date nicht)

## v0.1.0

Erstes Release:

- Ladesessions aus MB2020 -> Spritmonitor (kWh, km-Stand, SOC, Leistung, Dauer)
- Historischer Backfill fuer frei waehlbaren Zeitraum
- Token direkt in den App-Optionen eintragbar (`sm_bearer_token`; der
  offizielle Community-App-Token ist vorkonfiguriert)
- Secrets-Datei als Alternative (hat Vorrang, falls vorhanden)
- Web-GUI zur Session-Verwaltung (Gesamtbetrag nachtragen, loeschen, Sync)
- HTTP-API auf Port 8091 (`api_port` / `api_token`)
- Manuelle Kosteneintraege via `costs.json` (costnote API)