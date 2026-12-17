# Spritmonitor Connector Web-GUI

Web-Interface zur Verwaltung der erkannten Ladesessions: Gesamtbetrag nachtragen, Sessions löschen, historischen Sync starten.

## Voraussetzungen

- Docker + Docker Compose
- Laufender **Spritmonitor Connector** (HA Add-on) mit HTTP-API auf Port 8091
- Netzwerk-Zugriff zwischen Web-GUI und HA-Host

## Installation

### 1. Repository klonen

```bash
git clone https://github.com/colonel302/spritmonitor-connector.git
cd spritmonitor-connector/web-gui
```

### 2. Auf dem Server starten

```bash
docker compose up -d
```

Die GUI ist dann unter `http://<server-ip>:8091` erreichbar (oder über deinen NPM/Reverse-Proxy).

**Was du in der docker-compose.yml ggf. anpassen musst:**

| Variable | Bedeutung | Wann anpassen? |
|---|---|---|
| `CONNECTOR_URL` | Adresse des HA-Hosts, auf dem das Add-on „Spritmonitor Connector" mit HTTP-API (Port 8091) läuft | Nur wenn die GUI auf einem **anderen** Rechner läuft als HA. Standard `host.docker.internal` funktioniert nur auf demselben Host — dann bitte die echte IP eintragen, z. B. `http://192.168.1.50:8091` |
| `CONNECTOR_TOKEN` | API-Token des Connectors | Nur wenn im Add-on ein `api_token` gesetzt wurde |

Beides auch per Umgebungsvariable statt Datei-Editierbar:
```bash
CONNECTOR_URL=http://192.168.1.50:8091 docker compose up -d
```

### 3. NPM / Reverse-Proxy (optional)

Du hast erwähnt, dass du den NPM selbst einrichtest. Ein Beispiel für nginx:

```nginx
location /spritmonitor {
    proxy_pass http://<server-ip>:8091/;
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
# -> http://localhost:8091
```

## Architektur

```
Web-GUI (Port 8091)  →  HTTP-API des Connectors (Port 8091, auf dem HA-Host)
        ↓                        ↓
   Bootstrap-UI            /sessions, /command
                                ↓
                         state.json (Sessions)
                                ↓
                         Spritmonitor API
```

Die GUI schreibt Kommandos in eine Queue-Datei (`/data/.config/api_commands.json`), die der Connector im Hauptloop verarbeitet.