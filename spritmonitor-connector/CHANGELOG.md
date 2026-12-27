# Changelog — HA App (spritmonitor-connector)

## 26.12.11 — Release (27.12.2026)

- **Import „Letzte Ladung": 90 Tage statt 7** — mit dem Statistics-
  Fallback sind auch ältere Tage mit echten Zeiten/SOC füllbar
- **Quellen-Markierung für Altsessions:** bestehende Spritmonitor-
  Importe (sm_id ohne sm_src) bekommen ihre Herkunft nachgeleitet,
  damit die GUI-Färbung auch für sie greift (Felder mit manuellem/HA-
  Flag bleiben unangetastet)

Baut auf 26.12.10 auf (Long-Term-Statistics-Fallback + Herkunfts-Flags)