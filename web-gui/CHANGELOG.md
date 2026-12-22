# Changelog — Web-GUI (spritmonitor-gui)

## v0.1.48

- **Fehler werden nicht mehr verschluckt:** alle Setz-Kommandos
  (Kosten, km, Ladetyp, Start-SOC) warten jetzt auf das echte
  Connector-Ergebnis (Nonce-Polling) — vorher wurde „queued" als
  Erfolg geflasht, auch wenn das Add-on das Kommando später ablehnte
  (z. B. „ungueltiger Start-SOC" oder altes Add-on ohne `set_soc`)
- Zahleneingaben verstehen deutsches Komma (`50,7` = `50.7`) — bei
  Start-SOC, km, Kosten, kWh und Preis

---

## v0.1.47

- **Responsive Pagination:** maximal 2 Zeilen, Karten pro Zeile folgt dem
  Grid (ab 992 px: 3, darunter: 2) — Karten pro Seite werden dynamisch
  berechnet, das Dropdown „Karten: 4/8/12" entfällt; Anpassung beim
  Resize, Pager wird ausgeblendet, wenn alles auf eine Seite passt

---

📜 **Frühere Stände:** [CHANGELOG-ARCHIV.md](../CHANGELOG-ARCHIV.md)