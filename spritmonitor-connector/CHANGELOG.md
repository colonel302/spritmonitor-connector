# Changelog — HA App (spritmonitor-connector)

## v0.1.37

- `import_sm`: Ladetyp `charge_type` pro Session — aus `charge_info` der
  Spritmonitor-API beim Import (gilt für neue und vorhandene Sessions),
  für Live-/Backfill-Sessions aus der Spitzenleistung (> 30 kW = DC);
  Grundlage für den Ladezeit-Filter der Web-GUI
- `import_sm`: wenn die API keine Dauer liefert, greift ein Fallback von
  60 Minuten, damit die Ladedauer-Charts der Web-GUI nicht leer bleiben

---

📜 **Frühere Stände:** [CHANGELOG-ARCHIV.md](../CHANGELOG-ARCHIV.md)
