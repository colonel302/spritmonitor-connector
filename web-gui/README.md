# Spritmonitor Connector Web-GUI

Web-Interface zur Verwaltung der erkannten Ladesessions: Gesamtbetrag nachtragen, Sessions löschen, historischen Sync starten.

## Voraussetzungen

- Docker + Docker Compose
- Laufender **Spritmonitor Connector** (HA Add-on) mit HTTP-API auf Port 8091
- Netzwerk-Zugriff zwischen Web-GUI und HA-Host

## Installation

### 1. Auf dem Server (web.lan)

```bash
cd /pfad/zu/spritmonitor-connector/web-gui
docker compose up -d
```

Die GUI ist dann unter `http://web.lan:8090` erreichbar (oder über deinen NPM/Reverse-Proxy).

### 2. Verbindung zum Connector konfigurieren

In der `docker-compose.yml`:

```yaml
environment:
  - CONNECTOR_URL=http://<ha-host-ip>:8091  # IP deines HA-Servers
  - CONNECTOR_TOKEN=dein-api-token          # falls im Connector gesetzt
```

**Hinweis:** `host.docker.internal` funktioniert nur, wenn die GUI auf demselben Host wie HA läuft. Ansonsten die echte IP eintragen.

### 3. NPM / Reverse-Proxy (optional)

Du hast erwähnt, dass du den NPM selbst einrichtest. Ein Beispiel für nginx:

```nginx
location /spritmonitor {
    proxy_pass http://web.lan:8090/;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
}
```

## Funktionen

### Sessions anzeigen
- Liste aller erkannten Ladesessions (neueste zuerst)
- Status: `pending` (wartet auf Kosten), `cost_set` (Betrag eingetragen), `uploaded` (zu Spritmonitor übertragen)

### Gesamtbetrag nachtragen
1. Karte der Session öffnen
2. Betrag + Notiz eingeben
3. „Kosten setzen" klicken
4. Der Connector übernimmt den Betrag beim nächsten Upload

### Session löschen
- Klick auf „🗑️ Löschen" entfernt die Session aus der Liste (nicht aus Spritmonitor!)

### Historischen Sync starten
- Zeitraum angeben (Start/Ende)
- Der Connector rekonstruiert Ladesessions aus der HA-History und lädt sie hoch

## Sicherheit

**Wichtig:** Die GUI hat keinen eingebauten Login! Schütze sie über:
- NPM mit Basic-Auth / OAuth
- Firewall (nur lokales Netzwerk)
- VPN-Zugang

Falls der Connector ein `api_token` gesetzt hat, trage es in der `docker-compose.yml` unter `CONNECTOR_TOKEN` ein.

## Entwicklung

```bash
# Lokal testen (ohne Docker)
pip install flask
python app.py
# -> http://localhost:8090
```

## Architektur

```
Web-GUI (Port 8090)  →  HTTP-API des Connectors (Port 8091)
        ↓                        ↓
   Bootstrap-UI            /sessions, /command
                                ↓
                         state.json (Sessions)
                                ↓
                         Spritmonitor API
```

Die GUI schreibt Kommandos in eine Queue-Datei (`/data/.config/api_commands.json`), die der Connector im Hauptloop verarbeitet.