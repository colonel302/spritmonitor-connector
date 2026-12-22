# Changelog — HA App (spritmonitor-connector)

## v0.1.41

- Bearbeitung von Start-SOC und km-Stand setzt den Status einer
  Session NICHT mehr auf `changed` — beide Felder sind rein lokal
  (Spritmonitor kennt den Start-SOC nicht, km-Korrekturen dort laufen
  manuell). Das Badge bleibt Änderungen vorbehalten, die tatsächlich
  auf Spritmonitor übertragen werden (Preis, Ladetyp)

---

## v0.1.40

- **AC/DC-Schwelle 30 → 23 kW** (Drehstrom-AC maximal 22 kW; eine
  25-kW-Spitze wird damit korrekt als DC erkannt)
- Neuer Command `set_charge_type`: Ladetyp (AC/DC) manuell pro Session
  setzen — die manuelle Wahl wird beim nächsten Import nicht mehr
  überschrieben
- Live-Sessions werden aus der Recorder-Rohhistorie verfeinert: echte
  Spitzenleistung (statt Session-Mittel) und echte Dauer ohne die
  10-Minuten-Grace-Phase; Ø-Leistung und AC/DC-Ableitung daraus
  berechnet
- `set_soc` akzeptiert eine Nachkommastelle (z. B. 50.7) statt nur
  Ganzzahlen
- Wird eine bereits uploadete Session bearbeitet (Kosten, Ladetyp,
  km, Start-SOC), erhält sie den Status `changed` (Web-GUI zeigt dann
  ein „geändert“-Badge)

---

📜 **Frühere Stände:** [CHANGELOG-ARCHIV.md](../CHANGELOG-ARCHIV.md)
