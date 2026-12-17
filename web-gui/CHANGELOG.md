# Changelog — Web-GUI (spritmonitor-gui)

## v0.1.10

Zusammenfassung aller Layout-Aenderungen seit v0.1.0:

- **Kennzeichen:** Exakter SVG-Quelltext von spritmonitor.de (26px Hoehe, 113px Breite,
  mit trans.png Trennbildern und SVG-Pfaden fuer die Buchstaben)
- **Profilbild:** Füllt die volle Header-Höhe (height 100%, object-fit cover)
- **KPI-Reihe:** Alle Karten gleiche Hoehe (Flexbox mit min-height, unabhaengig vom Dropdown)
- **Charts:** Beide Panels exakt gleich hoch (fixe 340px)
- **Getriebe/Leistung:** Rechts im blauen Header-Feld
- **Dark Mode:** Toggle mit localStorage, Chart-Anpassung
- **Datumsfelder:** datetime-local mit Kalenderauswahl + "Heute"-Button
- **Kosten-Filter:** Dropdown Gesamt/Jahr

## Aeltere Versionen (0.2.x — 0.3.x)

Die frueheren Versionsnummern (0.2.0 bis 0.3.9) waren inkonsistente Zwischenstaende
der Layout-Iteration. Ab jetzt gilt: **nur die letzte Ziffer erhoehen** (0.1.x),
bis ein echtes Release (nicht Pre-Release) erstellt wird.

## v0.3.9

- Kennzeichen: 26px Hoehe, 113px Breite (wie spritmonitor.de)
- Profilbild: height 100% + object-fit cover (fillt Header-Hoehe)

## v0.3.8

- Kennzeichen: Exakter SVG-Quelltext von spritmonitor.de (mit trans.png Trennbildern)
- Profilbild: width auto + max-width 200px (dynamische Hoehe via align-self stretch)

## v0.3.7

- Kennzeichen: SVG-basiert wie spritmonitor.de (22px Hoehe, 105px Breite)
- Profilbild: height auto + align-self stretch (fillt Header-Hoehe)
- KPI-Reihe: alle Karten gleiche Hoehe (flexbox mit min-height)

## v0.3.6

- Kennzeichen: 26px Hoehe, 14.4px Schrift — exakt wie auf spritmonitor.de
- Arial Font statt Arial Narrow

## v0.3.5

- Kennzeichen: 52px Hoehe, 1.3rem Schrift — gleiche Groesse wie auf spritmonitor.de

## v0.3.4

- Profilbild: füllt die volle Header-Höhe (align-self stretch, object-fit cover)
- Kennzeichen: 64px Hoehe, echte EU-Proportionen (520x110mm Ratio)
- Charts: beide Panels exakt gleich hoch (fixe 340px, unabhaengig vom Dropdown)

## v0.3.3

- Kennzeichen: width auto + flex-shrink 0 (nicht mehr gestreckt)
- vehicle-info: align-items flex-start

## v0.3.2

- Kennzeichen: width fit-content (nicht mehr gestreckt)
- Schrift 1.8rem, padding erhoeht

## v0.3.1

- Kennzeichen: 140px Hoehe, groessere Schrift (1.8rem)
- Profilbild: 140px Hoehe (gleiches Mass wie Kennzeichen)
- Getriebe/Leistung: linksbuendig neben Kennzeichen (nicht rechts)
- Layout: besseres Spacing

## v0.3.0

- Kennzeichen: Hoehe 110px (wie Bild), groessere Schrift
- Profilbild: 110px Hoehe (gleiches Mass wie Kennzeichen)
- Getriebe + Leistung rechts im blauen Feld
- Charts: gleiche Hoehe durch h-100

## v0.2.9

- Fahrzeug-Header zeigt jetzt Basisdaten (Fahrzeugart, Kraftstoff, Modellname,
  Getriebe, Baujahr, Leistung, Batterie, Verbrauch) aus getconfig.json

## v0.2.8

- Kennzeichen: Custom CSS mit EU-Ratio (520x110mm ~ 4.7:1)
  - Hoere 2.4rem, schmalere EU-Leiste
  - Nicht mehr kennzeichencss Library (Proportionen passten nicht)

## v0.2.7

- Profilbild groesser (110px statt 76px)
- Charts gleiche Hoehe (align-items-stretch + flex-grow)

## v0.2.6

- Kennzeichen: Groesse auf 'md' (standard) geaendert — passt besser zum Header

## v0.2.5

- Kennzeichen: Wechsel auf 'kennzeichencss' Library (wie bei Spritmonitor)
  - EU-Streifen mit Landeskuerzel + Pruefplakette
  - Korrekte Typografie und Abstaende

## v0.2.4

- Kennzeichen im Spritmonitor-Look: EU-Streifen mit 'D' + gelben Sternen
  statt einfachem Text

## v0.2.3

- Auto-Bild: Template leitet URL direkt aus vehicle.id ab
  (Fallback wenn Connector image_url nicht liefert)

## v0.2.2

- Kosten-KPI: Dropdown 'Gesamt' oder nach Jahr filtern
- Jahr-Auswahl aus verfuegbaren Session-Jahren
- Auto-Bild: Fallback auf favicon.png wenn URL nicht laedt

## v0.2.1

- Bugfix: Jinja2 sum() mit default-Parameter nicht unterstuetzt
  (map+select+sum statt sum(attribute=..., default=...))

## v0.2.0

- Glassmorphism-Redesign: Glas-Navigation + Sync-Karte, deckende Daten-Panels
- KPI-Reihe: kWh gesamt, Kosten gesamt, Ladevoergaenge, Ø kWh/Session
- Charts (Chart.js): Balkendiagramm kWh pro Ladevorgang + Donut Status-Verteilung
- Dark Mode mit Chart-Anpassung
- prefers-contrast: more Fallback

## v0.1.6

- Favicon: unser Connector-Icon als favicon.png
- Dockerfile: static/ Ordner wird jetzt mit kopiert

## v0.1.5

- Fahrzeug-Header zeigt jetzt make + model unter dem Namen

## v0.1.4

- Fahrzeug-Header: onerror-Fallback wenn Bild nicht laedt
- Besseres Platzhalter-Icon wenn kein Bild vorhanden

## v0.1.3

- Modernes UI-Redesign (Bootstrap 5.3, Karten, Icons)
- Dark Mode mit Toggle (localStorage)
- Datumsfelder: datetime-local (Kalenderauswahl) + 'Heute'-Button
- Fahrzeugdaten (Name/Kennzeichen/Bild) ueber /vehicle-Endpoint

## v0.1.2

- Zeitzone: Sessions werden jetzt in Europe/Berlin angezeigt (TIMEZONE-Variable)
- docker-compose.yml: TIMEZONE-Variable ergaenzt

## v0.1.1

- docker-compose.yml: Kommentar praezisiert (CONNECTOR_URL Beispiel)

## v0.1.0

Erstes Release:

- Session-Liste (neueste zuerst) mit Status (pending/cost_set/uploaded)
- Gesamtbetrag pro Session nachtragen (fuer Laternenparker)
- Sessions loeschen
- Historischen Sync starten (Zeitraum waehlen)
- Docker-Container mit eigenem VERSION-File