# Changelog — Spritmonitor Connector (HA Add-on)

Der Changelog beschreibt immer nur die **aktuellste** Version.
Die Pre-Release-Historie (26.12.x-alpha) ist archiviert und wird im Repo
nicht mehr gefuehrt.

## 26.12.6 — Release (27.12.2026)

- Web-GUI-Archiv (optional, `gui_push_url`/`gui_push_token`): Sessions
  werden an die Web-GUI gepusht und dort in SQLite archiviert — ueber-
  lebt auch eine Add-on-Deinstallation; GUI-Fallback bei leerem
  Connector
- Hooks: Start-Seed, Live, Backfill, Import, periodischer Abgleich
- 26.12.5: Duplikatschutz (zeitliche Ueberlappung) + Start-Cleanup