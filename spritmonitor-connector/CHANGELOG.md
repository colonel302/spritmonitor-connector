# Changelog — HA App (spritmonitor-connector)

## 26.12.9 — Release (27.12.2026)

- **Start-/End-SOC aus der HA-Historie:** Lade-Sessions bekommen ihren
  echten SOC statt der Schätzung — Start = tiefster Wert vor dem
  SOC-Anstieg (Tal beim Einstecken), Ende = Maximum im Lade-Fenster.
  Gilt für neue Importe und für vorhandene 18:00-Platzhalter beim
  Sync; der Key-Remap berücksichtigt den SOC (keine Doppel-Uploads).
  `unavailable`-Samples der Historie werden verworfen

Baut auf 26.12.8 auf (Zeit-Offset konsistent lokal; Sync vor Cleanup)