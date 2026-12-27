# Changelog — Spritmonitor Connector (HA Add-on)

## 26.12.10 — Release (27.12.2026)

- Long-Term-Statistics-Fallback: alte Lade-Tage (vor dem Recorder-Purge)
  bekommen Zeiten + SOC aus den stuendlichen Statistics der HA-WS-API;
  Stdlib-WebSocket-Client, graceful degradation, optional
  `ha_ws_token`/`ha_ws_url` in den Optionen
- Herkunfts-Markierung fuer die GUI: `sm_src`, `soc_from_ha`,
  `soc_manual`, `kwh_manual`, `cost_manual` (dezent farbig:
  cyan = HA, gruen = Spritmonitor, bernstein = manuell)

Baut auf 26.12.9 auf (Start-/End-SOC aus der HA-Historie)