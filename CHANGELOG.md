# Changelog

Der Changelog beschreibt immer nur die **aktuellste** Version.
Fruehere History: GitHub-Commit-Historie und Pull Requests.

## 26.12.22-alpha — Pre-Release (25.12.2026)

- Kennzahlen pro 100 km jetzt BOTH places wie vom Auftraggeber gewuenscht:
  Fahrzeug-Header zeigt immer "Gesamt" (ohne Auswahl), Karten-Zeile unter
  den KPIs mit Jahresfilter (Gesamt/Jahre)
- Daten-Pipeline: Connector holt Verbrauch/CO2-Stats aus der
  Spritmonitor-API (details.json pro Jahr + Gesamt, costsdistribution fuer
  Kosten) und cachet sie nach /data/.config/metrics_cache.json (alle 30 min);
  GUI liest den Cache und faellt sonst auf die lokale Rechnung zurueck.
  Kosten/CO2 fallen auf lokal zurueck, wenn die API sie nicht liefert.
  Neu in den Add-on-Optionen: co2_g_per_kwh (Default 465)
- Hinweis: Connector-Teil laeuft erst im HA-Add-on und ist dort noch nicht
  getestet (kein lokaler Docker-Build) — Fallback deckt das ab
