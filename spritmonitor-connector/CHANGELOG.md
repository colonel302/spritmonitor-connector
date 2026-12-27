# Changelog — HA App (spritmonitor-connector)

Der Changelog beschreibt immer nur die **aktuellste** Version.
Die Pre-Release-Historie (26.12.x-alpha) ist archiviert (Git-Historie und
lokal im Projekte-Ordner) und wird hier nicht mehr geführt.

## 26.12.6 — Release (27.12.2026)

**Status: experimentell** — `stage: experimental` steht in der config.yaml;
falls HA den Marker nicht anzeigt, das Add-on-Repository unter
Einstellungen → Add-ons → Repositories neu laden.

- **Web-GUI-Archiv (optional):** neue Optionen `gui_push_url` /
  `gui_push_token`. Ist die URL gesetzt, pusht das Add-on jede erkannte,
  hochgeladene und importierte Session an die Web-GUI
  (`/api/ingest/sessions`, Token-Auth), die sie in SQLite archiviert
  (eigenes Volume). Die GUI zeigt die Daten danach auch bei leerem oder
  nicht erreichbarem Connector — eine Add-on-Deinstallation loescht das
  Archiv nicht mehr mit
- Hooks: Start-Seed, Live-Session, Backfill-Ende, Import-Ende sowie
  periodischer Abgleich (5 min, faengt Statusaenderungen und Retry
  fehlgeschlagener Pushes)
- 26.12.5: Duplikatschutz (zeitliche Ueberlappung ±15 min) und
  Start-Cleanup fuer vorhandene Duplikate