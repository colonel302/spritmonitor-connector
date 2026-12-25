# Changelog

Der Changelog beschreibt immer nur die **aktuellste** Version.
Fruehere History: GitHub-Commit-Historie und Pull Requests.

## 26.12.26-alpha — Pre-Release (25.12.2026)

- Plate-URL bereinigt: /plate/<hash>.png ohne doppelte Endung (.png.png)
- Ungenutzte Vendor-Dateien geloescht (static/vendor/kennzeichen/, seit
  26.12.23 nicht mehr referenziert; Bootstrap/Chart.js/Station-Logos bleiben)
- GHCR-Image-Pipeline: .github/workflows/build-gui.yml baut das web-gui-Image
  auf main und pusht nach ghcr.io/colonel302/spritmonitor-gui;
  docker-compose.yml erhaelt image:-Zeile fuer `docker compose pull`
  (Auftrag: Container nicht immer selbst bauen)
- Offen: fehlende Fahrzeug-Specs in Produktion — echte getconfig-Key-Namen
  warten auf die curl-Ausgabe des Auftraggebers
