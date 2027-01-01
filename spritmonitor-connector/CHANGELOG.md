## 26.12.24-alpha — Pre-Release (31.12.2026, Branch dev)

- **mbapi2020-0.49-Feldergaenzung** — Sieben weitere Fahrzeugfelder werden
  fuer die GUI mitgeliefert, sofern das Auto sie meldet: Diebstahlwarnung
  aktiv, Exterior-/Interior-Monitoring-Status, Sonnendach-Blende vorn/
  hinten, Heckfenster-Blende, Vorklimatisierungs-Anfrage; Entity-IDs
  weiterhin ueber `vehicle_entities` ueberschreibbar, fehlende Entities
  ueberspringt der Snapshot
- **Kompatibilitaets-Check 0.49** — Die Breaking Aenderungen (last_command-
  Attribute am Carsensor, remoteStartTemperature am Odometer, Last-park-
  event als UTC-Zeit bzw. `unknown`) wurden geprueft: keine Abhaengigkeit
  im Connector. Das Fahrt-Logging bleibt parkbremsenbasiert — die Kanten
  des binaeren Signals tragen die Streckengrenzen; der Zeitstempel-
  Sensor fuer das letzte Parkereignis ist dafuer nicht geeignet (keine
  Ereignis-Historie) und wird nicht gelesen