# Changelog-Archiv — spritmonitor-connector

Dieses Archiv sammelt die Changelog-Einträge aller älteren Versionen
(rekonstruiert aus der Git-Historie). Die **aktuelle** Version steht pro
Komponente in ihrer CHANGELOG.md; die komplette Historie lebt zusätzlich
in den Commits auf main.

---

## HA App (spritmonitor-connector)

### v0.1.45

- Neuer Command `set_duration`: Ladedauer manuell setzen (Minuten oder
  `H:MM`, Komma erlaubt); `duration_manual`-Flag schützt die manuelle
  Dauer vor Überschreiben beim nächsten Import; Ø-Leistung wird aus
  der neuen Dauer neu berechnet; rein lokale Korrektur (kein
  `changed`-Status)
- Neuer Command `reset_changed`: Status `changed` → `uploaded`
  (Änderungs-Warnung verwerfen, Werte bleiben erhalten)
- `import_sm` überschreibt manuell gesetzte Ladedauern nicht mehr

### v0.1.44

- `set_charge_type` setzt bei einer Ladetyp-Korrektur nicht mehr den
  Status `changed` — wie Start-SOC und km-Stand ist jetzt auch der
  Ladetyp eine rein lokale Korrektur (er wird nur beim Upload nach
  Spritmonitor mitgesendet, und dort lässt sich ein Eintrag ohnehin
  nicht mehr editieren)

### v0.1.43

- Neuer Command `set_station`: Anbieter/Ladesäule einer Session lokal
  setzen (wird beim Upload als `stationname` an Spritmonitor
  übergeben)
- `upload_session` speichert den übergebenen Anbieter jetzt auch auf
  der Session — bisher ging er nur an Spritmonitor verloren

### v0.1.42

- `set_soc` akzeptiert jetzt zusätzlich den **Ziel-SOC** (`end_soc`):
  Kommastelle, 0–100, eine Nachkommastelle; der Ziel-SOC wird beim
  Upload nach Spritmonitor als `percent` mitgesendet
- `set_soc` und `set_charge_type` geben den Session-Status zurück
  (`session_status`), damit die Web-GUI das Badge ohne Reload
  aktualisieren kann
- Upload ohne Ziel-SOC bricht jetzt mit klarer Meldung ab („Ziel-SOC
  fehlt") statt mit einem unklaren Fehler (`round(None)`)

### v0.1.41

- Bearbeitung von Start-SOC und km-Stand setzt den Status einer
  Session NICHT mehr auf `changed` — beide Felder sind rein lokal
  (Spritmonitor kennt den Start-SOC nicht, km-Korrekturen dort laufen
  manuell). Das Badge bleibt Änderungen vorbehalten, die tatsächlich
  auf Spritmonitor übertragen werden (Preis, Ladetyp)

### v0.1.40

- **AC/DC-Schwelle 30 → 23 kW** (Drehstrom-AC maximal 22 kW; eine
  25-kW-Spitze wird damit korrekt als DC erkannt)
- Neuer Command `set_charge_type`: Ladetyp (AC/DC) manuell pro Session
  setzen — die manuelle Wahl wird beim nächsten Import nicht mehr
  überschrieben
- Live-Sessions werden aus der Recorder-Rohhistorie verfeinert: echte
  Spitzenleistung (statt Session-Mittel) und echte Dauer ohne die
  10-Minuten-Grace-Phase; Ø-Leistung und AC/DC-Ableitung daraus
  berechnet
- `set_soc` akzeptiert eine Nachkommastelle (z. B. 50.7) statt nur
  Ganzzahlen
- Wird eine bereits uploadete Session bearbeitet (Kosten, Ladetyp,
  km, Start-SOC), erhält sie den Status `changed` (Web-GUI zeigt dann
  ein „geändert“-Badge)

### v0.1.39

- Neuer Command `set_soc`: Start-SOC einer Session manuell setzen
  (nur Web-GUI-Anzeige, kein Feld auf Spritmonitor)

### v0.1.38

- `import_sm`: Ladetyp wird bei fehlendem `charge_info` aus der
  API-Leistung abgeleitet (> 30 kW = DC, sonst AC)
- `import_sm`: vorhandene Sessions werden zusätzlich über Tag + kWh
  gefunden — Sessions ohne `sm_id` erhalten `sm_id`, Ladedauer,
  Leistung und Ladetyp nachgetragen

### v0.1.37

- `import_sm`: Ladetyp `charge_type` pro Session — aus `charge_info` der
  Spritmonitor-API beim Import (gilt für neue und vorhandene Sessions),
  für Live-/Backfill-Sessions aus der Spitzenleistung (> 30 kW = DC);
  Grundlage für den Ladezeit-Filter der Web-GUI
- `import_sm`: wenn die API keine Dauer liefert, greift ein Fallback von
  60 Minuten, damit die Ladedauer-Charts der Web-GUI nicht leer bleiben

### v0.1.36

- `import_sm`: Einträge ohne Energiemenge (0 kWh) werden übersprungen —
  Platzhalter-/Anmelde-Einträge auf Spritmonitor erscheinen nicht mehr
  als Ladevorgang (z. B. der 0-kWh-Eintrag vom 12.10.)
- `import_sm`: die Bereinigung entfernt zusätzlich vorhandene Sessions
  ohne kWh aus dem State
- `import_sm`: für bereits importierte Sessions werden Ladedauer
  (`charging_duration`), Ladeleistung (`charging_power`) und End-SOC
  (`percent`) aus der API nachgezogen — frühere Importe mit pauschalen
  30 Minuten lassen sich so ohne erneuten Abbruch korrigieren

### v0.1.35

- `import_sm`: Ladedauer aus dem API-Feld `charging_duration` übernommen
  statt pauschal 30 Minuten; `charging_power` und `percent` ebenso
- `import_sm`: Dedup über Tag + kWh vorhandener Sessions; bereinigt
  vorhandene Duplikate beim Importstart
- Preisfeld: API-Schema liefert `cost`, `price` nur Fallback

### v0.1.34

- `import_sm` wertet das Preisfeld `price` der Spritmonitor-List-API
  aus; erneuter Importtrigger trägt fehlende Preise für bereits
  vorhandene Einträge nach

### v0.1.33

- Neuer Command `import_sm`: importiert Ladeeinträge direkt von der
  Spritmonitor-List-API (`/vehicle/{id}/fuelings.json`, API 1.4.1) in
  die GUI-Sessions-Liste — für ältere Ladevorgänge jenseits der
  ~10-tägigen HA-Historie. Nur Strom-Einträge (fuelsortid 19),
  Dedup über `sm_id` und Session-Key, Status `uploaded`

### v0.1.32

- Neuer Command `import_last`: übernimmt die letzte Ladesession aus der
  HA-Historie (~7 Tage) als GUI-Session, ohne Upload

### v0.1.31

- `odo_manual`-Flag: manuell gesetzter km-Stand einer Session bleibt
  bei späteren Sensor-Syncs erhalten

### v0.1.30

- Neuer Command `set_odometer`: km-Stand pro Session manuell setzen
  (nur Web-GUI-Chart, wird nicht zu Spritmonitor übertragen)

### v0.1.29

- Status-Farbschema (grün uploaded / blau nicht gesendet / gelb
  fehlende Daten / rot Fehler); Fehler-Status bei upload-Fehlschlag

### v0.1.28

- Gemessene Energie: neue Option `energy_entity` (zaehlender kWh-Sensor,
  z. B. mbapi2020 „Ingesamt geladene Energie"). Pro Session wird das
  Sensor-Delta als gemessene Ladeenergie verwendet; fehlt der Sensor
  oder das Delta (z. B. Sensor-Reset), faellt der Wert auf die
  SOC-Schaetzung zurueck
- Live-Sessions merken den Sensorwert beim Start; der Backfill wertet
  die Sensor-Historie pro Session-Fenster aus

### v0.1.27

- Standheizung als Extra: im Automatik-Modus (Standard) wird in den
  Wintermonaten Oktober–April das Attribut `heating` übertragen;
  manuell steuerbar über die Option `heating` (on|off)
- Ladesäule/Anbieter: `stationname` kann pro Eintrag übergeben werden
  (Standard weiterhin „Home"); optional wird `location` mitgesendet

### v0.1.26

- **Neuer Ablauf:** Ladeeinträge werden nicht mehr automatisch mit
  SOC-Schätzung hochgeladen. Die Erstellung erfolgt stattdessen
  einmalig mit finalen Werten (kWh + Preis) aus der Web-GUI —
  die Spritmonitor-API kennt kein Update, bestehende Einträge lassen
  sich daher nicht nachträglich korrigieren
- Neue Option `auto_upload` (Standard: aus): automatischer Upload mit
  SOC-Schätzung wieder aktivierbar
- API: `upload_session`-Kommando und `/command_result`-Endpoint;
  der Hauptloop verarbeitet Kommandos jetzt sofort statt mit bis zu
  60 s Verzögerung

### v0.1.25

- Reifen-Automatik: `tire_type: auto` wird jetzt korrekt als Automatik-Modus
  behandelt (fiel bisher auf Sommerreifen zurück); Automatik-Zeitraum jetzt
  **Oktober–April = Winterreifen**
- Neu: Parameter `streets` (Standard `city,autobahn,land`) — Straßentypen
  werden an Spritmonitor übertragen

### v0.1.24

- Backfill-Sessions werden jetzt zusaetzlich in die GUI-Sessions-Liste
  aufgenommen (bisher: zu Spritmonitor hochgeladen, in der Web-GUI aber
  unsichtbar — `/sessions` blieb bei Backfill leer)

### v0.1.23

- Backfill-Fix: SOC/Odometer werden jetzt in BEIDEN Richtungen
  gesucht. Vorher: Wenn der SOC-Sensor Sekunden vor Session-Ende
  letztmalig aktualisierte (häufig bei Ladeende), wurde die
  Session mit „ohne SOC-Daten" verworfen — statt hochgeladen zu
  werden (Fallback: letzter Sample VOR dem Session-Ende)

### v0.1.22

- 404-Handling: fehlende Entities werden nur EINMAL pro Entity mit
  klarem Hinweis gemeldet (ID geaendert? Optionen pruefen) statt
  Log-Flut jede Minute

### v0.1.21

- Diagnose-Endpoint /diagnose: meldet genau, was die Recorder-Historie
  fuer einen Zeitraum zurueckgibt (Samples, Zeitspanne, Max/Wert)

### v0.1.20

- AC/DC-Schwelle von 15 auf 30 kW erhoeht:
  22-kW-AC-Lader (Drehstrom) wird jetzt korrekt als AC erkannt

### v0.1.19

- AC/DC-Erkennung: charge_info wird automatisch gesetzt
  (Spitzenleistung > 15 kW = dc, sonst ac)

### v0.1.18

- attributes-Feld: Reifenart (auto: Okt-Mrz=Winter, Apr-Sep=Sommer; manuell: tire_type),
  Fahrstil (Standard normal; manuell: driving_style), Klima (Standard an; manuell: climate_on)

### v0.1.17

- /vehicle-Endpoint: tachometer + trip aus vehicles.json (tripsum)

### v0.1.16

- /vehicle-Endpoint liefert jetzt auch 'config' (getconfig.json:
  Fahrzeugart, Kraftstoff, Modellname, Getriebe, Baujahr, Leistung, Batterie)

### v0.1.15

- Bild-URL: Fallback auf https://www.spritmonitor.de/pics/vehicle/{id}.jpg
- /vehicle-Endpoint liefert jetzt auch make + model

### v0.1.14

- Fahrzeugname: nutzt jetzt 'sign' (Kennzeichen) statt 'name' — vehicles.json liefert make/model/sign
- Bild: prueft image_url, image, picture

### v0.1.13

- Bugfix: NameError 'opts is not defined' in resolve_vehicle_tank
  (Fahrzeugdaten werden jetzt ueber self.vehicle_name/image gespeichert)

### v0.1.12

- /vehicle-Endpoint: Fahrzeugdaten (Name/Kennzeichen/Bild) fuer Web-GUI
- resolve_vehicle_tank merkt sich Name + Bild des Fahrzeugs

### v0.1.11

- ports: 8091/tcp exponiert — API von aussen erreichbar (fuer Web-GUI auf anderem Server)

### v0.1.10

- Web-GUI: Port-Doku korrigiert (8091 statt 8090), API-Kommentar praezisiert
- Versionierung getrennt: HA-App und Web-GUI haben eigene VERSION-Dateien

### v0.1.9

- run.sh: Shebang zurueck auf #!/bin/sh (python:alpine hat kein bashio/with-contenv)
  (behebt 'exec /run.sh: no such file or directory')

### v0.1.8

- run.sh: LF-Zeilenenden erzwungen (.gitattributes + normalisiert)
  (behebt 'exec /run.sh: no such file or directory')

### v0.1.7

- Dockerfile: run.sh mit LF-Zeilenenden (sed 's/\r\$//') — behebt 'exec /run.sh: no such file or directory'

### v0.1.6

- run.sh: mit-contenv bashio — SUPERVISOR_TOKEN wird jetzt korrekt geerbt
  (behebt 'Not permitted API access' / HTTP 401 beim Sensor-Zugriff)

### v0.1.5

- homeassistant_api: true — Add-on darf jetzt auf die HA-Core-API zugreifen
  (behebt HTTP 401 beim Auslesen der Sensoren)

### v0.1.4

- Bugfix: Tanks werden jetzt ueber /vehicle/{id}/tanks.json geholt
  (vehicles.json liefert sie nicht immer — IndexError behoben)

### v0.1.3

- Bugfix: IndexError wenn Fahrzeug keine Tanks hat — jetzt klare Fehlermeldung

### v0.1.2

- Bugfix: resolve_vehicle_tank behandelt jetzt List- und Dict-Antworten der API
- Top-Level-Fehlerfänger mit Traceback-Ausgabe im Log
- Token-Fehlermeldung praezisiert (nur sm_bearer_token fehlt)

### v0.1.1

- ANLEITUNG.md: vollstaendige Konfigurationsreferenz (alle Optionen mit Pflicht/Standard/Beschreibung)
- App-Terminologie (Apps statt Add-ons)
- history_start/history_end: Schema-Korrektur (str? statt date? — Supervisor akzeptiert date nicht)

### v0.1.0

Erstes Release:

- Ladesessions aus MB2020 -> Spritmonitor (kWh, km-Stand, SOC, Leistung, Dauer)
- Historischer Backfill fuer frei waehlbaren Zeitraum
- Token direkt in den App-Optionen eintragbar (`sm_bearer_token`; der
  offizielle Community-App-Token ist vorkonfiguriert)
- Secrets-Datei als Alternative (hat Vorrang, falls vorhanden)
- Web-GUI zur Session-Verwaltung (Gesamtbetrag nachtragen, loeschen, Sync)
- HTTP-API auf Port 8091 (`api_port` / `api_token`)
- Manuelle Kosteneintraege via `costs.json` (costnote API)

---

## Web-GUI (spritmonitor-gui)

### v0.1.63

- **Ladeverteilung AC/DC:** neuer Donut neben der Status-Verteilung
  (grün = AC, orange = DC; Tooltip mit Anzahl und Prozentanteil);
  die Chart-Reihe besteht jetzt aus drei gleich großen Panels
- **Punkte nach Ladetyp:** im Chart „Ladeleistung vs. Dauer“ sind die
  Punkte grün (AC) / orange (DC) — konsistent zu Ladedauer-Chart und
  Karten-Badges

### v0.1.62

- **Ladedauer editierbar:** neues Feld „Dauer“ im Bearbeitungsmodus
  (Minuten oder `H:MM`); Ø-Leistung wird automatisch neu berechnet
- **„Änderung zurücksetzen“-Button** an der „geändert“-Warnung:
  verwarf die Warnung ohne Seiten-Reload, Werte bleiben erhalten

### v0.1.61

- Das farbige Ladetyp-Badge (grün AC / orange DC) wird nach dem
  Speichern direkt in der Karte aktualisiert — kein Reload nötig;
  Ladetyp-Korrekturen sind reine lokale Felder (kein Upload-Zwang,
  kein „geändert“-Status)

### v0.1.60

- **AC/DC-Farbschema** (De-facto-Konvention: grün = AC, orange = DC —
  einen offiziellen Standard gibt es nicht): Ladetyp-Badge auf den
  Karten und Balken im Ladedauer-Chart werden nach Ladetyp gefärbt
- **Dropdown-Labels:** Anbieter-Filter „Gesamt“ → „Alle“;
  Ladedauer-Filter „Gesamt“ → „AC/DC“ mit farbigen Kreisen (🟢 AC /
  🟠 DC)
- Datalist-Optionen erhalten schließende Tags

### v0.1.59

- **„Ladungen pro Anbieter (Top 5)“:** Das Panel zählt jetzt die
  Ladungen pro Anbieter (statt Einzel-Ladungen): Anbieter, Anzahl
  Ladungen, Summen-kWh und Summen-Preis, sortiert nach Anzahl.
  Datum-Spalte entfällt, Dauer entfällt (pro Anbieter sinnlos);
  Jahr-Filter weiterhin wirksam

### v0.1.58

- **Fix:** Das Top-5-Datenarray hieß `allSessions` wie schon der
  bestehende Kosten-Filter im selben Script-Block — der dopperte
  `const`-Namensraum löste einen SyntaxError aus, der Dark-Mode-Toggle
  und alle Charts mitriss. Umbenannt in `top5Data`

### v0.1.57

- **Anbieter-Vorschläge:** beide Anbieter-Eingabefelder (Upload und
  Bearbeitung) zeigen eine Autocomplete-Liste mit bekannten Anbietern
  (Home, EnBW, Mercedes, Aldi Nord, Kaufland, Lidl, …) plus allen
  bereits in Sessions verwendeten Namen
- **Neues Panel „Top 5 Ladungen (nach kWh)“:** filterbar nach Anbieter
  und Jahr (je „Gesamt“); Tabelle mit Datum, Anbieter, kWh, Dauer und
  Preis der fünf größten Ladungen
- **Mercedes** als Anbieter mit Logo ergänzt (mercedes-benz.de)

### v0.1.56

- **Gesamtpreis 30 % größer:** 1,25rem → 1,625rem (auf sehr schmalen
  Screens < 576 px bleibt er bei 1rem)

### v0.1.55

- **Reihenfolge der Kartenzeilen:** Anbieter (links) + Ø €/kWh
  (rechtsbündig, 2 Nachkommastellen) → zentrierter Gesamtpreis →
  SOC + Ladetyp / km → Notizen

### v0.1.54

- **Anbieter-Zeile:** Anbieter mit Logo und Ø €/kWh stehen jetzt
  nebeneinander (linksbündig)
- **Gesamtpreis eigene Zeile:** zentriert, fett, in der ursprünglichen
  großen Größe (1,25rem)
- **Platzhalter:** Fehlender Anbieter oder Preis wird durch einen
  unsichtbaren Platzhalter ersetzt — alle Ladekarten bleiben gleich
  hoch; lange Anbiernamen werden mit „…“ abgeschnitten

### v0.1.53

- **Anbieter-Zeile in Kennzahlen-Groesse:** Anbieter-Name,
  Gesamtpreis und Ø €/kWh erscheinen jetzt in derselben
  Schriftgröße wie die kWh-Werte der ersten Zeile (1,15rem, unter
  576 px: 0,85rem); das Anbieter-Logo wurde auf 20 px vergrößert

### v0.1.52

- **Ladekarten-Struktur neu:** Zeile 2 zeigt SOC + Ladetyp links und
  den km-Stand rechts daneben; Zeile 3 zeigt den Anbieter mit Logo
  links und Gesamtpreis inkl. Ø €/kWh rechts; Notizen folgen darunter.
  Der separate große Preis-Block entfällt

### v0.1.51

- **Kennzahlen-Zeile der Ladekarten vereinheitlicht:** kWh, Dauer und
  Ø kW in gleicher Schriftgröße, enger beieinander und garantiert in
  einer Zeile; auf sehr schmalen Screens (< 576 px) leicht verkleinert
- **Anbieter-Logos erweitert** um Aldi Nord, Kaufland, Lidl, Electra
  (go-electra.com) und Freshmile (freshmile.com); Teilvergleich
  funktioniert weiterhin („Kaufland GmbH“ trifft „kaufland“)

### v0.1.50

- **Anbieter und km-Stand wieder auf der Karte:** Info-Zeile unter der
  SOC-Zeile zeigt den gespeicherten Anbieter (mit Logo) und den
  km-Stand — jeweils nur wenn Wert vorhanden
- **Anbieter-Logos** über Anbieter→Domain-Zuordnung
  (EnBW, Allego, Ionity, Fastned, Tesla, Aral, Shell, Esso,
  TotalEnergies, ATU, Eneo, EWE); unbekannte Anbieter zeigen nur den
  Namen
- **Anbieter im Bearbeitungsmodus** änderbar (neues Feld, speichert
  ohne Reload); das Upload-Formular wird mit dem gespeicherten
  Anbieter vorbefüllt
- Dauerwert („2 h 26 min“) bleibt einspanig (kleinere Schrift,
  `text-nowrap`) — alle Ladekarten sehen gleich aus

### v0.1.49

- **Speichern ohne Seiten-Reload:** Ladetyp, SOC und km werden per
  `fetch` im Hintergrund gespeichert — Feedback als Toast, Status-Badge
  und SOC-Anzeige werden direkt in der Karte aktualisiert; der
  Bearbeitungsbereich bleibt offen für weitere Änderungen
- **Ziel-SOC-Feld** pro Session-Karte (neben dem Start-SOC); wird beim
  Upload als `percent` an Spritmonitor mitgesendet
- **Bearbeitungsmodus per Stift:** Ladetyp-, SOC- und km-Felder sind
  standardmäßig versteckt und werden über den Stift neben dem
  Status-Badge ein-/ausgeklappt — spart Platz auf der Karte

### v0.1.48

- **Fehler werden nicht mehr verschluckt:** alle Setz-Kommandos
  (Kosten, km, Ladetyp, Start-SOC) warten jetzt auf das echte
  Connector-Ergebnis (Nonce-Polling) — vorher wurde „queued" als
  Erfolg geflasht, auch wenn das Add-on das Kommando später ablehnte
  (z. B. „ungueltiger Start-SOC" oder altes Add-on ohne `set_soc`)
- Zahleneingaben verstehen deutsches Komma (`50,7` = `50.7`) — bei
  Start-SOC, km, Kosten, kWh und Preis

### v0.1.47

- **Responsive Pagination:** maximal 2 Zeilen, Karten pro Zeile folgt dem
  Grid (ab 992 px: 3, darunter: 2) — Karten pro Seite werden dynamisch
  berechnet, das Dropdown „Karten: 4/8/12" entfällt; Anpassung beim
  Resize, Pager wird ausgeblendet, wenn alles auf eine Seite passt

### v0.1.46

- **Sammel-Upload:** neuer Button „Alle zu Spritmonitor" überträgt die
  eingetragenen Werte (kWh, Preis, Station, Notiz) aller Karten in
  einem Rutsch (neue Route `/upload_all`); Karten ohne Preiseingabe
  werden übersprungen
- **Seiten-Pagination der Session-Karten:** Standard 4 Karten, per
  Dropdown auf 8/12 erweiterbar, Zurück/Weiter mit Seitenanzeige —
  Auswahl bleibt im Browser (localStorage)
- **Status `changed`:** wird eine bereits uploadete Session bearbeitet,
  erscheint ein orangenes „geändert"-Badge plus Warnhinweis — die API
  kann Einträge nicht korrigieren, ein erneuter Upload erzeugt einen
  NEUEN Eintrag auf Spritmonitor
- Start-SOC-Eingabe erlaubt eine Nachkommastelle (z. B. 50.7)
- Ladetyp AC/DC: Schwelle 23 kW, manuelle Wahl pro Karte über ein
  Dropdown (Badge mit ✎ für manuell gesetzt)

### v0.1.45

- Neue Eingabefelder „SOC“ pro Session: Start-SOC manuell nachtragen
  (nur Web-GUI-Anzeige, kein Spritmonitor-Feld)
- Session-Karte zeigt „–“ statt „None“ für fehlenden Start-/End-SOC
- Ø-Leistung auf der Session-Karte weicht auf kWh ÷ Dauer aus, wenn
  die API keine Ladeleistung liefert

### v0.1.44

- Chart „Ladeleistung vs. Dauer" war leer: das Datenarray enthielt
  keine Dauer-/Leistungsfelder — werden jetzt mitgeliefert

### v0.1.43

- Chart „Ladedauer pro Ladevorgang": filterbar nach Ladetyp
  (Gesamt/AC/DC, Standard: Gesamt) über ein Dropdown
- Chart „Ladeleistung vs. Dauer": Leistung wird aus `avg_power_kw`,
  `max_power_kw` oder kWh/Dauer ermittelt — der Chart bleibt auch für
  importierte Sessions ohne Leistungsdaten sichtbar

### v0.1.42

- Neuer Chart „Ladedauer pro Ladevorgang (letzte 14)": Balken mit
  gestrichelter grüner Ø-Linie, Dauer als h/min beschriftet
- Neuer Chart „Ladeleistung vs. Dauer (letzte 14)": Scatter-Diagramm
  (Dauer × Ø-Leistung) zur Einordnung der Ladevorgänge

### v0.1.41

- km-Chart: der Kauf-Basispunkt wird nur ergänzt, wenn an diesem Tag
  keine Session existiert — zuvor erschienen bei Übereinstimmung von
  `KM_BASE_DATE` und erster Session zwei Punkte mit demselben Datum
- kWh-Chart: gestrichelte grüne Durchschnittslinie über alle Sessions
  (identisch mit der KPI „Ø kWh / Session“)

### v0.1.40

- Neuer Button „Ladehistorie von Spritmonitor laden": holt alle
  Ladeeinträge von der Spritmonitor-List-API in die Sessions-Liste —
  für ältere Ladevorgänge jenseits der ~10-tägigen HA-Historie

### v0.1.39

- Chart umbenannt in „Gefahrene km seit Kauf"; überflüssige
  Differenz-Serie entfernt; Button „Letzte Ladung importieren (7 Tage)"

### v0.1.38

- Geglättete Kurve im km-Chart (monotone Interpolation)

### v0.1.37

- km-Eingabefeld pro Session-Karte (alimentiert den km-Chart, kein
  Spritmonitor-Feld)

### v0.1.36

- docker-compose gibt `KM_BASE_VALUE`/`KM_BASE_DATE` aus der `.env`
  an den Container weiter

### v0.1.35

- Chart-Achsen-/Legendenfarben werden beim Theme-Wechsel aktualisiert
  (`recolorChart()`); dunkler Text auf dunklem Hintergrund behoben

### v0.1.34

- km-Chart „Gefahrene km" mit Jahres-Filter; Basiswert konfigurierbar
  über `.env` (`KM_BASE_VALUE`/`KM_BASE_DATE`), keine hartcodierten
  Fahrzeugwerte

### v0.1.33

- Cache-Control `no-store` gegen veraltete zwischengespeicherte Seiten
  nach Deploys

### v0.1.32

- Status-Farbschema: gruen = uploaded, blau = nicht gesendet,
  gelb = fehlende Daten, rot = Fehler (Badges und Donut-Chart)
- Donut-Farben werden namesbasiert zugeordnet (vorher positional —
  bei abweichender Statusreihenfolge vertauschte Farben)
- Deutsche Status-Labels im Chart und auf den Badges

### v0.1.31

- Hinweis im Upload-Formular unterscheidet jetzt „gemessene Energie
  (Sensor)" von „SOC-Schaetzung" (Feld `measured` der Session)

### v0.1.30

- Durchschnittskosten pro kWh: neue KPI-Karte „Ø €/kWh"
  (Gesamtkosten ÷ GesamtkWh) sowie pro Session in der
  Kostenanzeige („· Ø 0,391 €/kWh")
- KPI-Zeile bricht jetzt responsiv um (flex-wrap), um die
  fünfte Karte aufnehmen zu können

### v0.1.29

- Session-Dauer wird in Stunden + Minuten mit Sekunden in Klammern
  angezeigt (z. B. „2 h 25 min (44 s)"); an Spritmonitor wird weiterhin
  die ganzzahlige Minutenangabe (`charging_duration`) uebergeben

### v0.1.28

- Upload-Formular: Feld „Anbieter / Ladesäule" (`stationname`) — der
  Wert wird auf dem Spritmonitor-Eintrag hinterlegt

### v0.1.27

- Session-Karten: Formular für die tatsächlichen Lade-Werte
  (kWh, Preis, Notiz); das Übertragen erstellt den Spritmonitor-
  Eintrag mit diesen finalen Werten
- Das Übertragen wartet auf das Connector-Ergebnis und meldet
  Erfolg oder Fehler (Polling über `/command_result`,
  Nonce-Abgleich)

### v0.1.26

- Link: Fahrzeug-Header → Spritmonitor-Fahrzeugseite
- Button „Auf Spritmonitor" auf jeder Session-Karte (Spritmonitor bietet
  keine Deep-Links auf einzelne Einträge; Einträge stehen auf der
  Fahrzeugseite, neueste zuerst)

### v0.1.25

- Header komplett neu gebaut: Bild + Kennzeichen links, Modell + Specs rechts
- Kennzeichen-SVG wie vor zwei Versionen (inline-flex, Höhe 26px aus CSS)

### v0.1.24

- Kennzeichen: inline height 26px Fix (war 4px due to flex-stretch)

### v0.1.23

- Kennzeichen: eigene Spalte unter dem Profilbild (vehicle-image-column)

### v0.1.22

- Kennzeichen unter das Profilbild verschoben

### v0.1.21

- KPI-Reihe: row-gap 0 + feste Slot-Hoehe — Werte exakt in einer Linie

### v0.1.20

- KPI-Reihe: Grid-Zeilenhoehe angepasst (36/30/48/22px) + min-height 150px
  Alle Werte/Symbole/Untertitel exakt in einer Linie

### v0.1.19

- Profilbild: min-height 100% (fillt Header-Hoehe)
- Tacho + Strecke zu Basisdaten hinzugefuegt

### v0.1.18

- Kennzeichen: width auto (weisse Pixel hinter 33E behoben)

### v0.1.17

- Footer-Version dynamisch aus VERSION-Datei (app.py get_version())

### v0.1.16

- Kennzeichen: SVG flex-shrink 0 (weisse Pixel Fix)

### v0.1.15

- Kennzeichen: SVG-Hoehe fest 22px (nicht mehr 100% — border-box Fix)
  behebt weisse Pixel ueber/unter dem blauen Streifen

### v0.1.14

- KPI-Reihe: Grid-Layout mit festen Zeilenhoehe — Dropdown, Symbol, Wert und
  Untertitel aller Karten auf identischer Hoehe (in einer Linie)

### v0.1.13

- Kennzeichen: SVG height 100% (weisse Pixel behoben)
- Dropdown UBER dem € Symbol (nicht darunter)
- KPI-Karten: justify-content center + gap (Werte in einer Linie)

### v0.1.12

- Kennzeichen: SVG display block fix (weisse Pixel ueber blauem Teil behoben)

### v0.1.11

- Dropdown unter dem € Symbol (nicht mehr daneben)
- KPI-Karten: Werte/Symbole/Untertitel in einer Linie (flexbox mit space-between)

### v0.1.10

Zusammenfassung aller Aenderungen seit v0.1.9:

- **Kennzeichen:** Exakter SVG-Quelltext von spritmonitor.de (26px Hoehe, 113px Breite,
  mit trans.png Trennbildern und SVG-Pfaden fuer die Buchstaben)
- **Profilbild:** Füllt die volle Header-Höhe (height 100%, object-fit cover)
- **KPI-Reihe:** Alle Karten gleiche Hoehe (Flexbox mit min-height, unabhaengig vom Dropdown)
- **Charts:** Beide Panels exakt gleich hoch (fixe 340px)
- **Getriebe/Leistung:** Rechts im blauen Header-Feld
- **Dark Mode:** Toggle mit localStorage, Chart-Anpassung
- **Datumsfelder:** datetime-local mit Kalenderauswahl + "Heute"-Button
- **Kosten-Filter:** Dropdown Gesamt/Jahr

### v0.3.9

- Kennzeichen: 26px Hoehe, 113px Breite (wie spritmonitor.de)
- Profilbild: height 100% + object-fit cover (fillt Header-Hoehe)

### v0.3.8

- Kennzeichen: Exakter SVG-Quelltext von spritmonitor.de (mit trans.png Trennbildern)
- Profilbild: width auto + max-width 200px (dynamische Hoehe via align-self stretch)

### v0.3.7

- Kennzeichen: SVG-basiert wie spritmonitor.de (22px Hoehe, 105px Breite)
- Profilbild: height auto + align-self stretch (fillt Header-Hoehe)
- KPI-Reihe: alle Karten gleiche Hoehe (flexbox mit min-height)

### v0.3.6

- Kennzeichen: 26px Hoehe, 14.4px Schrift — exakt wie auf spritmonitor.de
- Arial Font statt Arial Narrow

### v0.3.5

- Kennzeichen: 52px Hoehe, 1.3rem Schrift — gleiche Groesse wie auf spritmonitor.de

### v0.3.4

- Profilbild: füllt die volle Header-Höhe (align-self stretch, object-fit cover)
- Kennzeichen: 64px Hoehe, echte EU-Proportionen (520x110mm Ratio)
- Charts: beide Panels exakt gleich hoch (fixe 340px, unabhaengig vom Dropdown)

### v0.3.3

- Kennzeichen: width auto + flex-shrink 0 (nicht mehr gestreckt)
- vehicle-info: align-items flex-start

### v0.3.2

- Kennzeichen: width fit-content (nicht mehr gestreckt)
- Schrift 1.8rem, padding erhoeht

### v0.3.1

- Kennzeichen: 140px Hoehe, groessere Schrift (1.8rem)
- Profilbild: 140px Hoehe (gleiches Mass wie Kennzeichen)
- Getriebe/Leistung: linksbuendig neben Kennzeichen (nicht rechts)
- Layout: besseres Spacing

### v0.3.0

- Kennzeichen: Hoehe 110px (wie Bild), groessere Schrift
- Profilbild: 110px Hoehe (gleiches Mass wie Kennzeichen)
- Getriebe + Leistung rechts im blauen Feld
- Charts: gleiche Hoehe durch h-100

### v0.2.9

- Fahrzeug-Header zeigt jetzt Basisdaten (Fahrzeugart, Kraftstoff, Modellname,
  Getriebe, Baujahr, Leistung, Batterie, Verbrauch) aus getconfig.json

### v0.2.8

- Kennzeichen: Custom CSS mit EU-Ratio (520x110mm ~ 4.7:1)
  - Hoere 2.4rem, schmalere EU-Leiste
  - Nicht mehr kennzeichencss Library (Proportionen passten nicht)

### v0.2.7

- Profilbild groesser (110px statt 76px)
- Charts gleiche Hoehe (align-items-stretch + flex-grow)

### v0.2.6

- Kennzeichen: Groesse auf 'md' (standard) geaendert — passt besser zum Header

### v0.2.5

- Kennzeichen: Wechsel auf 'kennzeichencss' Library (wie bei Spritmonitor)
  - EU-Streifen mit Landeskuerzel + Pruefplakette
  - Korrekte Typografie und Abstaende

### v0.2.4

- Kennzeichen im Spritmonitor-Look: EU-Streifen mit 'D' + gelben Sternen
  statt einfachem Text

### v0.2.3

- Auto-Bild: Template leitet URL direkt aus vehicle.id ab
  (Fallback wenn Connector image_url nicht liefert)

### v0.2.2

- Kosten-KPI: Dropdown 'Gesamt' oder nach Jahr filtern
- Jahr-Auswahl aus verfuegbaren Session-Jahren
- Auto-Bild: Fallback auf favicon.png wenn URL nicht laedt

### v0.2.1

- Bugfix: Jinja2 sum() mit default-Parameter nicht unterstuetzt
  (map+select+sum statt sum(attribute=..., default=...))

### v0.2.0

- Glassmorphism-Redesign: Glas-Navigation + Sync-Karte, deckende Daten-Panels
- KPI-Reihe: kWh gesamt, Kosten gesamt, Ladevoergaenge, Ø kWh/Session
- Charts (Chart.js): Balkendiagramm kWh pro Ladevorgang + Donut Status-Verteilung
- Dark Mode mit Chart-Anpassung
- prefers-contrast: more Fallback

### v0.1.6

- Favicon: unser Connector-Icon als favicon.png
- Dockerfile: static/ Ordner wird jetzt mit kopiert

### v0.1.5

- Fahrzeug-Header zeigt jetzt make + model unter dem Namen

### v0.1.4

- Fahrzeug-Header: onerror-Fallback wenn Bild nicht laedt
- Besseres Platzhalter-Icon wenn kein Bild vorhanden

### v0.1.3

- Modernes UI-Redesign (Bootstrap 5.3, Karten, Icons)
- Dark Mode mit Toggle (localStorage)
- Datumsfelder: datetime-local (Kalenderauswahl) + 'Heute'-Button
- Fahrzeugdaten (Name/Kennzeichen/Bild) ueber /vehicle-Endpoint

### v0.1.2

- Zeitzone: Sessions werden jetzt in Europe/Berlin angezeigt (TIMEZONE-Variable)
- docker-compose.yml: TIMEZONE-Variable ergaenzt

### v0.1.1

- docker-compose.yml: Kommentar praezisiert (CONNECTOR_URL Beispiel)

### v0.1.0

Erstes Release:

- Session-Liste (neueste zuerst) mit Status (pending/cost_set/uploaded)
- Gesamtbetrag pro Session nachtragen (fuer Laternenparker)
- Sessions loeschen
- Historischen Sync starten (Zeitraum waehlen)
- Docker-Container mit eigenem VERSION-File

### v1.0.0

Erstes Release:

- Session-Liste (neueste zuerst) mit Status (pending/cost_set/uploaded)
- Gesamtbetrag pro Session nachtragen (fuer Laternenparker)
- Sessions loeschen
- Historischen Sync starten (Zeitraum waehlen)
- Docker-Container mit eigenem VERSION-File

---

📜 **Aktuelle Versionen:** [HA App CHANGELOG](spritmonitor-connector/CHANGELOG.md) · [Web-GUI CHANGELOG](web-gui/CHANGELOG.md) · **Git-Historie:** [commits/main](https://github.com/colonel302/spritmonitor-connector/commits/main)


