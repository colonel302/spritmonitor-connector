# Changelog

Der Changelog beschreibt immer nur die **aktuellste** Version.
Fruehere History: GitHub-Commit-Historie, Pull Requests und CHANGELOG-ARCHIV.md.

## 26.12.33-alpha — Pre-Release (25.12.2026)

- Stiftsymbol-Button am Fahrzeugfoto: oeffnet direkt den Dateidialog und
  laedt das neue Foto hoch (CSRF-Header, Reload danach); ohne JS greift
  der Link auf /settings#foto (Auftrag 25.12.)
- /vehicle-photo antwortet mit Cache-Control no-store, damit das neue
  Foto sofort sichtbar ist
