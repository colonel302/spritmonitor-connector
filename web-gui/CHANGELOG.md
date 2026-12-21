# Changelog — Web-GUI (spritmonitor-gui)

## v0.1.42

- km-Chart: der Kauf-Basispunkt wird nur ergänzt, wenn an diesem Tag
  keine Session existiert — zuvor erschienen bei Übereinstimmung von
  `KM_BASE_DATE` und erster Session zwei Punkte mit demselben Datum
- kWh-Chart: gestrichelte grüne Durchschnittslinie über alle Sessions
  (identisch mit der KPI „Ø kWh / Session“)
- Neuer Chart „Ladedauer pro Ladevorgang (letzte 14)": Balken mit
  gestrichelter grüner Ø-Linie, Dauer als h/min beschriftet;
  filterbar nach Ladetyp (Gesamt/AC/DC, Standard: Gesamt) über ein
  Dropdown
- Neuer Chart „Ladeleistung vs. Dauer (letzte 14)": Scatter-Diagramm
  (Dauer × Ø-Leistung) zur Einordnung der Ladevorgänge; Leistung wird
  aus `avg_power_kw`, `max_power_kw` oder kWh/Dauer ermittelt — der
  Chart bleibt auch für importierte Sessions ohne Leistungsdaten
  sichtbar

---

📜 **Frühere Stände:** [Git-Historie auf main](https://github.com/colonel302/spritmonitor-connector/commits/main)