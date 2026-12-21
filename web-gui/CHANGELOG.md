# Changelog — Web-GUI (spritmonitor-gui)

## v0.1.39

- Chart „Gefahrene km seit Übergabe" umbenannt in „Gefahrene km seit
  Kauf" (überschrift, Labels, Kommentare, `.env.example`)
- Zweite Datenreihe „Gefahrene km (Differenz)" aus v0.1.38 entfernt —
  sie lieferte dieselben Werte wie die Hauptkurve; Glättung (monotone
  Interpolation) bleibt bestehen
- Neuer Button „Letzte Ladung importieren (7 Tage)": holt die letzte
  Ladung aus der HA-History in die Sessions-Liste (ohne Upload zu
  Spritmonitor)

---

📜 **Frühere Stände:** [Git-Historie auf main](https://github.com/colonel302/spritmonitor-connector/commits/main)