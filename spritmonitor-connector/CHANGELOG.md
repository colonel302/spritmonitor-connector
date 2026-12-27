# Changelog — HA App (spritmonitor-connector)

Der Changelog beschreibt immer nur die **aktuellste** Version.
Die Pre-Release-Historie (26.12.x-alpha) ist archiviert (Git-Historie und
lokal im Projekte-Ordner) und wird hier nicht mehr geführt.

## 26.12.7 — Release (27.12.2026)

**Status: experimentell** — `stage: experimental` steht in der config.yaml;
falls HA den Marker nicht anzeigt, das Add-on-Repository unter
Einstellungen → Add-ons → Repositories neu laden.

- **Ladedauer mit Sekunden:** die Korrektur in der Web-GUI akzeptiert
  jetzt `95`, `1:35` und `1:35:20`
- **HA bevorzugt beim Import:** gibt es am Tag eines importierten
  Spritmonitor-Eintrags einen echten Ladevorgang in der HA-Historie,
  wird die echte Startzeit uebernommen; sonst bleibt der 18:00-Platzhalter
  (die HA-Historie reicht ~10 Tage zurueck)
- **Startzeit korrigierbar:** neue lokale Korrektur in der Web-GUI
  (HH:MM oder HH:MM:SS, das Datum bleibt); der Upload-Key wird mit
  umgeschrieben, damit nach der Korrektur nichts doppelt zu
  Spritmonitor geht
- **Zeiten-Sync:** vorhandene Sessions mit 18:00-Platzhalter ziehen
  beim Import, beim Backfill und beim Add-on-Start automatisch die
  echten HA-Zeiten nach (manuell korrigierte bleiben unberührt;
  Umfang = vorhandene HA-Historie, kein Löschen nötig)
- **Zeit-Offset konsistent lokal:** Live- und Backfill-Sessions wurden
  bisher als UTC-Stempel (+00:00) gespeichert — Anzeige und Edit
  zeigten deshalb unterschiedliche Uhrzeiten (z. B. 10:44 vs. 09:44).
  Alle Pfade speichern jetzt lokale Zeit; Bestandsdaten werden beim
  Start auf lokale Zeit normalisiert (gleicher Moment). Danach räumt
  der Start-Cleanup echte Duplikate auf (SM-Import-Platzhalter vs.
  echte HA-Session desselben Ladevorgangs)