# Changelog

Der Changelog beschreibt immer nur die **aktuellste** Version.
Fruehere History: GitHub-Commit-Historie und Pull Requests.

## 26.12.1-alpha — Pre-Release (25.12.2026)

Versionsschema ab jetzt: **YY.MM.x**; Pre-Release mit `-alpha`-Suffix bis
zur Produktivuebernahme. Cache-Bust der statischen Dateien erfolgt ueber
die git-Short-SHA, nicht mehr ueber die Version.

- Drei Themes: Hell / **Neon (Standard)** / Dunkel (ohne Glow);
  Umschalter als Segment-Gruppe in der Navbar
- Neon-Einheitsdesign: vier Neon-Farben (gruen + blau Status-Verteilung,
  lila kWh pro Ladevorgang, orange Ladeverteilung AC/DC); Verlauf
  "innen heller, aussen dunkler" fuer Donuts/Balken/Punkte; Halo pro Element
- Ladungen pro Anbieter auf eigener Glas-Flaeche (Zeilen-Trennung,
  Hover-Akzent) statt grauer Bootstrap-Flaeche
- Sicherheits-Hardening und Docker-Deployment-Faehigkeit (DATA_DIR-Volume)
