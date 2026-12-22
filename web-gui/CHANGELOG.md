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

📜 **Frühere Stände:** [CHANGELOG-ARCHIV.md](../CHANGELOG-ARCHIV.md)