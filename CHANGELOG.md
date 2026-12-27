# Changelog — Spritmonitor Connector (HA Add-on)

## 26.12.16 — Release (27.12.2026)

- **Historien-Import aus HA-Export-CSV** (Auftrag 27.12.): neue Aktion
  `import_ha_csv` liest einen Export der HA-SOC-Historie
  (`entity_id,state,last_changed`, UTC-Stempel) und zieht fuer
  18:00-Platzhalter-Sessions echte Start-/Endzeiten, Dauer und SOC aus
  den SOC-Anstiegen (HA > manuell > SM); manuell gesetzte Zeiten und
  Sessions ohne HA-Fenster bleiben unangetastet