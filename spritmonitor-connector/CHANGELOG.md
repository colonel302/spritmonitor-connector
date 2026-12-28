# Changelog — HA App (spritmonitor-connector)

## 26.12.18 — Release (28.12.2026)

- **Endzeit folgt immer Start + Dauer**: `set_duration` und
  `set_start_time` berechnen die Endzeit jetzt neu und setzen die
  HA-Endzeit-Markierung (`end_time_from_ha`) zurück — die Endzeit ist ein
  abgeleiteter Wert, keine eigenständige Messung. Eine einmalige
  Start-Bereinigung korrigiert außerdem veraltete Endzeiten und die
  irreführende cyan-Markierung bei manuell gepflegten Sessions
- **SOC aus der HA-Historie nachziehen** (`sync_soc_from_ha`, Priorität
  HA > manuell > SM): Sessions, denen der Start-SOC fehlt oder deren SOC
  noch von Spritmonitor stammt, erhalten den echten SOC aus der
  HA-Historie (z. B. 20.12: 23 → 80). Der Upload-Key wird
  mitgeschrieben — keine Doppel-Uploads zu Spritmonitor