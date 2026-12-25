# Changelog

Der Changelog beschreibt immer nur die **aktuellste** Version.
Fruehere History: GitHub-Commit-Historie, Pull Requests und CHANGELOG-ARCHIV.md.

## 26.12.30-alpha — Pre-Release (25.12.2026)

- Neue Seite "Einstellungen" (Menuepunkt in der Navigation):
  - Fahrzeugfoto: eigenes Foto hochladen (JPG/PNG/WebP, max. 8 MB) hat
    Vorrang vor dem Spritmonitor-Bild (Quelle dort auf 150x150 begrenzt);
    entfernenfaelle per Button; Foto liegt im State-Volume (DATA_DIR)
  - Passwort: im LAN-Modus festlegen, im Login-Modus mit aktuellem
    Passwort ändern — statt des reinen CLI-Befehls `--set-password`
    (der bleibt als Wiederherstellungspfad erhalten); Footer-Hinweis
    verlinkt die Seite
- Sicherheitsstruktur wie bisher: scrypt-Hash, CSRF-Token, Rate-Limit;
  Upload-Validierung per Endnamen-Whitelist + 8-MB-Limit
