# Changelog — HA App (spritmonitor-connector)

Der Changelog beschreibt immer nur die **aktuellste** Version.
Die Pre-Release-Historie (26.12.x-alpha) ist archiviert (Git-Historie und
lokal im Projekte-Ordner) und wird hier nicht mehr geführt.

## 26.12.5 — Release (27.12.2026)

**Status: experimentell** — `stage: experimental` steht in der config.yaml;
falls HA den Marker nicht anzeigt, das Add-on-Repository unter
Einstellungen → Add-ons → Repositories neu laden.

- **Duplikatschutz fuer Ladesessions:** History-Backfill (GUI-Sync) und
  Live-Erkennung pruefen jetzt zusaetzlich zur exakten Session-Key-Pruefung
  auf zeitliche Ueberlappung (±15 min), bevor eine Session uebernommen
  wird. Hintergrund: der GUI-Sync vom 27.12. hatte zwei bereits
  hochgeladene Sessions zusaetzlich als „nicht hochgeladen" angelegt,
  weil die Rekonstruktion aus der HA-History leicht abweichende
  Zeitstempel/SOCs ergab
- **Start-Cleanup:** vorhandene zeitliche Duplikate werden beim Add-on-
  Start entfernt; bei Ueberlappung gewinnt der hoehere Status
  (uploaded > cost_set/changed > pending > error)