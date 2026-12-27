# Changelog — HA App (spritmonitor-connector)

## 26.12.14 — Release (27.12.2026)

- **Herkunfts-Flags fuer alle Werte:** Backfill und Live-Sessions tragen
  jetzt auch `power_from_ha`/`dur_from_ha` (Leistung/Dauer aus der
  HA-Messung); SM-Importe markieren Leistung und Anbieter als SM-Werte;
  manuell gesetzte Anbieter/Notizen tragen `station_manual`/`note_manual`
  — die Web-GUI kann damit jeden Kartenwert farbig markieren

Baut auf 26.12.13 auf (Backfill-SOC-Fenster + Markierung)