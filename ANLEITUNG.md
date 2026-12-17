# Schritt-für-Schritt-Anleitung: Spritmonitor Connector

## 1. Voraussetzungen

| Voraussetzung | Details |
|---|---|
| **Home Assistant** | Installation mit Supervisor (HAOS, nicht Container/Core) |
| **Mercedes-Konto** | Gültiges Fahrer-Assistance-Paket oder mbapi2020-Unterstützung |
| **Spritmonitor-Konto** | Kostenloses Konto unter [spritmonitor.de](https://www.spritmonitor.de) |
| **Integration „MercedesME 2020"** | In HA installiert (mbapi2020), mit Fahrzeug verbunden |

## 2. Mercedes-Daten in Home Assistant prüfen

### 2.1 Integration einrichten (falls noch nicht vorhanden)

1. **HA → Einstellungen → Geräte & Dienste → Integration hinzufügen**
2. Nach „MercedesME 2020" suchen und installieren
3. Mercedes-Konto-Daten eingeben (Login, Passwort, Region)
4. Fahrzeug auswählen und SENSOREN aktivieren:
   - `Ladeleistung` (charging_power)
   - `State of Charge` (SOC, Batteriestand in %)
   - `Odometer` (km-Stand)
   - Optional: `Charge Inlet Coupler` (Stecker connection)

### 2.2 Entity-IDs herausfinden

1. **HA → Einstellungen → Geräte & Dienste → Entitäten**
2. Nach „Mercedes" oder deinem Fahrzeugnamen suchen
3. Notiere dir die **Entity-IDs** der folgenden Sensoren:
   - `sensor.mein_auto_ladeleistung` (oder ähnlich, z. B. `sensor.en_bw_33_e_charging_power`)
   - `sensor.mein_auto_soc` (Batteriestand)
   - `sensor.mein_auto_odometer` (km-Stand)
   - Optional: `sensor.mein_auto_ladeanschluss` (Stecker-Status)

**Tipp:** Die Entity-IDs sehen oft so aus: `sensor.<fahrzeug_kennung>_<attribut>`  
Beispiel: `sensor.en_bw_33_e_charging_power` → Fahrzeug-Kennung = `en_bw_33_e`, Attribut = `charging_power`

## 3. Spritmonitor-Token besorgen

### 3.1 App-Token (offizieller Community-Token)

Spritmonitor stellt seit **Februar 2025** einen dedizierten, offiziellen
App-Token bereit — eine individuelle Anfrage ist **nicht mehr nötig**.
Den früheren Request-Link gibt es nicht mehr bzw. er ist abgeschaltet.

Verwende diesen Token (bestätigt durch Spritmonitor-Mitarbeiter im
[HA-Community-Forum](https://community.home-assistant.io/t/rest-sensor-for-spritmonitor-de-vehicle-fuel-and-cost-tracker/766137)):

```
190e3b1080a39777f369a4e9875df3d7
```

### 3.2 Bearer-Token erstellen

1. Einloggen auf [spritmonitor.de](https://www.spritmonitor.de)
2. Zur Passwort-Seite deines Kontos (`my_account/change_password.html`) — dort
   lässt sich ein neuer **Access-Bearer-Token** erzeugen
3. Neuen Token erstellen, z. B. „HA Connector"
4. **Bearer-Token** kopieren

**Wichtig:** Bewahre beide Token sicher auf — sie werden gleich in die secrets-Datei eingetragen.

## 4. Add-on installieren

### Variante A: Über GitHub (empfohlen)

1. **HA → Einstellungen → Add-ons → Add-on Store**
2. Oben rechts: **Repository hinzufügen**
3. URL eintragen: `https://github.com/colonel302/spritmonitor-connector`
4. „Spritmonitor Connector" installieren

### Variante B: Local Add-on

1. Repository klonen oder ZIP herunterladen
2. Ordner `spritmonitor-connector/` nach `/config/addons/` kopieren
3. **HA → Add-ons → Add-on Store → ⋮ (Drei-Punkte) → „Check for updates"**
4. Unter „Local add-ons" erscheint „Spritmonitor Connector" → installieren

## 5. Konfiguration: secrets-Datei anlegen

**Wichtig:** Die secrets-Datei wird **niemals** ins Git-Repo gepusht (steckt in `.gitignore`).

### 5.1 Via SSH/Filebrowser (HAOS)

1. **HA → Einstellungen → Add-ons → „Terminal & SSH" aktivieren** (falls nicht vorhanden)
2. Per SSH verbinden: `ssh root@<deine-ha-ip>`
3. Oder: **File editor** Add-on installieren und nutzen

### 5.2 secrets-Datei erstellen

```bash
# Pfad zum Add-on-Datenverzeichnis (im Container: /data, auf Host: /config/addons/<slug>/)
mkdir -p /config/addons/spritmonitor-connector/.config
cd /config/addons/spritmonitor-connector

# Vorlage kopieren
cp .config/secrets.example.json .config/secrets.json

# Datei bearbeiten (mit nano oder vim)
nano .config/secrets.json
```

Inhalt eintragen:
```json
{
  "sm_bearer_token": "DEIN_BEARER_TOKEN_VON_SCHRITT_3.2",
  "sm_app_token": "DEINE_APP_ID_VON_SCHRITT_3.1"
}
```

Speichern (`Ctrl+O`, `Enter`, `Ctrl+X` bei nano).

### 5.3 Alternative: config.json für individuelle Einstellungen

Falls du die Entity-IDs oder andere Parameter ändern möchtest:

```bash
cp .config/config.example.json .config/config.json
nano .config/config.json
```

Beispiel:
```json
{
  "charging_power_entity": "sensor.en_bw_33_e_charging_power",
  "soc_entity": "sensor.en_bw_33_e_state_of_charge",
  "odometer_entity": "sensor.en_bw_33_e_odometer",
  "coupler_entity": "sensor.en_bw_33_e_charge_inlet_coupler",
  "battery_capacity_kwh": 85.0,
  "timezone": "Europe/Berlin"
}
```

**Achtung:** Diese Datei überschreibt die Add-on-Optionen aus der UI.

## 6. Add-on starten und testen

1. **HA → Add-ons → Spritmonitor Connector**
2. **Konfiguration prüfen:**
   - `secrets_file`: `/data/.config/secrets.json` (Standard, muss existieren)
   - Entity-IDs korrekt? (falls nicht in config.json gesetzt, dann hier)
3. **Add-on starten**
4. **Logs beobachten:** Sollte melden:
   ```
   Lokale Konfiguration geladen: /data/.config/config.json
   Spritmonitor Connector laeuft. Poll=60s, Batterie=85.0 kWh, Fahrzeug=...
   ```

### 6.1 Test-Ladesession simulieren

1. Auto anschließen (oder Sensor-Werte manuell in HA ändern)
2. Warten bis Session erkannt wird (Log: „Ladesession gestartet")
3. Nach Ende der Session: Log sollte zeigen:
   ```
   Ladesession beendet: 45.23 kWh (SOC 20->85%), 120 min, Ø 22.6 kW
   Spritmonitor: Ladevorgang gespeichert (id=12345, 45.23 kWh)
   ```

## 7. Historische Daten nachladen (optional)

Falls du Ladesessions aus der Vergangenheit haben möchtest, die noch nicht in Spritmonitor sind:

1. **Add-on konfigurieren:**
   - `history_start`: z. B. `2024-01-01 00:00`
   - `history_end`: z. B. `2024-06-30 23:59`
   - `history_only`: `true` (nur Backfill, dann Stop)
2. **Add-on starten**
3. Logs beobachten:
   ```
   Backfill: analysiere History von 2024-01-01 00:00:00+01:00 bis 2024-06-30 23:59:00+01:00 ...
   Backfill abgeschlossen: 15 neue(r) Ladevorgang/ves hochgeladen, 18 Session(s) gefunden.
   ```

**Duplikatschutz:** Jede Session hat eine deterministische `clientid` — Spritmonitor speichert dieselbe ID nur einmal.

## 8. Troubleshooting

### „KEINE secrets-Datei unter /data/.config/secrets.json gefunden"

→ Secrets-Datei fehlt oder falscher Pfad. Siehe Schritt 5.

### „Spritmonitor lehnte ab: {...}"

→ Token falsch oder abgelaufen. Token neu erstellen (Schritt 3).

### Keine Ladesession wird erkannt

→ Entity-IDs prüfen (Schritt 2.2). Eventuell heißt die Entität bei dir anders.  
In HA: **Entwicklerwerkzeuge → Zustände** → nach „charging_power" oder „soc" suchen.

### Recorder-History zu kurz für Backfill

→ In `configuration.yaml` muss der Recorder den Zeitraum umfassen:
```yaml
recorder:
  purge_keep_days: 365  # mindestens so lang wie history_start zurückliegt
```

## 9. Quellen

- [Spritmonitor API-Dokumentation](https://api.spritmonitor.de/)
- [MercedesME 2020 Integration](https://www.home-assistant.io/integrations/mbapi2020/)
- [Spritmonitor: Elektrofahrzeuge tracken](https://www.spritmonitor.de/de/elektrofahrzeuge.html)