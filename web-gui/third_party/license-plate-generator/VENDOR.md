# Vendor-Kopie: niklaswa/license-plate-generator

- **Upstream:** https://github.com/niklaswa/license-plate-generator (Niklas Wagner)
- **Fork (Review-Space, pristine):** https://github.com/colonel302/license-plate-generator
  (angelegt vom Auftraggeber am 25.12.2026; Basis-HEAD = der unten genannte Stand)
- **Stand (clone):** `907285c485451d907fc0381b37812bcdb47164d6`
- **Lizenz:** PolyForm Noncommercial 1.0.0 (`LICENSE`)
  - Required Notice: *Copyright 2025 Niklas Wagner (https://github.com/niklaswa)*
- **Bedingung:** Das Projekt bleibt **nicht-kommerziell**. Wird es kommerziell,
  ist diese Komponente zu entfernen (Nachweis: LICENSE-Text, Abschnitt
  „Noncommercial Purposes" / „Personal Uses").

## Abwandlungen in dieser Kopie

- `package.json` gekuerzt (deps: `@napi-rs/canvas`, devDeps: `esbuild`);
  die Next.js-App wurde **nicht** vendoriert (nur die CLI).
- `public/` beschraenkt auf `coa/`, `flags/`, `fonts/` (Runtime-Assets der CLI).
- `cli/tests` entfernt (fuer den Build nicht noetig).
- Upstream-Code (src/lib, cli, assets) unveraendert uebernommen.

## Sync-Workflow (Updates vorab pruefen)

1. Fork `colonel302/license-plate-generator` mit Upstream syncen und dort den
   Diff pruefen (Review-Space; der lokale pristine Clone unter
   `C:\GitHub\third_party-src` hat Remote `fork` + `origin`=Upstream).
2. Diff gegen diesen Stand pruefen und dokumentieren.
3. Verzeichnis hier erneut vendorieren, SHA im CHANGELOG notieren,
   Image-Build + GUI-Fallback testen.