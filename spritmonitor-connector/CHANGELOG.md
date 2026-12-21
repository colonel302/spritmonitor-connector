# Changelog — HA App (spritmonitor-connector)

## v0.1.35

- `import_sm`: Ladedauer wird aus dem API-Feld `charging_duration`
  übernommen statt pauschal 30 Minuten anzunehmen; `charging_power`
  und `percent` (End-Ladestand) werden ebenso übernommen
- `import_sm`: Deduplizierung prüft zusätzlich Tag + kWh vorhandener
  Sessions — erfasst damit auch über die GUI angelegte Sessions ohne
  `sm_id`, die der Import bisher nicht erkennen konnte
- `import_sm`: bereinigt beim Start vorhandene Duplikate (gleicher Tag
  + gleiche kWh, erster Eintrag bleibt) — behebt doppelt erscheinende
  Sessions aus früheren Importen und damit verfälschte Ø-€/kWh-KPI
- Preisfeld: API-Schema liefert `cost` (bezugter Betrag), `price` nur
  noch Fallback

---

📜 **Frühere Stände:** [Git-Historie auf main](https://github.com/colonel302/spritmonitor-connector/commits/main)