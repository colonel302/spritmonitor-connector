# Changelog

Der Changelog beschreibt immer nur die **aktuellste** Version.
Fruehere History: GitHub-Commit-Historie und Pull Requests.

## 26.12.27-alpha — Pre-Release (25.12.2026)

- Fahrzeug-Specs lesen jetzt die echten getconfig.json-Keys aus der
  Produktion: constyear (Baujahr), modelname (Variante), fuelconfiguration
  (5 = Elektro), catalogmileage (Katalogverbrauch), tankvolume (Batterie/Tank)
- Einheiten folgen der Kraftstoffart (kWh/100km bzw. kWh bei Elektro);
  unbekannte fuelconfiguration-Codes bleiben verborgen statt rohe Zahlen zu zeigen
- Mock-Fahrzeug entspricht jetzt der echten Config-Struktur (1777912)
- Seit 26.12.26 (gleicher PR): Plate-URL ohne Doppelendung,
  kennzeichen-Vendor geloescht, GHCR-Pipeline + Compose-Pull-Template
