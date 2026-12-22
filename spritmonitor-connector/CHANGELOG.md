# Changelog — HA App (spritmonitor-connector)

## v0.1.41

- Bearbeitung von Start-SOC und km-Stand setzt den Status einer
  Session NICHT mehr auf `changed` — beide Felder sind rein lokal
  (Spritmonitor kennt den Start-SOC nicht, km-Korrekturen dort laufen
  manuell). Das Badge bleibt Änderungen vorbehalten, die tatsächlich
  auf Spritmonitor übertragen werden (Preis, Ladetyp)

---

📜 **Frühere Stände:** [CHANGELOG-ARCHIV.md](../CHANGELOG-ARCHIV.md)