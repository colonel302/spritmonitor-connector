# Changelog — Web-GUI (spritmonitor-gui)

## v0.1.36

- Fix: `KM_BASE_VALUE` und `KM_BASE_DATE` wurden aus der `.env` nicht in
  den Container durchgereicht, da `docker-compose.yml` die Variablen nur
  für eine feste Liste an Umgebungsvariablen übergibt — der km-Chart
  zeigte daher trotz Eintrag in der `.env` keinen Basispunkt. Beide
  Variablen sind jetzt in der compose-Datei verdrahtet

---

📜 **Frühere Stände:** [Git-Historie auf main](https://github.com/colonel302/spritmonitor-connector/commits/main)