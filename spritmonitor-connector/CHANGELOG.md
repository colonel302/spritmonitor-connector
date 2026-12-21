# Changelog — HA App (spritmonitor-connector)

## v0.1.36

- `import_sm`: Einträge ohne Energiemenge (0 kWh) werden übersprungen —
  Platzhalter-/Anmelde-Einträge auf Spritmonitor erscheinen nicht mehr
  als Ladevorgang (z. B. der 0-kWh-Eintrag vom 12.10.)
- `import_sm`: die Bereinigung entfernt zusätzlich vorhandene Sessions
  ohne kWh aus dem State
- `import_sm`: für bereits importierte Sessions werden Ladedauer
  (`charging_duration`), Ladeleistung (`charging_power`) und End-SOC
  (`percent`) aus der API nachgezogen — frühere Importe mit pauschalen
  30 Minuten lassen sich so ohne erneuten Abbruch korrigieren.
  Liefert die API keine Dauer, greift ein Fallback von 60 Minuten,
  damit die Ladedauer-Charts der Web-GUI nicht leer bleiben

---

📜 **Frühere Stände:** [Git-Historie auf main](https://github.com/colonel302/spritmonitor-connector/commits/main)