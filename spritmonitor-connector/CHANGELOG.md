# Changelog — HA App (spritmonitor-connector)

Der Changelog beschreibt immer nur die **aktuellste** Version.
Die Pre-Release-Historie (26.12.x-alpha) ist archiviert (Git-Historie und
lokal im Projekte-Ordner) und wird hier nicht mehr geführt.

## 26.12.8 — Release (27.12.2026)

**Status: experimentell** — `stage: experimental` steht in der config.yaml;
falls HA den Marker nicht anzeigt, das Add-on-Repository unter
Einstellungen → Add-ons → Repositories neu laden.

Baut auf 26.12.7 auf (Ladedauer `95`/`1:35`/`1:35:20`, echte HA-Zeiten
beim Import, lokale Startzeit-Korrektur, Zeiten-Sync). Neu in 26.12.8:

- **Zeit-Offset konsistent lokal:** Live- und Backfill-Sessions wurden
  bisher als UTC-Stempel (+00:00) gespeichert — GUI-Edit und Anzeige
  zeigten deshalb unterschiedliche Uhrzeiten (z. B. 09:44 vs. 10:44).
  Alle Pfade speichern jetzt lokale Zeit; Bestandsdaten werden beim
  Add-on-Start auf lokale Zeit normalisiert (gleicher Moment,
  Upload-Key wird mitgeschrieben)
- **Start-Reihenfolge korrigiert:** der Zeiten-Sync läuft jetzt VOR
  dem Duplikat-Cleanup — dadurch erkennen normalisierte Zeiten das
  doppelte Vorkommen desselben Ladevorgangs (SM-Import-Platzhalter
  vs. echte HA-Session) als zeitliche Überlappung; der Cleanup
  entfernt das Duplikat beim Add-on-Start (hochgeladener Stand
  gewinnt, manuell gesetzte Zeiten bleiben unangetastet)