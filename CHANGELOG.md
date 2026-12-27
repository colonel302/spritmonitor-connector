# Changelog — Spritmonitor Connector (HA Add-on)

## 26.12.9 — Release (27.12.2026)

- Start-/End-SOC aus der HA-Historie statt Schätzung: Start = Talwert
  vor dem SOC-Anstieg, Ende = Maximum im Lade-Fenster; für neue
  Importe und beim Sync für vorhandene Platzhalter (Key-Remap
  inklusive); `unavailable`-Samples werden verworfen

Baut auf 26.12.8 auf (Zeit-Offset lokal; Sync vor Cleanup)