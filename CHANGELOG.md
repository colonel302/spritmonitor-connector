# Changelog — Spritmonitor Connector (HA Add-on)

Der Changelog beschreibt immer nur die **aktuellste** Version.
Die Pre-Release-Historie (26.12.x-alpha) ist archiviert und wird im Repo
nicht mehr gefuehrt.

## 26.12.5 — Release (27.12.2026)

- Duplikatschutz fuer Ladesessions: Backfill/Live pruefen jetzt zusaetz-
  lich auf zeitliche Ueberlappung (±15 min) statt nur exakter Keys —
  GUI-Sync legte sonst hochgeladene Sessions doppelt an
- Start-Cleanup entfernt vorhandene zeitliche Duplikate (uploaded
  gewinnt)