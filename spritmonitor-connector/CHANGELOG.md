# Changelog — HA App (spritmonitor-connector)

## 26.12.12 — Release (27.12.2026)

- **Duplikate nach Backfill/Import bereinigt:** der Zeit-Überlappungs-
  Check im Lauf verglich noch gegen 18:00-Platzhalter; erst der anschließende
  Sync machte sie zur echten Überlappung. Jetzt läuft `_dedupe_sessions`
  nach dem Sync am Ende von Backfill und SM-Import (uploaded gewinnt) —
  damit entsteht pro Lauf kein Zwilling mehr (beobachtet 27.12.)

Baut auf 26.12.11 auf (90-Tage-Fenster + Altsessions-Markierung)