# Changelog — Web-GUI (spritmonitor-gui)

## v0.1.35

- Fix: Achsen- und Legendenfarben wurden beim Theme-Wechsel nicht
  aktualisiert, da die Chart-Optionen nur bei der Erstellung ausgewertet
  wurden — Chart-Achsen blieben im Dark Mode dunkel und damit schwer
  lesbar. Neue Hilfsfunktion `recolorChart()` setzt Achsen-, Grid- und
  Legendenfarben beim Theme-Wechsel explizit neu und zeichnet alle
  Charts (kWh, Status, km) danach neu

---

📜 **Frühere Stände:** [Git-Historie auf main](https://github.com/colonel302/spritmonitor-connector/commits/main)