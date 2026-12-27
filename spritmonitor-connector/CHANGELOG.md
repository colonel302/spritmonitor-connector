# Changelog — HA App (spritmonitor-connector)

Der Changelog beschreibt immer nur die **aktuellste** Version.
Die Pre-Release-Historie (26.12.x-alpha) ist archiviert (Git-Historie und
lokal im Projekte-Ordner) und wird hier nicht mehr geführt.

## 26.12.5 — Release (27.12.2026)

**Status: experimentell** — `stage: experimental` steht in der config.yaml;
falls HA den Marker nicht anzeigt, das Add-on-Repository unter
Einstellungen → Add-ons → Repositories neu laden.

- Optionen neu gebuendelt: die Felder zum Anpassen (drei Entitaeten +
  Bearer-Token) ganz oben, danach die Optionalen gruppiert; DOCS.md teilt
  die Tabelle in „Deine Felder (bitte anpassen)" und „Optionale Werte"
- Vorversion 26.12.4: Batteriekapazität direkt aus Spritmonitor
  (`tankvolume` aus getconfig.json, Elektro)