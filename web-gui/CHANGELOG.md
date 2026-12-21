# Changelog — Web-GUI (spritmonitor-gui)

## v0.1.46

- **Sammel-Upload:** neuer Button „Alle zu Spritmonitor" überträgt die
  eingetragenen Werte (kWh, Preis, Station, Notiz) aller Karten in
  einem Rutsch (neue Route `/upload_all`); Karten ohne Preiseingabe
  werden übersprungen
- **Seiten-Pagination der Session-Karten:** Standard 4 Karten, per
  Dropdown auf 8/12 erweiterbar, Zurück/Weiter mit Seitenanzeige —
  Auswahl bleibt im Browser (localStorage)
- **Status `changed`:** wird eine bereits uploadete Session bearbeitet,
  erscheint ein orangenes „geändert"-Badge plus Warnhinweis — die API
  kann Einträge nicht korrigieren, ein erneuter Upload erzeugt einen
  NEUEN Eintrag auf Spritmonitor
- Start-SOC-Eingabe erlaubt eine Nachkommastelle (z. B. 50.7)
- Ladetyp AC/DC: Schwelle 23 kW, manuelle Wahl pro Karte über ein
  Dropdown (Badge mit ✎ für manuell gesetzt)

---

📜 **Frühere Stände:** [CHANGELOG-ARCHIV.md](../CHANGELOG-ARCHIV.md)