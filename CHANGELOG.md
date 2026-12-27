# Changelog — Spritmonitor Connector (HA Add-on)

Der Changelog beschreibt immer nur die **aktuellste** Version.
Die Pre-Release-Historie (26.12.x-alpha) ist archiviert und wird im Repo
nicht mehr gefuehrt.

## 26.12.7 — Release (27.12.2026)

- Ladedauer-Korrektur in der Web-GUI akzeptiert Stunden, Minuten und
  Sekunden (`95`, `1:35`, `1:35:20`)
- Import bevorzugt echte Startzeiten aus der HA-Historie, wenn am Tag
  eines Spritmonitor-Eintrags ein Ladevorgang erkannt wurde (sonst
  bleibt der 18:00-Platzhalter; Historie reicht ~10 Tage)
- Neue lokale Korrektur „Startzeit" in der Web-GUI (HH:MM:SS, Datum
  bleibt); Upload-Key wird mit umgeschrieben (kein Doppel-Upload)
- Zeiten-Sync: 18:00-Platzhalter-Sessions ziehen beim Import/Backfill/
  Start die echten HA-Zeiten nach (manuelle Korrekturen bleiben)
- Zeit-Offset konsistent lokal (vorher UTC-Speak bei Live/Backfill —
  Edit und Anzeige stritten sich); Bestandsdaten werden normalisiert,
  danach räumt der Start-Cleanup echte Duplikate auf