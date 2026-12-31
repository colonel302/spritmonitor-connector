# CHANGELOG-Archiv — Spritmonitor Connector

Aeltere Eintraege; live ist nur die aktuellste Version in `CHANGELOG.md`
(Vereinbarung seit 20.12.2026, siehe Themen-Notiz
Spritmonitor-Connector-Architektur). Hinweis 31.12.2026: die Bumps
26.12.21 bis 26.12.23 wurden zum Zeitpunkt der Aenderung nicht als
Eintrag nachgefuehrt; hier stehen daher nur die dokumentierten Blocker.

## 26.12.20-alpha — Pre-Release (28.12.2026, Branch dev)

- **Fahrzeugdaten fuer die GUI-Unterseiten** — neue Endpoints:
  `/vehicle/status` (HA-Snapshot: Fahrzeugstatus, KPI, Bordcomputer),
  `/vehicle/history?days=N` (Zeitreihen SOC/Reichweite/Odometer/Ladeleistung/
  Verbrauch), `/trips` (Fahrt-Liste), `/curves?start&end` (Ladekurve je
  Session-Fenster: Leistung + SOC + Limit); Entity-IDs ueber die Option
  `vehicle_entities` ueberschreibbar (Defaults: Mercedes-CLA-Entities)
- **Fahrt-Logging** — Parkbremse + Odometer erfassen Fahrten (>= 0,5 km und
  >= 1 min) mit km, Dauer, kWh (SOC-Delta x Batteriekapazitaet), kWh/100km
  und Durchschnittsgeschwindigkeit; Liste max. 500 Eintraege im State
- **Ladekurven-Quelle** — `ha_history` fuer charging_power/state_of_charge
  ueber das Session-Fenster der Spritmonitor-Sessions

## 26.12.19 — Release (28.12.2026)

- **Update-Pfad für den Ladetyp-Fix** — 26.12.18 war in HA installiert,
  bevor die Ladetyp-Migration (`sm_src.type`) in `main` gelandet ist; die
  Versionsnummer änderte sich danach nicht, also bot der HA-Add-on-Store
  kein Update an und die Korrektur erreichte bestehende Installationen
  nicht (Badge-Marker blieben aus). 26.12.19 gibt den Ladetyp-Fix
  (Import-Marker + einmalige Migration) unter neuer Versionsnummer frei;
  sonst identisch zu 26.12.18 (Endzeit, SOC-Sync, Startzeit-Markierung)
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
- **Startzeit-Herkunft markiert** — Sessions, deren Zeiten aus dem
  HA-Power-Fenster stammen (History-Backfill, Live-Session) und SM-
  Importe mit echter HA-Startzeit trugen kein `start_time_synced`-Flag:
  die GUI zeigte bei der Startzeit keinen cyanen Punkt (z. B. 26.12.).
  Das Flag wird jetzt bei der Erzeugung gesetzt; eine einmalige
  Migration trägt es für Altsessions nach (manuelle Zeiten und
  18:00-Platzhalter bleiben unangetastet)
- **Ladetyp-Herkunft markiert** — Beim Nachtragen des Ladetyps aus dem
  Spritmonitor-Import fehlte `sm_src.type`: die GUI zeigte am AC/DC-Badge
  nur sporadisch einen Herkunftspunkt (26.12. cyan, vier manuelle ✎,
  sechs SM-Importe ohne Marker). Der Import markiert den Typ jetzt, und
  eine einmalige Migration ergänzt `sm_src.type` für Altsessions
  (manuelle und HA-abgeleitete Typen behalten ihren Marker)