# Changelog — Web-GUI (spritmonitor-gui)

## v0.1.38

- km-Chart „Gefahrene km seit Übergabe" als geglättete Kurve
  (monotone Interpolation) mit zweiter Datenreihe „Gefahrene km
  (Differenz)" — die Differenz zum vorherigen km-Stand pro Punkt,
  Jahresfilter bleibt konsistent
- km-Stand-Feld pro Session sendet jetzt `odo_manual`, damit der
  eingetragene Wert auch bei späteren Syncs erhalten bleibt

---

📜 **Frühere Stände:** [Git-Historie auf main](https://github.com/colonel302/spritmonitor-connector/commits/main)