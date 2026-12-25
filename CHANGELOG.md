# Changelog

Der Changelog beschreibt immer nur die **aktuellste** Version.
Fruehere History: GitHub-Commit-Historie, Pull Requests und CHANGELOG-ARCHIV.md.

## 26.12.32-alpha — Pre-Release (25.12.2026)

- Passwort-Policy nach BSI-Empfehlung ("Sichere Passwörter erstellen",
  bsi.bund.de): entweder mindestens 8 Zeichen aus allen vier Zeichenarten
  oder mindestens 25 Zeichen (Passphrase); zusaetzlich Blacklist
  gaengiger Passwoerter + appspezifischer Begriffe, Obergrenze 128
  Zeichen
- Policy serverseitig in auth.py (password_policy_error) und fuer beide
  Einstellungs-Formulare sowie den CLI-Wiederherstellungspfad wirksam;
  Formular zeigt die Regeln an, minlength 8
- Hinweis: bereits gesetzte Passwoerter lassen sich nicht nachpruefen
  (nur Hash gespeichert) — bei Aenderungen greift die Policy automatisch
