# Changelog

Der Changelog beschreibt immer nur die **aktuellste** Version.
Fruehere History: GitHub-Commit-Historie und Pull Requests.

## 26.12.25-alpha — Pre-Release (25.12.2026)

- Kennzeichen-Renderer: vendorierter license-plate-generator (PolyForm NC 1.0.0,
  Stand 907285c) als Node-CLI im web-gui-Image (Dockerfile Multi-Stage);
  Flask rendert das Plate-PNG pro Fahrzeugname mit Cache und faellt auf die
  SVG-Replike zurueck (fehlendes Node/CLI, Parsing-Fehler, PLATE_RENDER=off)
- Dockerfile: Multi-Stage-Build; Bugfix: requirements.txt wurde bisher nie
  in den Build-Kontext kopiert
- third_party/license-plate-generator mit VENDOR.md (Lizenz, Sync-Workflow);
  Fork-Anlage auf GitHub blockiert (PAT ohne Fork-Recht) — Workload offen
- Nicht getestet lokal: Docker-Image-Build und PNG-Rendering (kein Node auf
  der Entwicklungsmaschine) — Verifikation beim HA-Image-Build
