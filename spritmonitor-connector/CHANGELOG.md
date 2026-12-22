# Changelog — HA App (spritmonitor-connector)

## v0.1.45

- Neuer Command `set_duration`: Ladedauer manuell setzen (Minuten oder
  `H:MM`, Komma erlaubt); `duration_manual`-Flag schützt die manuelle
  Dauer vor Überschreiben beim nächsten Import; Ø-Leistung wird aus
  der neuen Dauer neu berechnet; rein lokale Korrektur (kein
  `changed`-Status)
- Neuer Command `reset_changed`: Status `changed` → `uploaded`
  (Änderungs-Warnung verwerfen, Werte bleiben erhalten)
- `import_sm` überschreibt manuell gesetzte Ladedauern nicht mehr

---

📜 **Frühere Stände:** [CHANGELOG-ARCHIV.md](../CHANGELOG-ARCHIV.md)