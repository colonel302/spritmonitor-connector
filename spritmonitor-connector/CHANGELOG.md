# Changelog — HA App (spritmonitor-connector)

## v0.1.26

- **Neuer Ablauf:** Ladeeinträge werden nicht mehr automatisch mit
  SOC-Schätzung hochgeladen. Die Erstellung erfolgt stattdessen
  einmalig mit finalen Werten (kWh + Preis) aus der Web-GUI —
  die Spritmonitor-API kennt kein Update, bestehende Einträge lassen
  sich daher nicht nachträglich korrigieren
- Neue Option `auto_upload` (Standard: aus): automatischer Upload mit
  SOC-Schätzung wieder aktivierbar
- API: `upload_session`-Kommando und `/command_result`-Endpoint;
  der Hauptloop verarbeitet Kommandos jetzt sofort statt mit bis zu
  60 s Verzögerung

---

📜 **Ältere Versionen:** [GitHub Releases](https://github.com/colonel302/spritmonitor-connector/releases)