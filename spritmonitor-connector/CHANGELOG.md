# Changelog — HA App (spritmonitor-connector)

## 26.12.17 — Release (28.12.2026)

- **AC/DC-Einstufung überarbeitet**: neue Option `ac_max_kw` (Default 22)
  als Grenze AC/DC; Sessions ohne Leistungsmessung (Peak 0, z. B.
  Spritmonitor-Import) werden nicht mehr automatisch als AC gewertet,
  sondern über die geschätzte Durchschnittsleistung (kWh/Dauer) eingeteilt
- **Upload nutzt den Typ der Session**: `charge_info` bei Spritmonitor
  übernimmt jetzt den (ggf. manuell gesetzten) Ladetyp der Session
  statt neu aus der Leistung zu rechnen
- **Anbieter bei Auto-Upload**: `add_charging` übernimmt `stationname`
  aus der Session — Backfill/`import_last` sendeten bisher immer "Home"
  an das SM-Feld „Meine Tankstelle"