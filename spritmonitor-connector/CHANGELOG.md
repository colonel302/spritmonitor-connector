# Changelog — HA App (spritmonitor-connector)

## v0.1.26

- **Neuer Ablauf:** Ladeeinträge werden nicht mehr automatisch mit
  SOC-Schätzung hochgeladen, sondern erst wenn du in der Web-GUI die
  echten Werte (kWh + Preis) einträgst — die API kennt kein Update,
  ein Eintrag kann nur einmalig mit finalen Werten erstellt werden
- Neue Option `auto_upload` (Standard: aus): alter Auto-Upload mit
  Schätzung wieder aktivierbar
- API: `upload_session`-Kommando + `/command_result`-Endpoint;
  Hauptloop reagiert auf Kommandos sofort (statt bis zu 60 s Wartezeit)

---

📜 **Ältere Versionen:** [GitHub Releases](https://github.com/colonel302/spritmonitor-connector/releases)