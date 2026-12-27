# Changelog — HA App (spritmonitor-connector)

## 26.12.13 — Release (27.12.2026)

- **Backfill-SOC ueber das Lade-Fenster:** statt des naechsten
  Einzel-Samples (koennte 79.x am Ende melden) jetzt Tal vor dem Anstieg /
  Maximum am Ende — daraus ergibt sich auch die kWh-Schaetzung
  (SOC-Differenz) mit den echten Werten (z. B. 31 → 80 % = 41,6 kWh
  statt 40,8 kWh bei 79 %)
- **Herkunft-Markierung korrigiert:** Backfill-Sessions tragen
  `soc_from_ha` (SOC/kWh aus der HA-Historie) und `odo_from_ha` (km-Stand
  aus dem HA-Odometer-Sensor); SM-Importe markieren den km-Stand nicht
  mehr als manuell, sondern als Spritmonitor-Wert

Baut auf 26.12.12 auf (Duplikate nach Backfill/Import bereinigt)