# Changelog — Spritmonitor Connector (HA Add-on)

## 26.12.12 — Release (27.12.2026)

- Zeitliche Duplikate werden jetzt auch am Ende von Backfill und SM-Import
  bereinigt (`_dedupe_sessions` nach dem Sync) — der Überlappungs-Check
  im Lauf sah nur Platzhalter-Zeiten, erst der Sync machte sie überlappend

Baut auf 26.12.11 auf (90-Tage-Fenster + Altsessions-Markierung)