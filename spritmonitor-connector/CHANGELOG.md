# Changelog — HA App (spritmonitor-connector)

## v0.1.44

- `set_charge_type` setzt bei einer Ladetyp-Korrektur nicht mehr den
  Status `changed` — wie Start-SOC und km-Stand ist jetzt auch der
  Ladetyp eine rein lokale Korrektur (er wird nur beim Upload nach
  Spritmonitor mitgesendet, und dort lässt sich ein Eintrag ohnehin
  nicht mehr editieren)

---

📜 **Frühere Stände:** [CHANGELOG-ARCHIV.md](../CHANGELOG-ARCHIV.md)