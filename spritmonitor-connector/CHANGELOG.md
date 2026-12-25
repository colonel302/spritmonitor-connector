# Changelog — HA App (spritmonitor-connector)

## v26.12.28-alpha

**Status: experimentell** — `stage: experimental` steht in der config.yaml
(Commit c40f16c); falls HA den Marker nicht anzeigt, das Add-on-Repository
unter Einstellungen → Add-ons → Repositories neu laden.

- Neues Versionsschema `YY.MM.x-alpha` ersetzt das alte `0.1.x`-Schema
  (`-alpha` = Pre-Release); Add-on-CHANGELOG erhält wieder einen Eintrag
  pro Release (stand zuletzt auf v0.1.45)
- Connector cacht die Spritmonitor-Statistiken (Metrics) lokal, 1800 s
  Throttle, mit Fallback auf den letzten bekannten Stand (26.12.22)
- CO2-Faktor konfigurierbar über `co2_g_per_kwh` (Standard 465 g/kWh)
  (26.12.21)
- `/vehicle`-Endpoint liefert die rohe `getconfig.json`-Config für die
  Web-GUI; deren Spec-Raster liest die echten Keys (ab 26.12.27)

---

📜 **Frühere Stände:** [CHANGELOG-ARCHIV.md](../CHANGELOG-ARCHIV.md)