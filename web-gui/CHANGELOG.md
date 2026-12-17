# Changelog — Web-GUI (spritmonitor-gui)

## v0.1.25

- Header komplett neu gebaut: Bild + Kennzeichen links, Modell + Specs rechts
- Kennzeichen SVG wie vor zwei Versionen (inline-flex, height 26px aus CSS)

## v0.1.24

- Kennzeichen: inline height 26px Fix (war 4px due to flex-stretch)

## v0.1.23

- Kennzeichen: eigene Spalte unter dem Profilbild (vehicle-image-column)

## v0.1.22

- Kennzeichen unter das Profilbild verschoben

## v0.1.21

- KPI-Reihe: row-gap 0 + feste Slot-Hoehe — Werte exakt in einer Linie

## v0.1.20

- KPI-Reihe: Grid-Zeilenhoehe angepasst (36/30/48/22px) + min-height 150px
  Alle Werte/Symbole/Untertitel exakt in einer Linie

## v0.1.19

- Profilbild: min-height 100% (fillt Header-Hoehe)
- Tacho + Strecke zu Basisdaten hinzugefuegt

## v0.1.18

- Kennzeichen: width auto (weisse Pixel hinter 33E behoben)

## v0.1.17

- Footer-Version dynamisch aus VERSION-Datei (app.py get_version())

## v0.1.16

- Kennzeichen: SVG flex-shrink 0 (weisse Pixel Fix)

## v0.1.15

- Kennzeichen: SVG-Hoehe fest 22px (nicht mehr 100% — border-box Fix)
  behebt weisse Pixel ueber/unter dem blauen Streifen

## v0.1.14

- KPI-Reihe: Grid-Layout mit festen Zeilenhoehe — Dropdown, Symbol, Wert und
  Untertitel aller Karten auf identischer Hoehe (in einer Linie)

## v0.1.13

- Kennzeichen: SVG height 100% (weisse Pixel behoben)
- Dropdown UBER dem € Symbol (nicht darunter)
- KPI-Karten: justify-content center + gap (Werte in einer Linie)

## v0.1.12

- Kennzeichen: SVG display block fix (weisse Pixel ueber blauem Teil behoben)

## v0.1.11

- Dropdown unter dem € Symbol (nicht mehr daneben)
- KPI-Karten: Werte/Symbole/Untertitel in einer Linie (flexbox mit space-between)

## v0.1.10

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

## v0.1.9

Erstes Release der Web-GUI:

- Session-Liste (neueste zuerst) mit Status (pending/cost_set/uploaded)
- Gesamtbetrag pro Session nachtragen (fuer Laternenparker)
- Sessions loeschen
- Historischen Sync starten (Zeitraum waehlen)
- Docker-Container mit eigenem VERSION-File