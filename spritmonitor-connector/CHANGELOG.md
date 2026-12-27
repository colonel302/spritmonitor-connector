# Changelog — HA App (spritmonitor-connector)

## 26.12.16 — Release (27.12.2026)

- **Historien-Import aus HA-Export-CSV** (Auftrag 27.12.): neue Aktion
  `import_ha_csv` — der HA-Export der SOC-Historie (Spalten
  `entity_id,state,last_changed`, UTC) liefert fuer 18:00-Platzhalter
  echte Start-/Endzeiten + Dauer + SOC aus den SOC-Anstiegen
  (HA > manuell > SM). Manuell gesetzte Zeiten bleiben unangetastet,
  Tage ohne HA-Daten bleiben Platzhalter und werden gemeldet