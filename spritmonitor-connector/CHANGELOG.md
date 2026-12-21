# Changelog — HA App (spritmonitor-connector)

## v0.1.34

- `import_sm` wertet das Preisfeld `price` der Spritmonitor-List-API
  aus (zuvor wurde `cost` gelesen, das Feld existiert nicht — Preise
  blieben damit bei 0)
- erneuter Importtrigger trägt fehlende Preise für bereits vorhandene
  Einträge (mit `sm_id`) nach, statt sie zu überspringen

---

📜 **Frühere Stände:** [Git-Historie auf main](https://github.com/colonel302/spritmonitor-connector/commits/main)