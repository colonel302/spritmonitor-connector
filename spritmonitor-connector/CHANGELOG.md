# Changelog — HA App (spritmonitor-connector)

## v0.1.23

- Backfill-Fix: SOC/Odometer werden jetzt in BEIDEN Richtungen
  gesucht. Vorher: Wenn der SOC-Sensor Sekunden vor Session-Ende
  letztmalig aktualisierte (häufig bei Ladeende), wurde die
  Session mit „ohne SOC-Daten" verworfen — statt hochgeladen zu
  werden (Fallback: letzter Sample VOR dem Session-Ende)

---

📜 **Ältere Versionen:** [GitHub Releases](https://github.com/colonel302/spritmonitor-connector/releases)