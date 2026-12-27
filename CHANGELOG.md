# Changelog — Spritmonitor Connector (HA Add-on)

## 26.12.15 — Release (27.12.2026)

- Quellen-Prioritaet HA > manuell > Spritmonitor: SM fuellt nur noch
  fehlende Felder, ueberlappende HA-Sessions werden nicht dupliziert,
  HA-Werte werden nicht ueberschrieben
- km-Markierung alter SM-Importe: `odo_manual` -> `odo_from_ha`
  (Migration); manuelle Ueberschreibungen loeschen das HA-Flag
- `end_time_from_ha` bei Backfill/Live/Sync fuer die GUI-Endeanzeige

Baut auf 26.12.14 auf (Herkunfts-Flags fuer alle Werte)