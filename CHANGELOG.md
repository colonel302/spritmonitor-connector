# Changelog

Der Changelog beschreibt immer nur die **aktuellste** Version.
Fruehere History: GitHub-Commit-Historie, Pull Requests und CHANGELOG-ARCHIV.md.

## 26.12.28-alpha — Pre-Release (25.12.2026)

- Node 20 -> 24: Dockerfile Stage 1 auf node:24-alpine (aktuelle LTS;
  Stage 1 baut nur das Plate-CLI-Bundle, die Runtime bekommt Node per
  apk nodejs)
- GHCR-Workflow: Actions auf Node-24-kompatible Majors gehoben
  (checkout@v7, setup-buildx@v4, login@v4, build-push@v7) — die
  Node-20-Deprecation-Warnung entfaellt damit
- HA-Add-on: CHANGELOG hat wieder einen Eintrag pro Release (stand auf
  v0.1.45; der alte Eintrag wandert nach CHANGELOG-ARCHIV.md);
  experimenteller Status jetzt auch in DOCS.md dokumentiert —
  `stage: experimental` war in der config.yaml weiterhin vorhanden
  (eingefuehrt in c40f16c)
