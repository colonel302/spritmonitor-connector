# Changelog — HA App (spritmonitor-connector)

## 26.12.15 — Release (27.12.2026)

- **km-Markierung alter SM-Importe korrigiert:** der alte Import-Code
  setzte `odo_manual=True` pauschal auf jede importierte Session — die GUI
  zeigte daher alle km-Werte als «manuell» (bernstein). Die Migration
  `_migrate_odo_markers` fuehrt Sessions mit Spritmonitor-Heritage auf
  `sm_src.odo` (gruen) zurueck; echte manuelle Eingaben (ohne
  SM-Heritage) bleiben bernstein

Baut auf 26.12.14 auf (Herkunfts-Flags fuer alle Werte)