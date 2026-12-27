# Changelog — HA App (spritmonitor-connector)

## 26.12.10 — Release (27.12.2026)

- **Long-Term-Statistics-Fallback:** Aeltere Lade-Tage (vor dem
  Recorder-Purge) bekommen Zeiten und SOC aus den stuendlichen
  Statistics der HA-WS-API (`recorder/statistics_during_period`), wenn
  keine State-Historie mehr existiert. Minimaler Stdlib-WebSocket-Client
  mit graceful degradation bei Auth-/Verbindungsfehlern; optional
  `ha_ws_token` / `ha_ws_url` in den Connector-Optionen
- **Herkunfts-Markierung:** Sessions tragen jetzt `sm_src` (von
  Spritmonitor importierte Werte), `soc_from_ha`, `soc_manual`,
  `kwh_manual`, `cost_manual` — die Web-GUI faerbt die Werte dezent
  (cyan = HA, gruen = Spritmonitor, bernstein = manuell)

Baut auf 26.12.9 auf (Start-/End-SOC aus der HA-Historie)