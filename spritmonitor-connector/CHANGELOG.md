# Changelog — HA App (spritmonitor-connector)

Der Changelog beschreibt immer nur die **aktuellste** Version.
Die Pre-Release-Historie (26.12.x-alpha) ist archiviert (Git-Historie und
lokal im Projekte-Ordner) und wird hier nicht mehr geführt.

## 26.12.3 — Release (27.12.2026)

**Status: experimentell** — `stage: experimental` steht in der config.yaml;
falls HA den Marker nicht anzeigt, das Add-on-Repository unter
Einstellungen → Add-ons → Repositories neu laden.

- Optionen neu geordnet: Pflicht-Entitaeten zuerst, danach optionale Werte
  mit Defaults (gruppiert); DOCS.md erhaelt eine Optionen-Tabelle mit `*`
  auf den Pflichtfeldern (die HA-Options-UI ist ein YAML-Editor ohne
  Formular-Markierungen)
- Batteriekapazität bleibt numerischer Fallback (`battery_capacity_kwh`);
  `battery_capacity_entity` (26.12.2) hat Vorrang, wenn gesetzt