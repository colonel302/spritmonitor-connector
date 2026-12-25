# Changelog

Der Changelog beschreibt immer nur die **aktuellste** Version.
Fruehere History: GitHub-Commit-Historie und Pull Requests.

## 26.12.21-alpha — Pre-Release (25.12.2026)

- Neue Kennzahlen "Pro 100 km" wie bei Spritmonitor: Verbrauch (kWh/100km),
  CO2-Ausstoess (g/km) und Kosten (EUR/100km) mit Basiszeile (km und
  Summen), Jahresfilter (Gesamt/Jahre), deutsche Zahlformatierung
- Zwei Layout-Varianten umschaltbar per ?metrics_layout=cards|header:
  A) Karten-Zeile unter den KPIs, D) Stat-Gruppe im Fahrzeug-Header
  (Default: A; finale Wahl durch Auftraggeber ausstehend)
- CO2-Faktor konfigurierbar per env CO2_G_PER_KWH (Default 465 g/kWh,
  abgeleitet aus der Spritmonitor-Ansicht des Auftraggebers: 237 kg/510 kWh);
  Werte werden lokal aus der DB berechnet (Odometer-Segmente wie km-Chart)
