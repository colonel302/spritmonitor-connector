# Changelog — HA App (spritmonitor-connector)

## v0.1.28

- Gemessene Energie: neue Option `energy_entity` (zaehlender kWh-Sensor,
  z. B. mbapi2020 „Ingesamt geladene Energie"). Pro Session wird das
  Sensor-Delta als gemessene Ladeenergie verwendet; fehlt der Sensor
  oder das Delta (z. B. Sensor-Reset), faellt der Wert auf die
  SOC-Schaetzung zurueck
- Live-Sessions merken den Sensorwert beim Start; der Backfill wertet
  die Sensor-Historie pro Session-Fenster aus

---

📜 **Ältere Versionen:** [GitHub Releases](https://github.com/colonel302/spritmonitor-connector/releases)