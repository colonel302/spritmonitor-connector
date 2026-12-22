# Changelog — HA App (spritmonitor-connector)

## v0.1.42

- `set_soc` akzeptiert jetzt zusätzlich den **Ziel-SOC** (`end_soc`):
  Kommastelle, 0–100, eine Nachkommastelle; der Ziel-SOC wird beim
  Upload nach Spritmonitor als `percent` mitgesendet
- `set_soc` und `set_charge_type` geben den Session-Status zurück
  (`session_status`), damit die Web-GUI das Badge ohne Reload
  aktualisieren kann
- Upload ohne Ziel-SOC bricht jetzt mit klarer Meldung ab („Ziel-SOC
  fehlt") statt mit einem unklaren Fehler (`round(None)`)

---

📜 **Frühere Stände:** [CHANGELOG-ARCHIV.md](../CHANGELOG-ARCHIV.md)