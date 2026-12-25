# Changelog

Der Changelog beschreibt immer nur die **aktuellste** Version.
Fruehere History: GitHub-Commit-Historie, Pull Requests und CHANGELOG-ARCHIV.md.

## 26.12.31-alpha — Pre-Release (25.12.2026)

- Passwort-Wiederherstellung dokumentiert: DOCS.md-Abschnitt mit den drei
  serverseitigen Wegen (CLI im Container, .auth.json im Volume loeschen,
  Env-Hash GUI_PASSWORD_HASH); Login-Seite verweist jetzt auf die Docker-
  Variante statt des reinen CLI-Hinweises
- Sicherheitsmodell bleibt: Wiederherstellung nur mit Serverzugriff
- Passkey/WebAuthn als Ausblick in DOCS.md dokumentiert (nicht umgesetzt,
  Entscheidung Auftraggeber 25.12.2026)
