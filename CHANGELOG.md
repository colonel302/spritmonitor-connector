# Changelog — Spritmonitor Connector (HA Add-on)

Der Changelog beschreibt immer nur die **aktuellste** Version.
Die Pre-Release-Historie (26.12.x-alpha) ist archiviert und wird im Repo
nicht mehr gefuehrt.

## 26.12.8 — Release (27.12.2026)

Baut auf 26.12.7 auf (Ladedauer H:MM:SS, echte HA-Zeiten beim Import,
Startzeit-Korrektur, Zeiten-Sync). Neu:

- Zeit-Offset konsistent lokal: Live/Backfill wurden als UTC (+00:00)
  gespeichert — GUI-Edit und Anzeige stritten sich (09:44 vs. 10:44);
  jetzt überall lokale Zeit, Bestandsdaten werden beim Start
  normalisiert (gleicher Moment)
- Start-Reihenfolge korrigiert: Sync läuft VOR dem Duplikat-Cleanup —
  dieselbe Ladung als SM-Import-Platzhalter + echte HA-Session wird
  als Überlappung erkannt und beim Start aufgeräumt (hochgeladener
  Stand gewinnt)