# Changelog — HA App (spritmonitor-connector)

## 26.12.15 — Release (27.12.2026)

- **Quellen-Prioritaet HA > manuell > Spritmonitor:** SM ist Export-Ziel
  und fuellt nur noch fehlende Felder; ueberlappende HA-Sessions werden
  beim Import nicht mehr dupliziert (sonst haette der GUI-Dedupe die
  HA-Session geopfert), sondern nur mit fehlenden Werten versorgt;
  Dauer/Leistung/Ladetyp werden aus SM nie mehr ueber HA-Werte
  geschrieben
- **km-Markierung alter SM-Importe korrigiert:** der alte Import-Code
  setzte `odo_manual=True` pauschal; die Migration
  `_migrate_odo_markers` fuehrt das auf `odo_from_ha` (cyan,
  Fahrzeugdaten) zurueck; echte manuelle Eingaben bleiben bernstein
- **Manuelle Ueberschreibungen loeschen das HA-Flag** des betreffenden
  Feldes (SOC, Dauer, Startzeit, km, kWh), damit die GUI die Prioritaet
  eindeutig darstellt
- **Endzeit-Herkunft:** `end_time_from_ha` bei Backfill, Live und
  Zeiten-Sync — die GUI kann Start–Ende mit Quellenpunkt anzeigen

Baut auf 26.12.14 auf (Herkunfts-Flags fuer alle Werte)