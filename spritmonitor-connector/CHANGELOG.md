# Changelog — HA App (spritmonitor-connector)

Der Changelog beschreibt immer nur die **aktuellste** Version.
Die Pre-Release-Historie (26.12.x-alpha) ist archiviert (Git-Historie und
lokal im Projekte-Ordner) und wird hier nicht mehr geführt.

## 26.12.1 — Release (27.12.2026)

**Status: experimentell** — `stage: experimental` steht in der config.yaml;
falls HA den Marker nicht anzeigt, das Add-on-Repository unter
Einstellungen → Add-ons → Repositories neu laden.

- Repo-Split: die Web-GUI lebt seit dieser Version in einem eigenen Repo
  (<https://github.com/colonel302/spritmonitor-web-gui>); für das Add-on
  selbst gibt es in dieser Version **keine funktionalen Änderungen**
- README: Installation über den HA-Marketplace (Add-on-Store) ausformuliert;
  `repository.yaml` zusätzlich zu `repository.json` angelegt
- Versionsschema `YY.MM.patch`; dieses Add-on-CHANGELOG führt nur noch den
  aktuellen Release-Eintrag (ältere Einträge: Git-Historie / lokales Archiv)