# Changelog — HA App (spritmonitor-connector)

## v0.1.33

- Neuer Command `import_sm`: importiert Ladeeinträge direkt von der
  Spritmonitor-List-API (`/vehicle/{id}/fuelings.json`, API 1.4.1) in
  die GUI-Sessions-Liste — für ältere Ladevorgänge jenseits der
  ~10-tägigen HA-Historie (z. B. 12.10.–20.12.). Nur Strom-Einträge
  (fuelsortid 19), Dedup über `sm_id` und Session-Key, Status
  `uploaded` mit echten Werten (kWh, Preis, km-Stand)

---

📜 **Frühere Stände:** [Git-Historie auf main](https://github.com/colonel302/spritmonitor-connector/commits/main)