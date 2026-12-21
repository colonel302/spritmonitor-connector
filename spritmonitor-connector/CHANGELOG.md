# Changelog — HA App (spritmonitor-connector)

## v0.1.38

- `import_sm`: Ladetyp wird bei fehlendem `charge_info` aus der
  API-Leistung abgeleitet (> 30 kW = DC, sonst AC) — Einträge ohne
  `charge_info` erscheinen nicht mehr ohne Ladetyp im AC/DC-Filter
- `import_sm`: vorhandene Sessions werden zusätzlich über Tag + kWh
  gefunden (nicht mehr nur per `sm_id`) — Sessions ohne `sm_id`
  erhalten `sm_id`, Ladedauer, Leistung und Ladetyp nachgetragen

---

📜 **Frühere Stände:** [CHANGELOG-ARCHIV.md](../CHANGELOG-ARCHIV.md)
