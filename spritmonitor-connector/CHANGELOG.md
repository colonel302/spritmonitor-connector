# Changelog — HA App (spritmonitor-connector)

Der Changelog beschreibt immer nur die **aktuellste** Version.
Die Pre-Release-Historie (26.12.x-alpha) ist archiviert (Git-Historie und
lokal im Projekte-Ordner) und wird hier nicht mehr geführt.

## 26.12.2 — Release (27.12.2026)

**Status: experimentell** — `stage: experimental` steht in der config.yaml;
falls HA den Marker nicht anzeigt, das Add-on-Repository unter
Einstellungen → Add-ons → Repositories neu laden.

- Batterie-Kapazität optional aus einer Entity: neue Option
  `battery_capacity_entity` (Entity mit nutzbaren kWh, z. B. `number.*` oder
  `sensor.*`); leer = Fallback auf die statische `battery_capacity_kwh`
- Vorversion 26.12.1: Repo-Split (Web-GUI ins eigene Repo),
  Marketplace-Doku, Add-on-CHANGELOG auf den aktuellen Stand gebracht