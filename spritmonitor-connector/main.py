#!/usr/bin/env python3
"""Spritmonitor Connector — Home Assistant Add-on.

Erkennt Ladesessions aus den mbapi2020-Sensoren (Ladeleistung, SOC,
Odometer, optionale Steckverbindung) und traegt jede abgeschlossene
Session als Ladevorgang zu Spritmonitor ein (Menge in kWh, km-Stand,
SOC nach dem Laden, Durchschnittsleistung, Dauer).

Zusaetzlich: historischer Abgleich. Mit history_start/history_end
(Format: JJJJ-MM-TT HH:MM) werden beim Start alle Ladesessions aus
diesem Zeitraum aus der HA-History rekonstruiert und hochgeladen.
Duplikate werden verhindert durch
  1. eine lokale Upload-Liste in /data/state.json und
  2. einen deterministischen clientid pro Session (Spritmonitor
     speichert eine ID nur einmal).

Nur Standardbibliothek. Laeuft als Add-on mit SUPERVISOR_TOKEN.
"""

from __future__ import annotations

import base64
import json
import math
import os
import re
import socket
import ssl
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from zoneinfo import ZoneInfo

OPTIONS_PATH = "/data/options.json"
SECRETS_PATH = "/data/.config/secrets.json"
ALT_SECRETS_PATH = "/data/secrets.json"  # Fallback: /config/addons/<slug>/secrets.json
STATE_PATH = "/data/state.json"
SUPERVISOR_URL = os.environ.get("SUPERVISOR_URL", "http://supervisor")
SUPERVISOR_TOKEN = os.environ.get("SUPERVISOR_TOKEN", "")
HA_API = f"{SUPERVISOR_URL}/core/api"

SM_API = "https://api.spritmonitor.de/v1"

# Deterministische clientid: gleiche Session -> gleiche ID -> kein Duplikat,
# auch wenn der Backfill mehrmals ueber denselben Zeitraum laeuft.
CLIENTID_NAMESPACE = uuid.uuid5(uuid.NAMESPACE_URL, "mercedes-connector.spritmonitor")

DEFAULTS = {
    "charging_power_entity": "sensor.mein_auto_ladeleistung",
    "soc_entity": "sensor.mein_auto_soc",
    "odometer_entity": "sensor.mein_auto_odometer",
    "coupler_entity": "",
    "battery_capacity_entity": "",
    "battery_capacity_kwh": 85.0,
    "poll_interval": 60,
    "start_power_kw": 1.0,
    "end_power_kw": 0.5,
    "end_grace_minutes": 10,
    "min_session_kwh": 0.5,
    "timezone": "Europe/Berlin",
    "secrets_file": "/data/.config/secrets.json",
    # Offizieller Spritmonitor-Community-App-Token (seit Feb 2025 fest,
    # keine individuelle Anfrage mehr noetig). Quelle: HA-Community-Forum.
    "sm_app_token": "190e3b1080a39777f369a4e9875df3d7",
    "sm_vehicle_id": 0,
    "sm_tank_id": 0,
    "co2_g_per_kwh": 465,
    "price_per_kwh": 0.0,
    "history_start": "",
    "history_end": "",
    "history_only": False,
    "costs_file": "/data/.config/costs.json",
    "api_port": 8091,
    "api_token": "",
    "auto_upload": False,
}

# mbapi2020 v0.48.0 (#556): Coupler-/Lock-Werte enthalten keine Leerzeichen
# mehr, sondern Unterstriche ("vehicle_not_plugged"); der Vergleich normalisiert
# beide Formen, damit Alt- und Neubuchstaben laufen (Auftrag 29.12.).
PLUGGED_OUT_STATES = {"vehicle not plugged", "unplugged", "not plugged", "disconnected", "open"}

# Weckt den Hauptloop sofort auf, sobald ein API-Kommando eingeht
_CMD_EVENT = threading.Event()


def log(msg: str) -> None:
    print(f"[{datetime.now(timezone.utc).astimezone().isoformat(timespec='seconds')}] {msg}", flush=True)


def to_float(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def load_options() -> dict:
    opts = dict(DEFAULTS)
    try:
        with open(OPTIONS_PATH, encoding="utf-8") as fh:
            opts.update(json.load(fh))
    except FileNotFoundError:
        log("WARNING: keine options.json gefunden, starte mit Defaults")
    except (json.JSONDecodeError, OSError) as err:
        log(f"WARNING: options.json unlesbar ({err}), starte mit Defaults")
    return opts


def load_local_config(opts: dict) -> dict:
    """Liest individuelle Konfiguration aus /data/.config/config.json.

    Ueberschreibt die Add-on-Options (entities, Zeitzone, Schwellenwerte etc.).
    Die Datei liegt NIE im Git-Repo (siehe .gitignore), sondern nur auf dem HA-Host.
    Vorlage: .config/config.example.json.
    """
    path = os.path.join(os.path.dirname(opts.get("secrets_file") or SECRETS_PATH), "config.json")
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        if not isinstance(data, dict):
            log(f"WARNING: {path} enthaelt kein JSON-Objekt — ignoriert")
            return {}
        log(f"Lokale Konfiguration geladen: {path}")
        return data
    except FileNotFoundError:
        return {}
    except (json.JSONDecodeError, OSError) as err:
        log(f"WARNING: config-Datei {path} unlesbar ({err})")
        return {}


def load_secrets(opts: dict) -> dict:
    """Liest die Token aus einer lokalen Datei.

    Suchreihenfolge:
      1. Pfad aus Option secrets_file (falls gesetzt)
      2. /data/.config/secrets.json  (Host: /config/addons/<slug>/.config/secrets.json)
      3. /data/secrets.json          (Host: /config/addons/<slug>/secrets.json)

    Die Datei liegt NIE im Git-Repo (siehe .gitignore), sondern nur auf dem HA-Host.
    Vorlage: secrets.example.json. Format:
      {"sm_bearer_token": "...", "sm_app_token": "..."}
    """
    candidates = []
    if opts.get("secrets_file"):
        candidates.append(opts["secrets_file"])
    candidates.extend([SECRETS_PATH, ALT_SECRETS_PATH])

    for path in candidates:
        try:
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
            if not isinstance(data, dict):
                log(f"WARNING: {path} enthaelt kein JSON-Objekt — ignoriert")
                continue
            log(f"Secrets geladen: {path}")
            return data
        except FileNotFoundError:
            continue
        except (json.JSONDecodeError, OSError) as err:
            log(f"WARNING: secrets-Datei {path} unlesbar ({err})")
            continue

    log("Keine secrets-Datei gefunden — verwende Token aus App-Optionen "
        "(falls gesetzt). Vorlage: secrets.example.json")
    return {}


def load_state() -> dict:
    try:
        with open(STATE_PATH, encoding="utf-8") as fh:
            return json.load(fh)
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return {"uploaded": [], "session": None, "sessions": []}


def save_state(state: dict) -> None:
    state["uploaded"] = state.get("uploaded", [])[-500:]
    # Sessions-Liste begrenzen (max. 200 letzte Sessions)
    if "sessions" in state:
        state["sessions"] = state["sessions"][-200:]
    tmp = STATE_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(state, fh)
    os.replace(tmp, STATE_PATH)


def get_tz(name: str) -> ZoneInfo:
    try:
        return ZoneInfo(name)
    except Exception:  # noqa: BLE001
        log(f"WARNING: Zeitzone '{name}' unbekannt, nutze UTC")
        return ZoneInfo("UTC")


def parse_user_dt(value: str, tz: ZoneInfo) -> datetime | None:
    """Akzeptiert 'JJJJ-MM-TT HH:MM', 'JJJJ-MM-TTTHH:MM' oder ISO mit Zone."""
    value = value.strip().replace("T", " ")
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, fmt).replace(tzinfo=tz)
        except ValueError:
            continue
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=tz)
    except ValueError:
        return None


def build_attributes(opts: dict, session_end: datetime) -> str:
    """Baut das attributes-Feld fuer Spritmonitor.

    Reifen:  Oktober bis Ostern = Winterreifen, sonst Sommerreifen.
            Manuell ueberschreibbar via opts["tire_type"] (winter|summer|allseason).
    Fahrstil: Standard "normal", manuell ueberschreibbar via opts["driving_style"].
    Klima:    Standard an ("ac"), manuell aenderbar via opts["climate_on"] (bool).
    Heizung:  auto (Standard) = Wintermonate Oktober-April an; manuell on|off.
    """
    parts = []

    # Reifenart
    tire = str(opts.get("tire_type") or "").strip().lower()
    if not tire or tire == "auto":
        # Automatisch: Oktober-April = Winter, Mai-Sep = Sommer
        month = session_end.month
        tire = "wintertires" if month in (10, 11, 12, 1, 2, 3, 4) else "summertires"
    tire_map = {"winter": "wintertires", "summer": "summertires", "allseason": "allyeartires"}
    parts.append(tire_map.get(tire, "summertires"))

    # Fahrstil
    style = str(opts.get("driving_style") or "normal").strip().lower()
    if style not in ("slow", "normal", "fast"):
        style = "normal"
    parts.append(style)

    # Klima (Standard: an)
    if opts.get("climate_on", True):
        parts.append("ac")

    # Standheizung (auto: Oktober-April an, manuell on|off)
    heating = str(opts.get("heating") or "auto").strip().lower()
    if heating == "auto":
        heating_on = session_end.month in (10, 11, 12, 1, 2, 3, 4)
    else:
        heating_on = heating == "on"
    if heating_on:
        parts.append("heating")

    return ",".join(parts)


# --------------------------------------------------------------------------
# Home-Assistant-Zugriff (Supervisor-API)
# --------------------------------------------------------------------------

# Entities, deren "nicht gefunden (404)" bereits gemeldet wurde — vermeidet
# die Log-Flut, wenn Entity-IDs sich geaendert haben (z. B. Geraet/Entities
# neu angelegt). Zurueckgesetzt bei jedem App-Start.
_MISSING_ENTITIES_WARNED: set[str] = set()


def ha_request(path: str) -> dict | list | None:
    req = urllib.request.Request(f"{HA_API}{path}",
                                 headers={"Authorization": f"Bearer {SUPERVISOR_TOKEN}"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as err:
        if err.code == 404 and path.startswith("/states/"):
            entity = urllib.parse.unquote(path[len("/states/"):])
            if entity not in _MISSING_ENTITIES_WARNED:
                _MISSING_ENTITIES_WARNED.add(entity)
                log(f"WARNING: Entity '{entity}' nicht gefunden (HTTP 404). "
                    f"Falls sich die ID geaendert hat (z. B. Geraet/Entities neu "
                    f"angelegt): neue ID in Home Assistant nachschlagen, in den "
                    f"Connector-Optionen setzen und App neu starten. "
                    f"Weitere Meldungen fuer diese Entitaet werden unterdrueckt.")
        else:
            log(f"WARNING: HA-API {path} -> HTTP {err.code}")
        return None
    except (urllib.error.URLError, OSError, json.JSONDecodeError) as err:
        log(f"WARNING: HA-API {path} nicht erreichbar: {err}")
        return None


def ha_get_state(entity_id: str):
    if not entity_id:
        return None
    data = ha_request(f"/states/{urllib.parse.quote(entity_id, safe='')}")
    if isinstance(data, dict):
        return data.get("state")
    return None


# --------------------------------------------------------------------------
# Home-Assistant WebSocket-API (Long-Term-Statistics-Fallback)
# --------------------------------------------------------------------------
# Die REST-API (Supervisor-Proxy) liefert nur States aus der States-Tabelle;
# aeltere Werte liegen in den Long-Term-Statistics und sind nur ueber die
# WS-API (recorder/statistics_during_period) erreichbar. Minimaler
# Stdlib-Client (Auftrag 27.12.); bei Fehlern (z. B. Auth) degradieren die
# Aufrufer graceful auf die vorhandenen Quellen.

_WS_WARNED = False


def _ws_open(url: str, timeout: float = 10.0):
    """Rohes WebSocket-Handshake (stdlib); liefert (sock, Restpuffer)."""
    m = re.match(r"(wss?)://([^:/?#]+)(?::(\d+))?(/[^?#]*)?", url)
    if not m:
        raise ValueError(f"ungueltige WS-URL: {url}")
    scheme, host, port, path = m.group(1), m.group(2), m.group(3), m.group(4) or "/"
    if port is None:
        port = "443" if scheme == "wss" else "80"
    raw = socket.create_connection((host, int(port)), timeout=timeout)
    if scheme == "wss":
        raw = ssl.create_default_context().wrap_socket(raw, server_hostname=host)
    raw.settimeout(timeout)
    key = base64.b64encode(os.urandom(16)).decode()
    raw.sendall((f"GET {path} HTTP/1.1\r\n"
                 f"Host: {host}:{port}\r\n"
                 f"Upgrade: websocket\r\nConnection: Upgrade\r\n"
                 f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
    buf = b""
    while b"\r\n\r\n" not in buf:
        chunk = raw.recv(1)
        if not chunk:
            raise ConnectionError("WS-Handshake: Verbindung geschlossen")
        buf += chunk
    head, _, rest = buf.partition(b"\r\n\r\n")
    status = head.split(b"\r\n", 1)[0].decode(errors="replace")
    if " 101" not in status:
        raise ConnectionError(f"WS-Handshake fehlgeschlagen: {status}")
    return raw, rest


def _ws_send(raw, obj: dict) -> None:
    data = json.dumps(obj).encode()
    mask = os.urandom(4)
    head = bytearray([0x81])  # FIN + Textframe
    n = len(data)
    if n < 126:
        head.append(0x80 | n)
    elif n < 0x10000:
        head.append(0x80 | 126)
        head += n.to_bytes(2, "big")
    else:
        head.append(0x80 | 127)
        head += n.to_bytes(8, "big")
    head += mask
    raw.sendall(bytes(head) + bytes(b ^ mask[i & 3] for i, b in enumerate(data)))


def _ws_pong(raw, payload: bytes) -> None:
    mask = os.urandom(4)
    head = bytearray([0x8A, 0x80 | len(payload)])
    head += mask
    raw.sendall(bytes(head) + bytes(b ^ mask[i & 3] for i, b in enumerate(payload)))


def _ws_recv(raw, buf: bytes):
    """Naechste Text-JSON-Nachricht (Ping/Pong/Close behandelt)."""
    while True:
        while len(buf) < 2:
            chunk = raw.recv(4096)
            if not chunk:
                raise ConnectionError("WS: Verbindung geschlossen")
            buf += chunk
        opcode = buf[0] & 0x0F
        length = buf[1] & 0x7F
        off = 2
        if length == 126:
            while len(buf) < off + 2:
                buf += raw.recv(4096)
            length = int.from_bytes(buf[off:off + 2], "big")
            off += 2
        elif length == 127:
            while len(buf) < off + 8:
                buf += raw.recv(4096)
            length = int.from_bytes(buf[off:off + 8], "big")
            off += 8
        if buf[1] & 0x80:
            off += 4
        while len(buf) < off + length:
            buf += raw.recv(65536)
        payload = buf[off:off + length]
        buf = buf[off + length:]
        if opcode == 0x9:
            _ws_pong(raw, payload)
            continue
        if opcode == 0xA:
            continue
        if opcode == 0x8:
            raise ConnectionError("WS: Server schliesst")
        return json.loads(payload.decode()), buf


def ha_ws_call(opts: dict, cmd: dict):
    """Einmaliger Aufruf der HA-WS-API (auth + Kommando). None bei Fehlern —
    die Aufrufer degradieren dann auf die vorhandenen Quellen."""
    global _WS_WARNED
    url = str(opts.get("ha_ws_url") or "ws://homeassistant:8123/api/websocket")
    token = str(opts.get("ha_ws_token") or "") or SUPERVISOR_TOKEN
    if not token:
        return None
    raw = None
    try:
        raw, buf = _ws_open(url)
        msg, buf = _ws_recv(raw, buf)
        if msg.get("type") == "auth_required":
            _ws_send(raw, {"type": "auth", "access_token": token})
            msg, buf = _ws_recv(raw, buf)
        if msg.get("type") != "auth_ok":
            if not _WS_WARNED:
                _WS_WARNED = True
                log("WARNING: WS-Auth abgelehnt — Statistik-Fallback aus. "
                    "Loesung: Long-Lived Access Token in HA erstellen (Profil -> "
                    "Sicherheit) und als ha_ws_token in die Connector-Optionen "
                    "setzen (ha_ws_url fuer eine andere WS-Adresse).")
            return None
        _ws_send(raw, dict(cmd, id=1))
        while True:
            msg, buf = _ws_recv(raw, buf)
            if msg.get("id") == 1:
                if msg.get("success"):
                    return msg.get("result")
                log(f"WARNING: WS-Kommando {cmd.get('type')} fehlgeschlagen: "
                    f"{msg.get('error')}")
                return None
    except (ConnectionError, OSError, ValueError, json.JSONDecodeError) as err:
        if not _WS_WARNED:
            _WS_WARNED = True
            log(f"WARNING: WS-API {url} nicht erreichbar: {err} — "
                f"Statistik-Fallback fuer diese Session uebersprungen")
        return None
    finally:
        if raw is not None:
            try:
                raw.close()
            except OSError:
                pass
    return None


def ha_history(entity_ids: list[str], start: datetime, end: datetime) -> dict[str, list[tuple[datetime, float | None]]]:
    """Holt die Recorder-History fuer mehrere Entitaeten als Zeitreihen."""
    params = urllib.parse.urlencode({
        "filter_entity_id": ",".join(e for e in entity_ids if e),
        "end_time": end.astimezone(timezone.utc).isoformat(),
        "significant_changes_only": 0,
    })
    start_iso = start.astimezone(timezone.utc).isoformat()
    data = ha_request(f"/history/period/{start_iso}?{params}")
    series: dict[str, list[tuple[datetime, float | None]]] = {}
    if not isinstance(data, list):
        return series
    for block in data:
        if not isinstance(block, list):
            continue
        for st in block:
            eid = st.get("entity_id")
            if not eid:
                continue
            try:
                ts = datetime.fromisoformat(st.get("last_updated", "")).astimezone(timezone.utc)
            except ValueError:
                continue
            series.setdefault(eid, []).append((ts, to_float(st.get("state"))))
    for values in series.values():
        values.sort(key=lambda item: item[0])
    return series


# --------------------------------------------------------------------------
# Spritmonitor-Client
# --------------------------------------------------------------------------

class SpritmonitorClient:
    def __init__(self, bearer: str, app_token: str):
        self.bearer = bearer
        self.app_token = app_token

    def _request(self, url: str, params: dict | None = None) -> dict:
        # Wie im offiziellen Spritmonitor-Sample: GET mit Query-Parametern,
        # auch fuer das Anlegen eines Eintrags.
        query = "?" + urllib.parse.urlencode(params) if params else ""
        req = urllib.request.Request(url + query)
        req.add_header("Authorization", f"Bearer {self.bearer}")
        req.add_header("Application-ID", self.app_token)
        req.add_header("User-Agent", "Spritmonitor-Connector HA Add-on")
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode())

    @staticmethod
    def _check(result):
        # Spritmonitor antwortet bei Ablehnung mit HTTP 200 — Body pruefen!
        if isinstance(result, dict) and result.get("errors"):
            raise RuntimeError(f"Spritmonitor lehnte ab: {json.dumps(result.get('errormessages', {}))}")
        return result

    def list_fuelings(self, vehicle_id: int, tank_id: int = 0, offset: int = 0, limit: int = 50) -> list:
        """Listet Lade-/Tank-Eintraege (API 1.4.1: /vehicle/{id}/fuelings.json,
        sortiert nach Datum absteigend). tank_id=0 => alle Tanks."""
        if tank_id:
            url = f"{SM_API}/vehicle/{vehicle_id}/tank/{tank_id}/fuelings.json"
        else:
            url = f"{SM_API}/vehicle/{vehicle_id}/fuelings.json"
        data = self._check(self._request(url, {"offset": offset, "limit": limit}))
        if isinstance(data, list):
            return data
        if isinstance(data, dict):
            return data.get("fuelings", [])
        return []

    def resolve_vehicle_tank(self, vehicle_id: int, tank_id: int) -> tuple[int, int]:
        if vehicle_id and tank_id:
            return vehicle_id, tank_id
        data = self._request(f"{SM_API}/vehicles.json")
        # API kann Dict {"vehicles": [...]} oder direkte Liste [...] zurueckgeben
        if isinstance(data, list):
            vehicles = data
        elif isinstance(data, dict):
            vehicles = data.get("vehicles", [])
        else:
            vehicles = []
        if not vehicles:
            raise RuntimeError("keine Fahrzeuge im Spritmonitor-Konto gefunden")
        veh = vehicles[0] if not vehicle_id else next((v for v in vehicles if v.get("id") == vehicle_id), None)
        if veh is None:
            raise RuntimeError(f"Fahrzeug {vehicle_id} nicht gefunden")
        # Tanks ueber separaten Endpoint holen (vehicles.json liefert sie nicht immer)
        vid = int(veh["id"])
        try:
            tanks_data = self._request(f"{SM_API}/vehicle/{vid}/tanks.json")
            if isinstance(tanks_data, list):
                tanks = tanks_data
            elif isinstance(tanks_data, dict):
                tanks = tanks_data.get("tanks", [])
            else:
                tanks = []
        except (urllib.error.URLError, OSError) as err:
            log(f"WARNING: Tanks fuer Fahrzeug {vid} nicht abrufbar: {err}")
            tanks = []
        if not tanks:
            raise RuntimeError(
                f"Fahrzeug {vid} hat keine Tanks — bitte auf spritmonitor.de einen Tank "
                f"hinzufuegen und sm_tank_id in den App-Optionen setzen")
        tank = tanks[0] if not tank_id else next((t for t in tanks if t.get("id") == tank_id), None)
        if tank is None:
            raise RuntimeError(f"Tank {tank_id} fuer Fahrzeug {vid} nicht gefunden")
        # Fahrzeugdetails fuer die Web-GUI merken (Name/Kennzeichen/Bild)
        # vehicles.json liefert: id, make, model, sign, consumption, tripsum
        # Bild-URL folgt dem Muster: https://www.spritmonitor.de/pics/vehicle/{id}.jpg
        self.vehicle_name = str(veh.get("sign", "") or f"{veh.get('make', '')} {veh.get('model', '')}".strip() or vid)
        self.vehicle_make = str(veh.get("make", ""))
        self.vehicle_model = str(veh.get("model", ""))
        # Explizites Bild-Feld der API pruefen, sonst Standard-URL aus Fahrzeug-ID ableiten
        self.vehicle_image = str(
            veh.get("image_url", "") or veh.get("image", "") or veh.get("picture", "")
            or f"https://www.spritmonitor.de/pics/vehicle/{vid}.jpg"
        )
        # Basisdaten via getconfig.json holen (Fahrzeugart, Kraftstoff, Leistung, etc.)
        try:
            config = self._request(f"{SM_API}/vehicle/{vid}/getconfig.json")
            if isinstance(config, dict):
                self.vehicle_config = config
            else:
                self.vehicle_config = {}
        except (urllib.error.URLError, OSError) as err:
            log(f"WARNING: Fahrzeug-Config fuer {vid} nicht abrufbar: {err}")
            self.vehicle_config = {}
        # Tacho + Strecke aus vehicles.json holen (tripsum ist dort)
        self.vehicle_tachometer = veh.get("tripsum", 0)
        self.vehicle_trip = veh.get("tripsum", 0)
        log(f"Spritmonitor: nutze Fahrzeug '{self.vehicle_name}' "
            f"(id={vid}), Tank id={tank.get('id')}")
        return vid, int(tank["id"])

    def add_charging(self, vehicle_id: int, tank_id: int, session: dict, price_per_kwh: float,
                     tz: ZoneInfo, attributes: str = "", streets: str = "",
                     quantity: float | None = None, price: float | None = None,
                     stationname: str = "", location: str = "") -> int:
        end_dt = datetime.fromisoformat(session["end_time"]).astimezone(tz)
        # Ladetyp fuer Spritmonitor: bevorzugt den Typ der Session (ggf.
        # manuell gesetzt — einzelne Quelle der Wahrheit); sonst aus der
        # Spitzenleistung ableiten (Grenze 22 kW AC)
        current_type = str(session.get("charge_type") or "").lower()
        if current_type not in ("ac", "dc"):
            current_type = "dc" if session.get("max_power_kw", 0) > 22.0 else "ac"
        # Echte Werte aus der Web-GUI uebersteuern die SOC-Schaetzung
        qty = session["kwh"] if quantity is None else quantity
        pr = round(session["kwh"] * price_per_kwh, 2) if price is None else round(price, 2)
        params = {
            "date": end_dt.strftime("%d.%m.%Y"),
            "type": "notfull",
            "odometer": round(session["end_odometer"], 1),
            "trip": round(max(0.0, session["end_odometer"] - session["start_odometer"]), 1),
            "quantity": round(qty, 2),
            "quantityunitid": 5,       # kWh
            "fuelsortid": 19,          # Strom
            "price": pr,
            "currencyid": 0,           # EUR
            "percent": round(session["end_soc"]),
            "charging_power": round(session["avg_power_kw"], 1),
            "charging_duration": round(session["duration_minutes"]),
            "charge_info": f"{current_type},source_vehicle",
            # Anbieter: explizit uebergeben (GUI) oder das Feld der Session
            # (z. B. manuell gesetzt); sonst "Home" — gilt fuer ALLE Upload-
            # Pfade (26.12.17: Auto-Upload lieferte bisher immer "Home")
            "stationname": stationname or session.get("stationname") or "Home",
            "clientid": session["clientid"],
        }
        if location:
            params["location"] = location
        if attributes:
            params["attributes"] = attributes
        if streets:
            params["streets"] = streets
        result = self._check(self._request(
            f"{SM_API}/vehicle/{vehicle_id}/tank/{tank_id}/fueling.json", params))
        return int(result["id"])

    def add_costnote(self, vehicle_id: int, cost: dict) -> int:
        """Fuegt einen manuellen Kosteneintrag (Versicherung, Steuer, Waschanlage, ...) hinzu.

        Endpoint: GET /vehicle/{vehicleId}/costnote.json (offizielle API, wie im
        Sample-Code 'Manage_Expense_Entries' von FundF). Parameter:
          date=TT.MM.JJJJ, costtype=<id>, price, currencyid, odometer, note,
          repeatinterval (Monate, 0 = einmalig), clientid (Idempotenz).
        """
        params = {
            "date": cost["date"],                 # TT.MM.JJJJ
            "costtype": int(cost["costtype"]),    # z. B. 7 = Versicherung
            "price": round(float(cost["price"]), 2),
            "currencyid": int(cost.get("currencyid", 0)),  # 0 = EUR
            "odometer": round(float(cost.get("odometer", 0)), 1),
            "note": cost.get("note", ""),
            "repeatinterval": int(cost.get("repeatinterval", 0)),
            "clientid": cost["clientid"],
        }
        result = self._check(self._request(f"{SM_API}/vehicle/{vehicle_id}/costnote.json", params))
        return int(result["id"])


def load_costs(opts: dict) -> list[dict]:
    """Liest manuelle Kosteneintraege aus der lokalen costs-Datei.

    Standard: /data/.config/costs.json (nie im Repo, siehe .gitignore).
    Vorlage: .config/costs.example.json. Format: Liste von Objekten mit
      date (TT.MM.JJJJ), costtype (int), price, [currencyid], [odometer],
      [note], [repeatinterval].
    """
    path = opts.get("costs_file") or "/data/.config/costs.json"
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        if isinstance(data, dict):
            data = data.get("costs", [])
        if not isinstance(data, list):
            log(f"WARNING: {path} enthaelt keine Liste — ignoriert")
            return []
        return [c for c in data if isinstance(c, dict)]
    except FileNotFoundError:
        return []
    except (json.JSONDecodeError, OSError) as err:
        log(f"WARNING: costs-Datei {path} unlesbar ({err})")
        return []


def cost_clientid(cost: dict) -> str:
    """Deterministisch: gleicher Eintrag -> gleiche clientid -> kein Duplikat."""
    key = f"{cost.get('date')}|{cost.get('costtype')}|{cost.get('price')}|{cost.get('note', '')}"
    return uuid.uuid5(CLIENTID_NAMESPACE, f"cost:{key}").hex


def upload_costs(opts: dict, state: dict, sm: SpritmonitorClient) -> None:
    """Laedt manuelle Kosteneintraege hoch (idempotent via clientid + lokale Liste)."""
    costs = load_costs(opts)
    if not costs:
        return
    uploaded = set(state.get("uploaded_costs", []))
    for cost in costs:
        cid = cost_clientid(cost)
        if cid in uploaded:
            continue
        try:
            fid = sm.add_costnote(opts["_sm_vehicle"], {**cost, "clientid": cid})
            uploaded.add(cid)
            state["uploaded_costs"] = list(uploaded)
            save_state(state)
            log(f"Spritmonitor: Kosteneintrag gespeichert (id={fid}, "
                f"{cost.get('date')}, Typ {cost.get('costtype')}, {cost.get('price')} EUR)")
        except (RuntimeError, urllib.error.URLError, OSError, json.JSONDecodeError,
                KeyError, ValueError) as err:
            log(f"WARNING: Kosteneintrag-Upload fehlgeschlagen ({cost.get('date')}): {err}")


def session_clientid(key: str) -> str:
    """Deterministisch: dieselbe Session erhaelt immer dieselbe clientid."""
    return uuid.uuid5(CLIENTID_NAMESPACE, key).hex


def session_key(start_time: str, start_soc) -> str:
    return f"{start_time}|{start_soc}"


# --------------------------------------------------------------------------
# Duplikatschutz ueber Zeitueberlappung (Auftrag 27.12.)
# --------------------------------------------------------------------------
# Live-Erkennung und History-Rekonstruktion koennen fuer denselben Lade-
# vorgang leicht abweichende Zeitstempel/SOCs liefern; exakte Keys
# greifen dann nicht und es entstehen Duplikate (beobachtet nach GUI-
# Sync 27.12.). Deshalb zusaetzlich Zeitueberlappung pruefen.

_STATUS_PRIORITY = {"uploaded": 3, "cost_set": 2, "changed": 2,
                    "pending": 1, "error": 0}


def _sessions_overlap(a: dict, b: dict, grace_minutes: float = 15.0) -> bool:
    """Zeitliche Ueberlappung zweier Sessions (mit kleiner Toleranz)."""
    try:
        a0 = datetime.fromisoformat(str(a.get("start_time", "")))
        a1 = datetime.fromisoformat(str(a.get("end_time", "")))
        b0 = datetime.fromisoformat(str(b.get("start_time", "")))
        b1 = datetime.fromisoformat(str(b.get("end_time", "")))
    except ValueError:
        return False
    g = timedelta(minutes=grace_minutes)
    return a0 - g < b1 and b0 - g < a1


def _find_overlapping(sessions: list, session: dict) -> dict | None:
    """Erste Session in der Liste, die zeitlich mit `session` kollidiert."""
    for s in sessions:
        if _sessions_overlap(s, session):
            return s
    return None


def _dedupe_sessions(state: dict) -> int:
    """Entfernt zeitliche Duplikate aus der Sessions-Liste (Start-Cleanup).

    Innerhalb einer ueberlappenden Gruppe bleibt der Eintrag mit dem
    hoeheren Status (uploaded > cost_set/changed > pending > error);
    bei Gleichstand der fruehere Start. Entfernte Duplikate werden
    geloggt. Rueckgabe: Anzahl entfernter Eintraege.
    """
    sessions = sorted(state.get("sessions", []),
                      key=lambda s: str(s.get("start_time", "")))
    kept: list = []
    removed = 0
    for s in sessions:
        dup = _find_overlapping(kept, s)
        if dup is None:
            kept.append(s)
            continue
        removed += 1
        log(f"Cleanup: zeitliches Duplikat entfernt — "
            f"{str(s.get('start_time', ''))[:16]} (Status {s.get('status', '?')})")
        if (_STATUS_PRIORITY.get(str(s.get("status", "")), 0)
                > _STATUS_PRIORITY.get(str(dup.get("status", "")), 0)):
            kept[kept.index(dup)] = s  # besserer Eintrag gewinnt
    state["sessions"] = kept
    return removed


def _migrate_odo_markers(state: dict) -> int:
    """Einmalige km-Markierungs-Bereinigung (26.12.15, 27.12.): Der alte
    SM-Import-Code setzte odo_manual=True pauschal fuer JEDE importierte
    Session; die GUI zeigte das als «manuell» (bernstein). Sessions mit
    Quellen-Prioritaet (Auftrag 27.12.): HA > manuell > Spritmonitor.
    Spritmonitor ist Export-Ziel und diente nur als Notnaehr-Quelle; die
    km-Werte sind Fahrzeugdaten und gehoeren deshalb nach der
    Umstellung auf odo_from_ha (cyan) statt sm_src.odo (gruen). Sessions
    ohne SM-Heritage behalten odo_manual (echte manuelle Eingabe ueber
    die Web-GUI bleibt bernstein)."""
    n = 0
    for s in state.get("sessions", []):
        if not s.get("odo_manual"):
            continue
        if not (s.get("sm_id") or s.get("sm_src")):
            continue
        s["odo_manual"] = False
        s["odo_from_ha"] = True
        n += 1
    if n:
        log(f"Migriere km-Markierung: {n} SM-Import-Session(s) "
            f"odo_manual -> sm_src.odo")
    return n


def _migrate_sm_src(state: dict) -> int:
    """Einmalige Quellen-Markierung fuer Altsessions (GUI-Faerbung,
    27.12.): Sessions mit Spritmonitor-Import (sm_id) ohne sm_src
    bekommen ihre Herkunft nachgeleitet. Felder mit manuellem/HA-/
    Mess-Flag bleiben unmarkiert bzw. behalten ihren Marker."""
    n = 0
    for s in state.get("sessions", []):
        if not s.get("sm_id") or "sm_src" in s:
            continue
        src: dict = {}
        if s.get("kwh") and not s.get("measured") and not s.get("kwh_manual"):
            src["kwh"] = True
        if s.get("total_cost") and not s.get("cost_manual"):
            src["cost"] = True
        if (s.get("start_odometer") or s.get("end_odometer")) \
                and not s.get("odo_manual"):
            src["odo"] = True
        if s.get("duration_minutes") and not s.get("duration_manual"):
            src["dur"] = True
        if (s.get("end_soc") is not None and not s.get("soc_manual")
                and not s.get("soc_from_ha")):
            src["soc"] = True
        s["sm_src"] = src
        n += 1
    if n:
        log(f"Migriere Quellen-Markierung fuer {n} Altsession(s)")
    return n


def _migrate_start_time_markers(state: dict) -> int:
    """Startzeit-Provenienz fuer Altsessions nachtragen (Auftrag 28.12.):
    Sessions, deren Zeiten aus dem HA-Power-Fenster stammen
    (dur_from_ha/end_time_from_ha), hatten kein Startzeit-Flag — die GUI
    zeigte deshalb keinen Herkunftspunkt bei der Startzeit (z. B. 26.12.).
    Manuell gesetzte Zeiten und 18:00-Platzhalter bleiben unangetastet."""
    n = 0
    for s in state.get("sessions", []):
        if s.get("start_time_manual") or s.get("start_time_synced"):
            continue
        st = str(s.get("start_time", ""))
        if len(st) < 19 or st[11:19] == "18:00:00":
            continue
        if s.get("dur_from_ha") or s.get("end_time_from_ha"):
            s["start_time_synced"] = True
            n += 1
    if n:
        log(f"Migriere Startzeit-Markierung fuer {n} Altsession(s)")
    return n


def _migrate_charge_type_markers(state: dict) -> int:
    """Ladetyp-Provenienz fuer Altsessions nachtragen (Auftrag 28.12.):
    Sessions mit sm_id, deren Ladetyp weder manuell gesetzt
    (charge_type_manual) noch aus der HA-Leistung abgeleitet
    (power_from_ha) ist, stammt aus dem Spritmonitor-Import — sm_src.type
    fehlte bisher (20.10., 23.11., 27.11., 28.11., 06.12., 20.12.),
    weshalb die GUI am Ladetyp-Badge keinen Gruen-Punkt zeigte.
    Manuelle und HA-abgeleitete Typen behalten ihren Vorrang-Marker."""
    n = 0
    for s in state.get("sessions", []):
        if s.get("charge_type_manual") or s.get("power_from_ha"):
            continue
        if not s.get("charge_type") or not s.get("sm_id"):
            continue
        src = s.setdefault("sm_src", {})
        if not src.get("type"):
            src["type"] = True
            n += 1
    if n:
        log(f"Migriere Ladetyp-Markierung fuer {n} Altsession(s)")
    return n


# --------------------------------------------------------------------------
# Session-Abschluss bauen (gemeinsam fuer Live und History)
# --------------------------------------------------------------------------

def battery_capacity_kwh(opts: dict) -> float:
    """Nutzbare Batteriekapazitaet in kWh, Quellen in Prioritaet:
    1. battery_capacity_entity (manuelle Uebersteuerung via HA-Entity)
    2. Spritmonitor direkt: tankvolume aus getconfig.json (nur Elektro,
       fuelconfiguration == 5), beim Add-on-Start gelesen
    3. statische Option battery_capacity_kwh (finaler Fallback)"""
    eid = str(opts.get("battery_capacity_entity") or "")
    if eid:
        val = to_float(ha_get_state(eid))
        if val is not None and val > 0:
            return val
        log(f"WARNING: battery_capacity_entity '{eid}' ohne nutzbaren Wert "
            f"- naechste Quelle: Spritmonitor/getconfig, dann statisch")
    cfg = opts.get("_sm_vehicle_config") or {}
    if str(cfg.get("fuelconfiguration", "")) == "5":  # 5 = Elektro
        val = to_float(str(cfg.get("tankvolume", "")))
        if val is not None and val > 0:
            return val
    return float(opts["battery_capacity_kwh"])


def ac_max_kw(opts: dict) -> float:
    """Maximale AC-Ladeleistung als Grenze AC->DC (Option ac_max_kw).

    Drehstrom-AC faehrt maximal 22 kW (Drei-Phasen-32A); alles darueber
    ist DC (Schnellader). Der Betreiber kann die Grenze ueber die
    Add-on-Option anpassen (z. B. 11, wenn nur ein 11-kW-Lader existiert).
    """
    try:
        v = float(opts.get("ac_max_kw") or 0.0)
    except (TypeError, ValueError):
        v = 0.0
    return v if v > 0 else 22.0


def classify_charge_type(max_power: float, kwh: float | None,
                         duration_minutes: float, opts: dict) -> str:
    """Ladetyp AC/DC ableiten (Prioritaet: Spitzenleistung > Schaetzung).

    Mit gemessener Spitzenleistung: > ac_max_kw = DC, sonst AC. Ohne
    Leistungsmessung (Peak 0, z. B. Spritmonitor-Import) wird die
    Durchschnittsleistung aus kWh/Dauer geschaetzt (SOC-Delta x Kapazitaet)
    und gegen dieselbe Grenze gehalten — vorher rutschten Sessions ohne
    Leistungsdaten als AC durch, obwohl sie DC-Ladungen waren.
    """
    limit = ac_max_kw(opts)
    if max_power and max_power > 0:
        return "dc" if max_power > limit else "ac"
    try:
        kwh_v = float(kwh or 0.0)
        dur_v = float(duration_minutes or 0.0)
    except (TypeError, ValueError):
        kwh_v, dur_v = 0.0, 0.0
    if kwh_v > 0 and dur_v > 0:
        est_avg_kw = kwh_v / (dur_v / 60.0)
        return "dc" if est_avg_kw > limit else "ac"
    return "ac"


def build_session(start_time: datetime, end_time: datetime, start_soc, end_soc,
                  start_odo, end_odo, max_power: float, avg_power: float,
                  duration_minutes: float, opts: dict) -> dict | None:
    if start_soc is None or end_soc is None:
        log(f"WARNING: Session {start_time} ohne SOC-Daten — uebersprungen")
        return None
    kwh = max(0.0, (end_soc - start_soc) / 100.0 * battery_capacity_kwh(opts))
    if kwh < opts["min_session_kwh"]:
        return None
    return {
        "start_time": start_time.isoformat(timespec="seconds"),
        "end_time": end_time.isoformat(timespec="seconds"),
        "start_soc": start_soc,
        "end_soc": end_soc,
        "start_odometer": start_odo if start_odo is not None else 0.0,
        "end_odometer": end_odo if end_odo is not None else 0.0,
        "max_power_kw": max_power,
        "avg_power_kw": avg_power,
        "duration_minutes": duration_minutes,
        "kwh": kwh,
        # Ladetyp ableiten: ueber ac_max_kw = DC (Schnellader), sonst AC;
        # ohne Leistungsmessung Abschätzung ueber kWh/Dauer
        "charge_type": classify_charge_type(max_power, kwh, duration_minutes, opts),
    }


def nearest(samples: list[tuple[datetime, float | None]], ts: datetime,
            direction: str = "before", max_age_minutes: int = 240):
    """Naeherster Samples-Wert vor (oder nach) ts, innerhalb max_age."""
    best = None
    best_age = None
    for sample_ts, value in samples:
        if value is None:
            continue
        delta = (ts - sample_ts).total_seconds()
        if direction == "before" and delta < 0:
            continue
        if direction == "after" and delta > 0:
            continue
        age = abs(delta)
        if age > max_age_minutes * 60:
            continue
        if best_age is None or age < best_age:
            best, best_age = value, age
    return best


# --------------------------------------------------------------------------
# Historischer Abgleich
# --------------------------------------------------------------------------

def _remember_session_for_gui(state: dict, session: dict) -> None:
    """Nimmt eine Backfill-Session in die GUI-Sessions-Liste auf (dedup by ID).

    Live-Sessions werden in der Hauptschleife angehaengt; Backfill-Sessions
    waren bisher fuer die Web-GUI unsichtbar — das schliesst diese Luecke.
    """
    sessions = state.setdefault("sessions", [])
    if not any(s.get("id") == session.get("id") for s in sessions):
        sessions.append(session)


# --------------------------------------------------------------------------
# Push-Archiv in die Web-GUI (Auftrag 27.12.): die GUI persistiert die
# Sessions in SQLite (eigenes Volume) — so ueberleben sie auch eine
# Add-on-Deinstallation. Der Connector pusht jede erkannte/aktualisierte
# Session;periodischer Abgleich faengt Statusaenderungen (uploaded) auf.
# --------------------------------------------------------------------------

PUSH_INTERVAL = 300  # s


def _push_enqueue(state: dict, session: dict) -> None:
    q = state.setdefault("push_queue", [])
    sid = str(session.get("id") or "")
    q[:] = [s for s in q if str(s.get("id") or "") != sid]
    q.append(dict(session))


def _push_enqueue_all(state: dict) -> None:
    state["push_queue"] = [dict(s) for s in state.get("sessions", [])]


def _push_flush(opts: dict, state: dict) -> bool:
    """Leert die Push-Queue gegen /api/ingest/sessions der Web-GUI; bei
    Fehler bleibt die Queue stehen (Retry im naechsten Zyklus)."""
    url = str(opts.get("gui_push_url") or "").strip().rstrip("/")
    tok = str(opts.get("gui_push_token") or "").strip()
    q = state.get("push_queue") or []
    if not url or not tok or not q:
        return False
    try:
        req = urllib.request.Request(
            url + "/api/ingest/sessions",
            data=json.dumps({"sessions": q[:500]},
                            ensure_ascii=False).encode("utf-8"),
            method="POST")
        req.add_header("Content-Type", "application/json")
        req.add_header("X-Ingest-Token", tok)
        req.add_header("User-Agent", "Spritmonitor-Connector HA Add-on")
        with urllib.request.urlopen(req, timeout=10) as resp:
            resp.read()
    except (urllib.error.URLError, OSError, ValueError) as err:
        log(f"WARNING: GUI-Push fehlgeschlagen ({len(q)} Session(s) in Queue): {err}")
        return False
    state["push_queue"] = []
    log(f"GUI-Push: {min(len(q), 500)} Session(s) im Archiv der Web-GUI")
    return True


def _ha_day_charge_windows(opts: dict, day, tz: ZoneInfo) -> list[tuple[datetime, float]]:
    """Lade-Fenster (Start, Laenge in Minuten) aus der HA-Historie fuer
    einen Kalendertag. Beim Import wird HA bevorzugt (Auftrag 27.12.),
    damit statt des 18:00-Platzhalters echte Zeiten stehen. Leere Liste,
    wenn kein Token/keine Daten — die HA-Historie reicht nur ~10 Tage
    zurueck, aeltere Tage bleiben beim Platzhalter (im GUI korrigierbar).
    """
    eid = str(opts.get("charging_power_entity") or "")
    if not eid or not SUPERVISOR_TOKEN:
        return []
    start = datetime.combine(day, datetime.min.time(), tzinfo=tz)
    end = start + timedelta(days=1)
    try:
        series = ha_history([eid], start, end)
        power = series.get(eid, [])
    except (RuntimeError, urllib.error.URLError, OSError, json.JSONDecodeError) as err:
        log(f"WARNING: HA-Historie fuer {day} nicht verfuegbar: {err}")
        return []
    thr = float(opts.get("start_power_kw", 1.5) or 1.5)
    gap_limit = timedelta(minutes=max(float(opts.get("end_grace_minutes", 10) or 10) * 3, 30))
    wins: list[tuple[datetime, float]] = []
    cur_start = last_hi = None
    for ts, p in power:
        if p is None or p < thr:
            continue
        if cur_start is None:
            cur_start = last_hi = ts
        elif ts - last_hi > gap_limit:
            wins.append((cur_start.astimezone(tz), max(1.0, (last_hi - cur_start).total_seconds() / 60.0)))
            cur_start = last_hi = ts
        else:
            last_hi = ts
    if cur_start is not None:
        wins.append((cur_start.astimezone(tz), max(1.0, (last_hi - cur_start).total_seconds() / 60.0)))
    return wins


def _soc_day_series(opts: dict, day, tz: ZoneInfo) -> list[tuple[datetime, float]]:
    """SOC-Samples eines Kalendertags aus der Recorder-Historie
    ('unavailable'/None verworfen). Leer, wenn keine Entity/kein Token."""
    eid = str(opts.get("soc_entity") or "")
    if not eid or not SUPERVISOR_TOKEN:
        return []
    start = datetime.combine(day, datetime.min.time(), tzinfo=tz)
    try:
        series = ha_history([eid], start, start + timedelta(days=1))
    except (RuntimeError, urllib.error.URLError, OSError, json.JSONDecodeError, ValueError):
        return []
    return [(ts, v) for ts, v in series.get(eid, []) if v is not None]


def socs_at_charge_window(socs: list, w_start: datetime,
                          w_end: datetime) -> tuple[float | None, float | None]:
    """Start-/End-SOC zu einem Lade-Fenster (Auftrag 27.12.: SOC aus der
    HA-Historie statt Schaetzung).

    Start = der tiefste Wert rund um den Fensteranfang (das Tal beim
    Einstecken — also der Wert VOR dem SOC-Anstieg); Ende = der hoechste
    Wert im Fenster. Samples ausserhalb der HA-Historie fehlen einfach;
    der Aufrufer behaelt dann den alten Wert/die Schaetzung bei."""
    lo = w_start - timedelta(minutes=45)
    hi = w_start + timedelta(minutes=10)
    start = None
    for ts, v in socs:
        if lo <= ts <= hi and (start is None or v < start):
            start = v
    end = None
    for ts, v in socs:
        if w_start - timedelta(minutes=5) <= ts <= w_end + timedelta(minutes=10) \
                and (end is None or v > end):
            end = v
    return (round(start, 1) if start is not None else None,
            round(end, 1) if end is not None else None)


def _ha_day_stats_series(opts: dict, day, tz: ZoneInfo) -> list[tuple[datetime, float]]:
    """Stuendlich gemittelte SOC-Werte (Long-Term-Statistics) fuer einen
    Kalendertag — Fallback fuer Tage ohne State-Historie (aelter als der
    Recorder-Purge; Auftrag 27.12.). Leer bei Fehlern (WS nicht erreichbar).
    """
    eid = str(opts.get("soc_entity") or "")
    if not eid:
        return []
    start = datetime.combine(day, datetime.min.time(), tzinfo=tz)
    res = ha_ws_call(opts, {
        "type": "recorder/statistics_during_period",
        "start_time": start.isoformat(),
        "end_time": (start + timedelta(days=1)).isoformat(),
        "statistic_ids": [eid],
        "period": "hour",
        "types": ["mean"],
    })
    series: list[tuple[datetime, float]] = []
    if isinstance(res, list):
        for entry in res:
            if str(entry.get("statistic_id", "")) != eid:
                continue
            for st in entry.get("statistics") or []:
                v = to_float(st.get("mean"))
                if v is None:
                    continue
                try:
                    ts = datetime.fromisoformat(str(st.get("start", "")))
                except ValueError:
                    continue
                if ts.tzinfo is None:
                    ts = ts.replace(tzinfo=timezone.utc)
                series.append((ts.astimezone(tz), v))
    series.sort(key=lambda item: item[0])
    return series


def _stats_rise_windows(series: list, min_rise: float = 3.0,
                        max_gap: int = 1) -> list[tuple[datetime, datetime]]:
    """Ladefenster aus stuendlichen SOC-Anstiegen: Start = Stunde vor dem
    Anstieg, Ende = letzte steigende Stunde; kleine Dips (bis max_gap
    Stunden) bleiben im Fenster. Rueckgabe: Liste (start, ende)."""
    wins: list[tuple[datetime, datetime]] = []
    cur: list | None = None
    for i in range(1, len(series)):
        prev_ts, prev_v = series[i - 1]
        ts, v = series[i]
        if v - prev_v >= min_rise:
            if cur is None:
                cur = [prev_ts, ts, 0]
            else:
                cur[1] = ts
                cur[2] = 0
        elif cur is not None:
            cur[2] += 1
            if cur[2] > max_gap:
                wins.append((cur[0], cur[1]))
                cur = None
    if cur is not None:
        wins.append((cur[0], cur[1]))
    return wins


def charge_windows_any(opts: dict, day, tz: ZoneInfo) -> list[tuple[datetime, float]]:
    """Ladefenster (Start, Laenge min) eines Tages: erst die feine
    State-Historie, sonst die stuendlichen Long-Term-Statistics."""
    wins = _ha_day_charge_windows(opts, day, tz)
    if wins:
        return wins
    return [(s.astimezone(tz), max(1.0, (e - s).total_seconds() / 60.0))
            for s, e in _stats_rise_windows(_ha_day_stats_series(opts, day, tz))]


def soc_series_any(opts: dict, day, tz: ZoneInfo) -> list[tuple[datetime, float]]:
    """SOC-Samples eines Tages: States bevorzugt, sonst Statistics."""
    series = _soc_day_series(opts, day, tz)
    if series:
        return series
    return _ha_day_stats_series(opts, day, tz)


def _recalc_end_time(s: dict) -> None:
    """Endzeit = Startzeit + Dauer nachziehen (26.12.18). Die Endzeit ist
    ein abgeleiteter Wert (es gibt kein eigenstaendiges Endzeit-Feld);
    nach einer Korrektur von Start oder Dauer muss sie mitziehen, sonst
    bleibt sie veraltet stehen."""
    try:
        st = datetime.fromisoformat(str(s.get("start_time", "")))
    except (ValueError, TypeError):
        return
    dur = to_float(s.get("duration_minutes")) or 0.0
    if dur > 0:
        s["end_time"] = (st + timedelta(minutes=dur)).isoformat(timespec="seconds")


def _fix_end_time_consistency(state: dict) -> int:
    """Einmalige Bereinigung (26.12.18): veraltete Endzeiten nachziehen
    und irrefuehrende end_time_from_ha-Markierungen zuruecksetzen. Die
    Endzeit ist abgeleitet (Start + Dauer); ist Start- oder Dauer manuell
    korrigiert worden, ist sie berechnet und darf nicht mehr als
    'aus der HA-Historie' markiert sein. Gibt die Anzahl geaenderter
    Sessions zurueck."""
    n = 0
    for s in state.get("sessions", []):
        changed = False
        old_end = s.get("end_time")
        _recalc_end_time(s)
        if s.get("end_time") != old_end:
            changed = True
        if (s.get("start_time_manual") or s.get("duration_manual")) \
                and s.get("end_time_from_ha"):
            s["end_time_from_ha"] = False
            changed = True
        if changed:
            n += 1
    return n


def _rewrite_session_start(state: dict, s: dict, new_dt: datetime,
                           new_soc=None) -> None:
    """Setzt die Startzeit einer Session um und schreibt den Upload-Key
    mit (keine Doppel-Uploads zu Spritmonitor); die Endzeit folgt der
    Dauer. Ist new_soc gesetzt und die Session hat noch keinen start_soc,
    wird der echte SOC uebernommen — beide Keys beruecksichtigen ihn.
    Die clientid bleibt bewusst unveraendert."""
    old_ts = str(s.get("start_time", ""))
    old_key = session_key(old_ts, s.get("start_soc"))
    if new_soc is not None and s.get("start_soc") is None:
        s["start_soc"] = new_soc
        s["soc_from_ha"] = True
    new_iso = new_dt.isoformat(timespec="seconds")
    new_key = session_key(new_iso, s.get("start_soc"))
    if old_key != new_key:
        up = state.get("uploaded", [])
        if old_key in up:
            up = [new_key if k == old_key else k for k in up]
            if new_key not in up:
                up.append(new_key)
            state["uploaded"] = up
    s["start_time"] = new_iso
    dur = to_float(s.get("duration_minutes")) or 0.0
    if dur > 0:
        s["end_time"] = (new_dt + timedelta(minutes=dur)).isoformat(timespec="seconds")


def sync_ha_times(opts: dict, state: dict, tz: ZoneInfo) -> int:
    """Zieht echte Startzeiten aus der HA-Historie fuer vorhandene
    Sessions mit 18:00-Platzhalter nach (HA bevorzugt, Auftrag 27.12.).
    Manuell gesetzte Zeiten (start_time_manual) bleiben unangetastet;
    der Umfang ist durch die HA-Historie begrenzt (purge_keep_days).
    Gibt die Anzahl nachgezogener Sessions zurueck."""
    n = 0
    for s in state.get("sessions", []):
        st = str(s.get("start_time", ""))
        if not st:
            continue
        # Offset-Normalisierung: aeltere HA-Historie-Pfade schrieben UTC-
        # Stempel (+00:00) — das Edit-Formular zeigte deshalb die UTC-
        # Uhrzeit statt der lokalen (gleicher Moment, anderes Label).
        # Umrechnen, ohne den Moment zu veraendern.
        try:
            dt = datetime.fromisoformat(st)
        except (ValueError, TypeError):
            dt = None
        if dt is not None and dt.tzinfo is not None \
                and dt.utcoffset() != dt.astimezone(tz).utcoffset():
            _rewrite_session_start(state, s, dt.astimezone(tz))
            et = str(s.get("end_time", ""))
            try:
                edt = datetime.fromisoformat(et)
            except (ValueError, TypeError):
                edt = None
            if edt is not None and edt.tzinfo is not None \
                    and edt.utcoffset() != edt.astimezone(tz).utcoffset():
                s["end_time"] = edt.astimezone(tz).isoformat(timespec="seconds")
            s["start_time_synced"] = True
            n += 1
            log(f"Zeiten-Sync: {st[:19]} (UTC) -> {s['start_time']} (lokal)")
            continue
        if s.get("start_time_manual") or len(st) < 19 or st[11:19] != "18:00:00":
            continue
        try:
            day = datetime.fromisoformat(st).date()
        except (ValueError, TypeError):
            continue
        wins = charge_windows_any(opts, day, tz)
        if not wins:
            continue
        dur = to_float(s.get("duration_minutes")) or 0.0
        if dur > 0 and len(wins) > 1:
            wins.sort(key=lambda w: abs(w[1] - dur))
        w_start, w_dur = wins[0]
        # Echter SOC im selben Zug (Auftrag 27.12.): Platzhalter-Sessions
        # haben i. d. R. keinen SOC; der Key-Remap beruecksichtigt den
        # neuen SOC (keine Doppel-Uploads zu Spritmonitor)
        socs = soc_series_any(opts, day, tz)
        ss, se = socs_at_charge_window(socs, w_start, w_start + timedelta(minutes=w_dur))
        if se is not None and s.get("end_soc") is None:
            s["end_soc"] = se
        _rewrite_session_start(state, s, w_start, new_soc=ss)
        s["start_time_synced"] = True
        s["end_time_from_ha"] = True
        n += 1
        log(f"Zeiten-Sync: {st[:10]} -> {s['start_time']} (HA-Historie"
            + (f", SOC {s.get('start_soc')}->{s.get('end_soc')}" if s.get("soc_from_ha") else "")
            + ")")
    if n:
        save_state(state)
    return n


def sync_soc_from_ha(opts: dict, state: dict, tz: ZoneInfo) -> int:
    """Start-/End-SOC vorhandener Sessions aus der HA-Historie nachziehen
    (26.12.18; Prioritaet HA > manuell > SM). Beruecksichtigt nur Sessions,
    denen der Start-SOC fehlt oder deren SOC noch von Spritmonitor
    stammt (sm_src.soc) — bestehende HA-/manuelle SOC-Werte bleiben
    unangetastet. Der Upload-Key wird mitgeschrieben, damit hochgeladene
    Sessions nach der SOC-Nachtragung nicht erneut zu Spritmonitor gehen.
    Gibt die Anzahl geaenderter Sessions zurueck."""
    n = 0
    for s in state.get("sessions", []):
        if s.get("soc_manual") or s.get("soc_from_ha"):
            continue  # manuell gesetzt oder bereits HA-SOC — ueberspringen
        sm_src = s.get("sm_src") or {}
        if s.get("start_soc") is not None and not sm_src.get("soc"):
            continue  # echter SOC vorhanden, keine SM-SOC-Quelle — ok
        try:
            st_dt = datetime.fromisoformat(str(s.get("start_time", "")))
            et_dt = datetime.fromisoformat(str(s.get("end_time", "")))
        except (ValueError, TypeError):
            continue
        try:
            socs = soc_series_any(opts, st_dt.date(), tz)
        except Exception as err:  # Best-Effort: ein Fehler soll den Start nicht killen
            log(f"SOC-Sync: HA-Abfrage fuer {str(s.get('start_time'))[:10]} "
                f"fehlgeschlagen ({err}) — Werte bleiben wie sie sind")
            continue
        ss, se = socs_at_charge_window(socs, st_dt, et_dt)
        if ss is None and se is None:
            continue
        old_key = session_key(str(s.get("start_time", "")), s.get("start_soc"))
        changed = False
        if ss is not None and s.get("start_soc") is None:
            s["start_soc"] = ss
            changed = True
        if se is not None and sm_src.get("soc"):
            s["end_soc"] = se
            sm_src.pop("soc", None)
            changed = True
        if not changed:
            continue
        s["soc_from_ha"] = True
        new_key = session_key(str(s.get("start_time", "")), s.get("start_soc"))
        if old_key != new_key:
            up = state.get("uploaded", [])
            if old_key in up:
                up = [new_key if k == old_key else k for k in up]
                if new_key not in up:
                    up.append(new_key)
                state["uploaded"] = up
        n += 1
        log(f"SOC-Sync: {str(s.get('start_time'))[:10]} -> "
            f"{s.get('start_soc')}->{s.get('end_soc')} (HA-Historie)")
    return n


def _import_ha_csv(state: dict, csv_text: str, opts: dict, tz: ZoneInfo) -> dict:
    """Einmaliger Historien-Import (Auftrag 27.12.): liest einen
    HA-Export-CSV (Spalten entity_id,state,last_changed; Stempel UTC)
    und zieht fuer 18:00-Platzhalter-Sessions echte Start-/Endzeiten
    aus den SOC-Anstiegen (HA > manuell > SM). Manuell gesetzte Zeiten
    bleiben unangetastet; Sessions ohne HA-Fenster bleiben
    Platzhalter. Dauer und Endzeit folgen dem HA-Fenster (die SM-
    Dauer der Platzhalter ist unzuverlaessig)."""
    import csv as _csvmod
    import io as _io

    series: list[tuple[datetime, float]] = []
    try:
        for r in _csvmod.DictReader(_io.StringIO(csv_text)):
            val = to_float(str(r.get("state", "")))
            if val is None:
                continue
            try:
                dt = datetime.fromisoformat(
                    str(r.get("last_changed", "")).replace("Z", "+00:00"))
            except (ValueError, TypeError):
                continue
            series.append((dt.astimezone(tz), val))
    except (_csvmod.Error, UnicodeError) as e:
        return {"status": "error", "message": f"CSV nicht lesbar: {e}"}
    if not series:
        return {"status": "error", "message": "CSV enthaelt keine verwertbaren SOC-Werte"}
    series.sort(key=lambda x: x[0])
    wins = _stats_rise_windows(series)

    fixed: list[dict] = []
    skipped: list[str] = []
    for s in state.get("sessions", []):
        st = str(s.get("start_time", ""))
        if len(st) < 19 or st[11:19] != "18:00:00" \
                or s.get("start_time_manual") or s.get("start_time_synced"):
            continue
        try:
            day = datetime.fromisoformat(st).date()
        except (ValueError, TypeError):
            continue
        day_wins = [w for w in wins if w[0].date() == day]
        if not day_wins:
            skipped.append(st[:10])
            continue
        # Fenster bevorzugt, das die 18:00-Platzhalterzeit enthaelt,
        # sonst das naechste daran liegende
        ph = datetime.fromisoformat(st)
        day_wins.sort(key=lambda w: (not (w[0] <= ph <= w[1]),
                                     abs((w[0] - ph).total_seconds())))
        w_start, w_end = day_wins[0]
        dur_min = max(1.0, (w_end - w_start).total_seconds() / 60.0)
        ss = nearest(series, w_start, "before")
        if ss is None:
            ss = nearest(series, w_start, "after")
        if ss is not None:
            ss = round(ss, 1)
        se = nearest(series, w_end, "after")
        if se is None:
            se = nearest(series, w_end, "before")
        _rewrite_session_start(state, s, w_start, new_soc=ss)
        s["end_time"] = w_end.isoformat(timespec="seconds")
        s["duration_minutes"] = round(dur_min, 1)
        if se is not None:
            s["end_soc"] = round(se, 1)
            s["soc_from_ha"] = True
        s["start_time_synced"] = True
        s["end_time_from_ha"] = True
        s["dur_from_ha"] = True
        fixed.append({"id": s.get("id"), "date": st[:10],
                      "start": s["start_time"], "end": s["end_time"],
                      "dur": s["duration_minutes"],
                      "soc": f"{s.get('start_soc')}->{s.get('end_soc')}"})
    if fixed:
        save_state(state)
    log(f"Historien-Import (CSV): {len(fixed)} Session(s) korrigiert, "
        + f"{len(skipped)} ohne HA-Fenster" + (f" ({', '.join(skipped)})" if skipped else ""))
    return {"status": "ok", "fixed": fixed, "skipped_no_ha_window": skipped}


def import_sm_fuelings(opts: dict, state: dict, sm: SpritmonitorClient, tz: ZoneInfo) -> None:
    """Importiert Ladeeinträge von Spritmonitor in die GUI-Sessions-Liste.

    Liest /vehicle/{id}/fuelings.json (List-Endpoint, API 1.4.1) und
    nimmt Einträge mit fuelsortid 19 (Strom) auf. Die HA-History reicht
    nur ~10 Tage zurück; ältere Ladevorgänge (z. B. 12.10.–20.12.) lassen
    sich nur über die Spritmonitor-Liste rekonstruieren. Einträge, die
    bereits existieren (uploaded oder pending), werden übersprungen.
    """
    if not sm:
        log("WARNING: import_sm_fuelings ohne Spritmonitor-Client — uebersprungen")
        return
    vid = opts.get("_sm_vehicle")
    tank_id = opts.get("_sm_tank", 0)
    if not vid:
        log("WARNING: import_sm_fuelings ohne Fahrzeug-Konfiguration — uebersprungen")
        return

    log("Import: hole Ladeeinträge von Spritmonitor ...")
    try:
        entries = sm.list_fuelings(vid, tank_id)
    except (RuntimeError, urllib.error.URLError, OSError, json.JSONDecodeError) as err:
        log(f"WARNING: Import fehlgeschlagen: {err}")
        return

    existing_ids = {str(s.get("sm_id")) for s in state.get("sessions", []) if s.get("sm_id")}

    # Bereinigung: vorhandene Duplikate entfernen (gleicher Tag + gleiche
    # kWh, z. B. GUI-Session und importierter Eintrag). Der erste Eintrag
    # bleibt erhalten — so werden doppelte Daten aus frueheren Importen
    # (die nur per sm_id deduplizierten) automatisch bereinigt.
    sessions = state.get("sessions", [])
    seen_day_kwh: set = set()
    cleaned: list = []
    removed = 0
    for s in sessions:
        st = str(s.get("start_time", ""))
        day_kwh = (st[:10], round(to_float(s.get("kwh")) or 0.0, 2))
        if day_kwh[1] <= 0:
            # Sessions ohne kWh sind keine echten Ladevorgaenge (z. B.
            # Platzhalter-/Anmelde-Eintrag auf Spritmonitor)
            removed += 1
            log(f"Bereinigung: Session ohne kWh entfernt — {st[:10]}")
            continue
        if day_kwh in seen_day_kwh:
            removed += 1
            log(f"Bereinigung: Duplikat entfernt — {st[:10]}, "
                f"{day_kwh[1]:.2f} kWh")
            continue
        seen_day_kwh.add(day_kwh)
        cleaned.append(s)
    if removed:
        state["sessions"] = cleaned

    imported = 0
    updated = 0
    for e in entries:
        try:
            if int(e.get("fuelsortid", 0)) != 19:
                continue  # nur Strom
            sm_id = str(e.get("id", ""))
            if not sm_id:
                continue
            # List-API liefert den bezugten Betrag als "cost" (API 1.4.1
            # Schema); "price" nur Fallback fuer Abweichungen
            cost = to_float(e.get("cost")) or to_float(e.get("price")) or 0.0
            # Ladetyp: bevorzugt charge_info der API; wenn sie fehlt (z. B.
            # manuell angelegte Eintraege), aus der Leistung ableiten:
            # ueber ac_max_kw = DC, sonst AC. Ohne Leistungsangabe
            # Durchschnittsleistung aus Menge/Dauer schaetzen (26.12.17:
            # vorher rutschten DC-Ladungen ohne Leistungsdaten als AC durch)
            charge_info = str(e.get("charge_info", "") or "").lower()
            power = to_float(e.get("charging_power")) or 0.0
            if "dc" in charge_info:
                charge_type = "dc"
            elif "ac" in charge_info:
                charge_type = "ac"
            else:
                charge_type = classify_charge_type(
                    power, to_float(e.get("quantity")),
                    to_float(e.get("charging_duration")) or 0.0, opts)
            try:
                day = datetime.strptime(str(e.get("date", "")), "%d.%m.%Y").date()
            except ValueError:
                log(f"WARNING: Importeintrag {sm_id} ohne gueltiges Datum — uebersprungen")
                continue
            qty = to_float(e.get("quantity")) or 0.0
            day_kwh = (day.isoformat(), round(qty, 2))
            # Vorhandene Session finden: erst per sm_id, sonst per Tag + kWh
            # (erfasst GUI-/Live-Sessions, die noch keine sm_id haben)
            existing = next((s for s in state.get("sessions", [])
                             if str(s.get("sm_id") or "") == sm_id), None)
            if existing is None and qty > 0:
                existing = next((s for s in state.get("sessions", [])
                                 if not s.get("sm_id")
                                 and str(s.get("start_time", ""))[:10] == day.isoformat()
                                 and round(to_float(s.get("kwh")) or 0.0, 2) == day_kwh[1]),
                                None)
            if existing is not None:
                if not existing.get("sm_id"):
                    existing["sm_id"] = sm_id
                seen_day_kwh.add(day_kwh)
                changed = False
                if cost and not (existing.get("total_cost") or 0):
                    existing["total_cost"] = round(cost, 2)
                    existing.setdefault("sm_src", {})["cost"] = True
                    changed = True
                # Ladedauer/Leistung/End-SOC aus der API nachziehen
                # (aeltere Importe hatten pauschal 30 min) — manuell
                # gesetzte Dauer bleibt erhalten (duration_manual)
                dur = to_float(e.get("charging_duration")) or 0.0
                # Fallback, falls die API keine Dauer liefert: 1 h,
                # damit der Ladedauer-/Scatter-Chart nicht leer bleibt
                if dur <= 0:
                    dur = 60
                st_ts = existing.get("start_time", "")
                # Prioritaet HA > manuell > SM: HA-abgeleitete Dauer wird
                # nicht durch den SM-Wert ueberschrieben
                if not existing.get("duration_manual") \
                        and not existing.get("dur_from_ha"):
                    try:
                        start_dt = datetime.fromisoformat(st_ts)
                        existing["end_time"] = (
                            start_dt + timedelta(minutes=int(dur))
                        ).isoformat(timespec="seconds")
                        existing["duration_minutes"] = int(dur)
                        existing.setdefault("sm_src", {})["dur"] = True
                        changed = True
                    except (ValueError, TypeError):
                        pass
                if power > 0 and not (existing.get("avg_power_kw") or 0):
                    existing["avg_power_kw"] = round(power, 2)
                    existing["max_power_kw"] = round(power, 2)
                    existing.setdefault("sm_src", {})["power"] = True
                    changed = True
                percent = to_float(e.get("percent"))
                if percent is not None and existing.get("end_soc") is None:
                    existing["end_soc"] = round(percent)
                    existing.setdefault("sm_src", {})["soc"] = True
                    changed = True
                # HA-abgeleiteter Typ (power_from_ha) bleibt vor SM-Wert
                if existing.get("charge_type") != charge_type \
                        and not existing.get("charge_type_manual") \
                        and not existing.get("power_from_ha"):
                    existing["charge_type"] = charge_type
                    # Herkunft markieren (28.12.): ohne sm_src.type zeigte
                    # die GUI am Badge keinen Gruen-Punkt
                    existing.setdefault("sm_src", {})["type"] = True
                    changed = True
                if changed:
                    updated += 1
                    log(f"Import: Werte fuer Eintrag {sm_id} "
                        f"nachgetragen")
                continue
            odo = to_float(e.get("odometer")) or 0.0
            note = str(e.get("note", "") or "")
            # Eintraege ohne Energiemenge (0 kWh) sind Platzhalter wie
            # z. B. ein Anmelde-Eintrag — keine echten Ladevorgaenge
            if qty <= 0:
                log(f"Import: Eintrag {sm_id} vom {day.strftime('%d.%m.%Y')} "
                    f"uebersprungen (0 kWh, kein echter Ladevorgang)")
                continue
            # Dedup gegen vorhandene Sessions (Tag + kWh): erfasst auch
            # GUI-Sessions ohne sm_id (zuvor nur sm_id/Session-Key geprueft)
            if day_kwh in seen_day_kwh:
                log(f"Import: {day.strftime('%d.%m.%Y')} {qty:.2f} kWh "
                    f"uebersprungen (bereits vorhanden)")
                continue
            seen_day_kwh.add(day_kwh)
            # Ladedauer aus der API uebernehmen (Feld charging_duration,
            # Minuten); 30 min nur als Fallback, wenn die API nichts liefert
            dur = to_float(e.get("charging_duration")) or 0.0
            # HA bevorzugt (Auftrag 27.12.): gab es am Tag einen echten
            # Ladevorgang in der HA-Historie, wird die echte Startzeit
            # genommen; sonst der 18:00-Platzhalter. Bei mehreren
            # Ladungen am Tag waehlt die zeitlich beste (a.d. Dauer).
            ha_starts = charge_windows_any(opts, day, tz)
            if ha_starts:
                if dur > 0 and len(ha_starts) > 1:
                    ha_starts.sort(key=lambda w: abs(w[1] - dur))
                start_ts = ha_starts[0][0]
                log(f"Import: echte HA-Startzeit fuer "
                    f"{day.strftime('%d.%m.%Y')} uebernommen "
                    f"({start_ts.strftime('%H:%M')})")
            else:
                start_ts = datetime.combine(day, datetime.min.time().replace(hour=18), tzinfo=tz)
            duration = int(dur) if dur > 0 else 30
            end_ts = start_ts + timedelta(minutes=duration)
            power = to_float(e.get("charging_power")) or 0.0
            percent = to_float(e.get("percent"))
            # Prioritaet HA > manuell > SM (Auftrag 27.12.): eine
            # ueberlappende vorhandene Session (z. B. HA-rekonstruiert mit
            # abweichender kWh) wird NICHT dupliziert — sonst wuerde der
            # GUI-Dedupe die HA-Session opfern (uploaded > pending).
            # Stattdessen nur fehlende Felder aus SM nachtragen.
            existing_ov = _find_overlapping(
                state.get("sessions", []),
                {"start_time": start_ts.isoformat(timespec="seconds"),
                 "end_time": end_ts.isoformat(timespec="seconds")})
            if existing_ov is not None:
                if not existing_ov.get("sm_id"):
                    existing_ov["sm_id"] = sm_id
                changed = False
                if cost and not (existing_ov.get("total_cost") or 0):
                    existing_ov["total_cost"] = round(cost, 2)
                    existing_ov.setdefault("sm_src", {})["cost"] = True
                    changed = True
                if percent is not None and existing_ov.get("end_soc") is None:
                    existing_ov["end_soc"] = round(percent)
                    existing_ov.setdefault("sm_src", {})["soc"] = True
                    changed = True
                if odo and not (existing_ov.get("end_odometer") or 0):
                    existing_ov["end_odometer"] = odo
                    if not existing_ov.get("start_odometer"):
                        existing_ov["start_odometer"] = odo
                    existing_ov.setdefault("sm_src", {})["odo"] = True
                    changed = True
                if changed:
                    updated += 1
                    log(f"Import: Eintrag {sm_id} hat fehlende Werte zu "
                        f"ueberlappender Session nachgetragen "
                        f"(HA-Werte bleiben erhalten)")
                else:
                    log(f"Import: Eintrag {sm_id} vom "
                        f"{day.strftime('%d.%m.%Y')} uebersprungen "
                        f"(HA-Session ueberlappend, nichts zu ergaenzen)")
                seen_day_kwh.add(day_kwh)
                continue
            # Echter SOC aus der HA-Historie (Auftrag 27.12.): Start =
            # Talwert vor dem Anstieg, Ende = Maximum im Fenster; die
            # SM-Prozentzahl bleibt Fallback fuer den End-SOC
            start_soc_val = None
            end_soc_val = round(percent) if percent is not None else None
            soc_from_ha = False
            if ha_starts:
                w0 = ha_starts[0]
                ss, se = socs_at_charge_window(
                    soc_series_any(opts, day, tz),
                    w0[0], w0[0] + timedelta(minutes=w0[1]))
                if ss is not None:
                    start_soc_val = ss
                    soc_from_ha = True
                if se is not None and end_soc_val is None:
                    end_soc_val = se
            key = session_key(start_ts.isoformat(timespec="seconds"), start_soc_val)
            session = {
                "id": session_clientid(key)[:12],
                "start_time": start_ts.isoformat(timespec="seconds"),
                "end_time": end_ts.isoformat(timespec="seconds"),
                "start_soc": start_soc_val,
                "end_soc": end_soc_val,
                "soc_from_ha": soc_from_ha,
                "start_odometer": odo,
                "end_odometer": odo,
                "max_power_kw": round(power, 2),
                "avg_power_kw": round(power, 2),
                "duration_minutes": duration,
                "kwh": round(qty, 2),
                # kein "measured": der Wert stammt aus der SM-Liste (gruen),
                # nicht aus der HA-Messung (cyan) — Prioritaet HA > SM
                "charge_type": charge_type,
                "total_cost": round(cost, 2),
                "note": note,
                "sm_id": sm_id,
                # Herkunft-Markierung fuer die GUI (gruen = Spritmonitor)
                "sm_src": {"kwh": True, "cost": bool(cost), "odo": bool(odo),
                           "dur": True, "soc": percent is not None, "type": True,
                           "power": True, "station": True},
                "status": "uploaded",
                "clientid": session_clientid(key),
            }
            state.setdefault("sessions", []).append(session)
            if ha_starts:
                # Echte HA-Startzeit uebernommen -> Provenienz markieren
                # (GUI-Punkt bei der Startzeit, Auftrag 28.12.); der
                # 18:00-Platzhalter bleibt unmarkiert bis zum Zeiten-Sync
                session["start_time_synced"] = True
            imported += 1
            log(f"Import: Ladeeintrag {sm_id} vom {day.strftime('%d.%m.%Y')} "
                f"uebernommen ({qty:.2f} kWh, {cost:.2f} EUR)")
        except (ValueError, TypeError, KeyError) as err:
            log(f"WARNING: Importeintrag uebersprungen (unlesbar): {err}")
    # Zeiten-Sync: vorhandene 18:00-Platzhalter auf echte HA-Zeiten
    synced = sync_ha_times(opts, state, tz)
    if synced:
        log(f"Import: {synced} Session(s) auf echte HA-Zeiten nachgezogen")
    # Dedup nach dem Sync — gleicher Grund wie im Backfill
    dupes = _dedupe_sessions(state)
    if dupes:
        log(f"Import: {dupes} zeitliche Duplikate nach dem Sync bereinigt")
    save_state(state)
    _push_enqueue_all(state)
    _push_flush(opts, state)
    log(f"Import abgeschlossen: {imported} neue(r) Ladeeintrag/traege uebernommen, "
        f"{updated} Kosten nachgetragen, {removed} Duplikate bereinigt.")


def run_history_backfill(opts: dict, state: dict, sm: SpritmonitorClient, tz: ZoneInfo) -> None:
    start = parse_user_dt(opts["history_start"], tz)
    end = parse_user_dt(opts["history_end"], tz)
    if not start or not end:
        log("WARNING: history_start/history_end ungueltig — Backfill uebersprungen")
        return
    if end <= start:
        log("WARNING: history_end liegt nicht nach history_start — Backfill uebersprungen")
        return

    log(f"Backfill: analysiere History von {start} bis {end} ...")
    power_eid, soc_eid, odo_eid = opts["charging_power_entity"], opts["soc_entity"], opts["odometer_entity"]
    energy_eid = str(opts.get("energy_entity") or "")
    eids = [power_eid, soc_eid, odo_eid] + ([energy_eid] if energy_eid else [])
    series = ha_history(eids, start, end)
    power = series.get(power_eid, [])
    soc_samples = series.get(soc_eid, [])
    odo_samples = series.get(odo_eid, [])
    energy_samples = series.get(energy_eid, []) if energy_eid else []
    if not power:
        log("WARNING: keine Ladeleistungs-Daten im gewuenschten Zeitraum")
        return

    # Sessions aus zusammenhaengenden Hochleistungs-Fenstern rekonstruieren.
    # Luecken bis zum 3-fold der Gracezeit gelten als Pausen derselben Session.
    gap_limit = timedelta(minutes=max(opts["end_grace_minutes"] * 3, 30))
    sessions: list[dict] = []
    cur = None
    for ts, p in power:
        if p is None or p < opts["start_power_kw"]:
            continue
        if cur is None:
            cur = {"start_ts": ts, "last_high_ts": ts, "max_p": p, "sum_ws": 0.0}
        elif ts - cur["last_high_ts"] > gap_limit:
            sessions.append(cur)
            cur = {"start_ts": ts, "last_high_ts": ts, "max_p": p, "sum_ws": 0.0}
        else:
            dt = (ts - cur["last_high_ts"]).total_seconds()
            cur["sum_ws"] += p * dt
            cur["last_high_ts"] = ts
            cur["max_p"] = max(cur["max_p"], p)
    if cur:
        sessions.append(cur)

    uploaded = set(state.get("uploaded", []))
    local_keys = {session_key(s.get("start_time", ""), s.get("start_soc"))
                  for s in state.get("sessions", [])}
    uploaded_count = 0
    for raw in sessions:
        # HA-Historie liefert UTC-Stempel — lokal speichern, damit GUI-
        # Edit und Anzeige dieselbe Uhrzeit zeigen (Auftrag 27.12.)
        start_ts, end_ts = raw["start_ts"].astimezone(tz), raw["last_high_ts"].astimezone(tz)
        duration_min = max(1.0, (end_ts - start_ts).total_seconds() / 60.0)
        avg_power = raw["sum_ws"] / max(1.0, (end_ts - start_ts).total_seconds()) if (end_ts - start_ts).total_seconds() > 0 else raw["max_p"]
        # SOC/Odometer-Samples in beide Richtungen suchen: Der Sensor kann
        # Sekunden vor dem Session-Ende nicht mehr aktualisieren (dann findet
        # "after" nichts) oder erst nach dem Session-Start melden (dann
        # findet "before" nichts).
        # SOC bevorzugt ueber das Lade-Fenster (Tal vor dem Anstieg /
        # Maximum am Ende): Einzel-Samples koennen am Ende 79.x melden,
        # obwohl geladen bis 80% stattfand (Auftrag 27.12.). Daraus
        # berechnet sich auch die kWh-Schaetzung (SOC-Differenz).
        soc_win_start, soc_win_end = socs_at_charge_window(
            soc_samples, start_ts, end_ts)
        if soc_win_start is not None:
            start_soc = soc_win_start
        else:
            start_soc = nearest(soc_samples, start_ts, "before")
            if start_soc is None:
                start_soc = nearest(soc_samples, start_ts, "after")
        if soc_win_end is not None:
            end_soc = soc_win_end
        else:
            end_soc = nearest(soc_samples, end_ts, "after")
            if end_soc is None:
                end_soc = nearest(soc_samples, end_ts, "before")
        soc_from_ha = (soc_win_start is not None or soc_win_end is not None)
        start_odo = nearest(odo_samples, start_ts, "before")
        if start_odo is None:
            start_odo = nearest(odo_samples, start_ts, "after")
        end_odo = nearest(odo_samples, end_ts, "after")
        if end_odo is None:
            end_odo = nearest(odo_samples, end_ts, "before")

        # Gemessene Energie aus dem zaehllenden Sensor (falls vorhanden)
        measured_kwh = None
        if energy_samples:
            e_start = nearest(energy_samples, start_ts, "after")
            if e_start is None:
                e_start = nearest(energy_samples, start_ts, "before")
            e_end = nearest(energy_samples, end_ts, "before")
            if e_end is None:
                e_end = nearest(energy_samples, end_ts, "after")
            if e_start is not None and e_end is not None:
                delta = e_end - e_start
                if 0.05 <= delta < 200:
                    measured_kwh = delta

        session = build_session(start_ts, end_ts, start_soc, end_soc, start_odo, end_odo,
                                raw["max_p"], avg_power, duration_min, opts)
        if session is None:
            continue
        if measured_kwh is not None:
            session["kwh"] = round(measured_kwh, 2)
            session["measured"] = True
        else:
            session["measured"] = False
        # Herkunft-Markierung fuer die GUI: SOC/kWh aus der HA-Historie,
        # km-Stand aus dem HA-Odometer-Sensor (nicht manuell!)
        if soc_from_ha:
            session["soc_from_ha"] = True
        if start_odo is not None or end_odo is not None:
            session["odo_from_ha"] = True
        # Leistung und Dauer stammen aus dem HA-Power-Fenster
        session["power_from_ha"] = True
        session["dur_from_ha"] = True
        session["end_time_from_ha"] = True
        # Auch die Startzeit stammt aus dem HA-Fenster (28.12.: ohne Flag
        # zeigte die GUI keinen Herkunftspunkt bei der Startzeit)
        session["start_time_synced"] = True
        key = session_key(session["start_time"], session["start_soc"])
        session["clientid"] = session_clientid(key)
        session["id"] = session["clientid"][:12]  # Kurz-ID fuer GUI (wie bei Live-Sessions)
        session["status"] = "pending"  # echte Werte kommen aus der Web-GUI
        if key in uploaded or key in local_keys:
            _remember_session_for_gui(state, session)
            log(f"Backfill: {key} uebersprungen (bereits vorhanden)")
            continue
        # Zusaetzlicher Zeitueberlappungs-Check (Auftrag 27.12.): derselbe
        # Ladevorgang kann aus der History leicht abweichende Zeitstempel/
        # SOCs liefern — exakte Keys greifen dann nicht.
        if _find_overlapping(state.get("sessions", []), session) is not None:
            log(f"Backfill: Ladevorgang uebersprungen (zeitliches Duplikat "
                f"zu vorhandener Session, Start {session['start_time']})")
            continue
        if opts.get("auto_upload"):
            try:
                attrs = build_attributes(opts, datetime.fromisoformat(session["end_time"]))
                streets = str(opts.get("streets") or "").strip() or "city,autobahn,land"
                fid = sm.add_charging(opts["_sm_vehicle"], opts["_sm_tank"], session,
                                      opts["price_per_kwh"], tz, attributes=attrs, streets=streets)
                session["status"] = "uploaded"
                uploaded.add(key)
                state["uploaded"] = list(uploaded)
                uploaded_count += 1
                log(f"Backfill: Ladevorgang gespeichert (id={fid}, {session['kwh']:.2f} kWh, "
                    f"{start_ts.astimezone(tz).strftime('%d.%m.%Y %H:%M')}–"
                    f"{end_ts.astimezone(tz).strftime('%H:%M')})")
            except (RuntimeError, urllib.error.URLError, OSError, json.JSONDecodeError,
                    KeyError, ValueError) as err:
                session["status"] = "error"
                log(f"WARNING: Backfill-Upload fehlgeschlagen fuer {key}: {err}")
        _remember_session_for_gui(state, session)
        save_state(state)

    log(f"Backfill abgeschlossen: {uploaded_count} neue(r) Ladevorgang/ves hochgeladen, "
        f"{len(sessions)} Session(s) gefunden.")
    # Zeiten-Sync: vorhandene 18:00-Platzhalter auf echte HA-Zeiten
    synced = sync_ha_times(opts, state, tz)
    if synced:
        log(f"Backfill: {synced} Session(s) auf echte HA-Zeiten nachgezogen")
    # Dedup NACH dem Sync: der Ueberlappungs-Check im Lauf vergleicht noch
    # gegen 18:00-Platzhalter; erst dieser Sync macht sie zur echten
    # Ueberlappung. Ohne diesen Schritt entsteht pro Lauf ein Zwilling
    # (beobachtet 27.12. via "Letzte Ladung"). uploaded gewinnt.
    dupes = _dedupe_sessions(state)
    if dupes:
        log(f"Backfill: {dupes} zeitliche Duplikate nach dem Sync bereinigt")
    _push_enqueue_all(state)
    _push_flush(opts, state)
    save_state(state)


# --------------------------------------------------------------------------
# Live-Session-Erkennung
# --------------------------------------------------------------------------

def refine_session_from_history(opts: dict, session_dict: dict) -> None:
    """Verfeinert eine frische Live-Session mit den Recorder-Rohdaten.

    Der Live-Loop pollt nur alle poll_interval Sekunden und haengt am Ende
    eine Grace-Phase an; dadurch sind Spitze und Dauer ungenau. Die Rohdaten
    der letzten ~10 Tage sind noch vorhanden und liefern die echte Spitze
    (wichtig bei kurzen DC-Sessions) und die echte Dauer (ohne Grace).
    Laeuft direkt nach Session-Ende, bevor der Recorder purged.
    """
    try:
        start_ts = datetime.fromisoformat(session_dict["start_time"])
        end_ts = datetime.fromisoformat(session_dict["end_time"])
    except (KeyError, TypeError, ValueError):
        return
    series = ha_history([opts["charging_power_entity"]],
                        start_ts - timedelta(minutes=2),
                        end_ts + timedelta(minutes=2))
    samples = series.get(opts["charging_power_entity"], [])
    charging = [(ts, v) for ts, v in samples
                if v is not None and v >= opts["start_power_kw"]
                and start_ts - timedelta(minutes=5) <= ts <= end_ts + timedelta(minutes=5)]
    if not charging:
        log("Verfeinerung: keine Rohdaten in der Historie gefunden — Werte bleiben wie polling")
        return
    peak = max(v for _, v in charging)
    first, last = charging[0][0], charging[-1][0]
    raw_minutes = (last - first).total_seconds() / 60.0
    session_dict["max_power_kw"] = round(peak, 1)
    if raw_minutes >= 1:
        session_dict["duration_minutes"] = round(raw_minutes, 1)
        # Rohdaten sind UTC — Endzeit lokal speichern
        session_dict["end_time"] = last.astimezone(get_tz(opts["timezone"])).isoformat(timespec="seconds")
    # Durchschnittsleistung aus gemessener Energie neu berechnen, falls vorhanden
    if session_dict.get("measured") and session_dict.get("kwh") and raw_minutes > 0:
        session_dict["avg_power_kw"] = round(session_dict["kwh"] / raw_minutes * 60.0, 1)
    # Ladetyp aus der echten Spitze neu ableiten (ausser manuell gesetzt);
    # Schwelle aus ac_max_kw (26.12.17)
    if not session_dict.get("charge_type_manual"):
        session_dict["charge_type"] = classify_charge_type(
            peak, session_dict.get("kwh"),
            session_dict.get("duration_minutes") or 0.0, opts)
    log(f"Live-Session verfeinert (Rohhistorie): Peak {peak:.1f} kW, "
        f"Dauer {raw_minutes:.0f} min, Typ {session_dict['charge_type']}")


def _energy_now(opts: dict) -> float | None:
    """Aktueller Wert des zaehllenden Energiesensors (falls gesetzt)."""
    eid = str(opts.get("energy_entity") or "")
    if not eid:
        return None
    return to_float(ha_get_state(eid))


def process_live(opts: dict, state: dict) -> dict | None:
    # Lokale Zeit statt UTC: Sessions-Liste und GUI-Edit sollen dieselbe
    # Uhrzeit zeigen (Anzeige rechnet sonst doppelt um) (Auftrag 27.12.)
    tz = get_tz(opts["timezone"])
    now = datetime.now(tz)
    power = to_float(ha_get_state(opts["charging_power_entity"]))
    soc = to_float(ha_get_state(opts["soc_entity"]))
    odometer = to_float(ha_get_state(opts["odometer_entity"]))
    coupler = ha_get_state(opts["coupler_entity"])

    session = state.get("session")
    grace_seconds = opts["end_grace_minutes"] * 60

    if session is None:
        if power is not None and power >= opts["start_power_kw"]:
            session = {
                "start_time": now.isoformat(timespec="seconds"),
                "start_soc": soc,
                "start_odometer": odometer,
                "start_energy": _energy_now(opts),
                "max_power_kw": power,
                "power_sum_kw_s": power * opts["poll_interval"],
                "elapsed_s": opts["poll_interval"],
                "low_power_since": None,
            }
            log(f"Ladesession gestartet: {power:.1f} kW, SOC {soc}%")
        state["session"] = session
        return None

    if power is not None and power >= opts["start_power_kw"]:
        session["low_power_since"] = None
        session["max_power_kw"] = max(session["max_power_kw"], power)
    session["power_sum_kw_s"] += (power or 0.0) * opts["poll_interval"]
    session["elapsed_s"] += opts["poll_interval"]

    ended = False
    if power is not None and power < opts["end_power_kw"]:
        if session["low_power_since"] is None:
            session["low_power_since"] = now.timestamp()
        elif now.timestamp() - session["low_power_since"] >= grace_seconds:
            ended = True
    else:
        session["low_power_since"] = None

    if (coupler is not None
            and str(coupler).strip().lower().replace("_", " ") in PLUGGED_OUT_STATES):
        ended = True

    if not ended:
        state["session"] = session
        return None

    state["session"] = None
    end_soc = soc if soc is not None else session["start_soc"]
    end_odometer = odometer if odometer is not None else session["start_odometer"]
    elapsed = max(1, session["elapsed_s"])
    avg_power = session["power_sum_kw_s"] / elapsed

    session_dict = build_session(
        datetime.fromisoformat(session["start_time"]), now,
        session["start_soc"], end_soc,
        session["start_odometer"], end_odometer,
        session["max_power_kw"], avg_power, elapsed / 60.0, opts)
    if session_dict is None:
        log("Live-Session unter Mindestmenge oder ohne SOC — verworfen")
        return None
    # Gemessene Energie (Sensor-Delta) geht vor der SOC-Schaetzung
    end_energy = _energy_now(opts)
    measured = None
    if end_energy is not None and session.get("start_energy") is not None:
        delta = end_energy - session["start_energy"]
        if 0.05 <= delta < 200:
            measured = delta
    if measured is not None:
        session_dict["kwh"] = round(measured, 2)
        session_dict["measured"] = True
    else:
        session_dict["measured"] = False
    # Leistung/Dauer kommen aus dem Live-Polling der HA-Sensoren
    session_dict["power_from_ha"] = True
    session_dict["dur_from_ha"] = True
    session_dict["end_time_from_ha"] = True
    # Startzeit stammt aus dem Live-Polling der HA-Sensoren (28.12.)
    session_dict["start_time_synced"] = True
    session_dict["clientid"] = session_clientid(
        session_key(session_dict["start_time"], session_dict["start_soc"]))
    session_dict["id"] = session_dict["clientid"][:12]  # Kurz-ID fuer die GUI
    session_dict["status"] = "pending"  # pending -> cost_set -> uploaded
    # Echte Spitze/Dauer aus den Recorder-Rohdaten nachziehen, solange sie
    # noch nicht gepurged sind (Live-Polling verpasst kurze DC-Spitzen)
    refine_session_from_history(opts, session_dict)
    log(f"Ladesession beendet: {session_dict['kwh']:.2f} kWh "
        f"(SOC {session['start_soc']}->{end_soc}%), {elapsed / 60.0:.0f} min, "
        f"Ø {avg_power:.1f} kW")
    return session_dict


def upload_session(opts: dict, state: dict, sm: SpritmonitorClient, tz: ZoneInfo,
                   session: dict) -> None:
    key = session_key(session["start_time"], session["start_soc"])
    if key in state.get("uploaded", []):
        return
    try:
        attrs = build_attributes(opts, datetime.fromisoformat(session["end_time"]))
        streets = str(opts.get("streets") or "").strip() or "city,autobahn,land"
        fid = sm.add_charging(opts["_sm_vehicle"], opts["_sm_tank"], session,
                              opts["price_per_kwh"], tz, attributes=attrs, streets=streets)
        state.setdefault("uploaded", []).append(key)
        save_state(state)
        log(f"Spritmonitor: Ladevorgang gespeichert (id={fid}, {session['kwh']:.2f} kWh)")
    except (RuntimeError, urllib.error.URLError, OSError, json.JSONDecodeError,
            KeyError, ValueError) as err:
        session["status"] = "error"
        save_state(state)
        log(f"WARNING: Spritmonitor-Upload fehlgeschlagen: {err} "
            f"(clientid={session['clientid']}, Status=error)")


# --------------------------------------------------------------------------
# HTTP-API fuer die Web-GUI (Sessions listen, Kosten setzen, loeschen, Sync)
# --------------------------------------------------------------------------

# --------------------------------------------------------------------------
# Fahrzeugdaten (dev-Alpha, Auftrag 28.12.): HA-Snapshots, Historien,
# Ladekurven und Fahrt-Logging fuer die GUI-Unterseiten /vehicle, /trips,
# /charges. Read-only aus HA (Provenienz HA > manuell > SM unveraendert);
# Entity-IDs ueber die Option `vehicle_entities` (dict) ueberschreibbar.
# --------------------------------------------------------------------------

_VEHICLE_ENTITY_DEFAULTS = {
    # Fahrzeugstatus / Bordcomputer (Mercedes CLA, Kennzeichen EN-BW 33E)
    "soc": "sensor.auto_en_bw_33e_state_of_charge",
    "odometer": "sensor.auto_en_bw_33e_odometer",
    "range": "sensor.auto_en_bw_33e_range_electric",
    "range_max_soc": "sensor.auto_en_bw_33e_predicted_range_at_max_soc",
    "charging_power": "sensor.auto_en_bw_33e_charging_power",
    "charging_power_limit": "sensor.auto_en_bw_33e_charging_power_limit",
    "charging_status": "sensor.auto_en_bw_33e_charging_status",
    "charging_active": "binary_sensor.auto_en_bw_33e_charging_active",
    "charge_flap": "sensor.auto_en_bw_33e_charge_flap",
    "inlet_coupler": "sensor.auto_en_bw_33e_charge_inlet_coupler",
    "inlet_lock": "sensor.auto_en_bw_33e_charge_inlet_lock",
    "target_soc": "number.auto_en_bw_33e_target_state_of_charge",
    "lock": "lock.auto_en_bw_33e_lock",
    "ignition": "sensor.auto_en_bw_33e_ignition_state",
    "park_brake": "binary_sensor.auto_en_bw_33e_park_brake_status",
    "theft_armed": "binary_sensor.auto_en_bw_33e_theft_system_armed",
    "windows_closed": "binary_sensor.auto_en_bw_33e_windows_closed",
    # Auftrag 28.12. (Nachstieg): Fenster einzeln (covers), Hotspots je Fenster
    "window_front_left": "cover.auto_en_bw_33e_window_front_left",
    "window_front_right": "cover.auto_en_bw_33e_window_front_right",
    "window_rear_left": "cover.auto_en_bw_33e_window_rear_left",
    "window_rear_right": "cover.auto_en_bw_33e_window_rear_right",
    "deck_lid": "binary_sensor.auto_en_bw_33e_deck_lid",
    "tire_fl": "sensor.auto_en_bw_33e_tire_pressure_front_left",
    "tire_fr": "sensor.auto_en_bw_33e_tire_pressure_front_right",
    "tire_rl": "sensor.auto_en_bw_33e_tire_pressure_rear_left",
    "tire_rr": "sensor.auto_en_bw_33e_tire_pressure_rear_right",
    "tire_warning": "binary_sensor.auto_en_bw_33e_tire_warning",
    # Auftrag 28.12.: Wischwasser-Warnung als Fahrzeug-Hotspot
    "wash_water": "binary_sensor.auto_en_bw_33e_low_wash_water_warning",
    "tracker": "device_tracker.auto_en_bw_33e_device_tracker",
    "next_departure": "sensor.auto_en_bw_33e_next_departure_time",
    "trip_km": "sensor.auto_en_bw_33e_distance_start",
    "trip_speed": "sensor.auto_en_bw_33e_average_speed_start",
    "trip_kwh100": "sensor.auto_en_bw_33e_electric_consumption_start",
    "trip_km_reset": "sensor.auto_en_bw_33e_distance_reset",
    "trip_speed_reset": "sensor.auto_en_bw_33e_average_speed_reset",
    "trip_kwh100_reset": "sensor.auto_en_bw_33e_electric_consumption_reset",
    # mbapi2020 0.49 (30.12.2026): nur vorhanden, wenn das Auto die Werte
    # sendet (collect_vehicle_snapshot ueberspringt fehlende Entities)
    "theft_alarm_active": "binary_sensor.auto_en_bw_33e_theft_alarm_active",
    "exterior_monitoring_status": "sensor.auto_en_bw_33e_exterior_monitoring_status",
    "interior_monitoring_status": "sensor.auto_en_bw_33e_interior_monitoring_status",
    "sunroof_blind_status_front": "sensor.auto_en_bw_33e_sunroof_blind_status_front",
    "sunroof_blind_status_rear": "sensor.auto_en_bw_33e_sunroof_blind_status_rear",
    "window_blind_status_rear": "sensor.auto_en_bw_33e_window_blind_status_rear",
    "battery_preconditioning_request": "sensor.auto_en_bw_33e_battery_preconditioning_request",
    # Spritmonitor-artige HA-Kennzahlen (CLA-Klasse-Entity-Set)
    "kpi_make_model": "sensor.auto_mercedes_benz_cla_klasse_marke_und_modell",
    "kpi_plate": "sensor.auto_mercedes_benz_cla_klasse_kennzeichen",
    "kpi_total_km": "sensor.auto_mercedes_benz_cla_klasse_gesamtdistanz",
    "kpi_battery_kwh": "sensor.auto_mercedes_benz_cla_klasse_akkukapazitat",
    "kpi_energy_total": "sensor.auto_mercedes_benz_cla_klasse_insgesamt_geladene_energie",
    "kpi_avg_kwh100": "sensor.auto_mercedes_benz_cla_klasse_durchschnittlicher_energieverbrauch",
    "kpi_avg_km_kwh": "sensor.auto_mercedes_benz_cla_klasse_durchschnittliche_elektrische_effizienz",
    "kpi_range_full": "sensor.auto_mercedes_benz_cla_klasse_geschatzte_reichweite_volle_batterie",
    "kpi_energy_month": "sensor.auto_mercedes_benz_cla_klasse_monatlich_geladene_energie",
    "kpi_last_charge_km": "sensor.auto_mercedes_benz_cla_klasse_kilometerstand_des_letzten_lade_tankvorgangs",
    "kpi_last_charge_cost": "sensor.auto_mercedes_benz_cla_klasse_kosten_des_letzten_lade_tankvorgangs",
    "kpi_last_charge_kwh": "sensor.auto_mercedes_benz_cla_klasse_energie_des_letzten_ladevorgangs",
    "kpi_last_charge_price": "sensor.auto_mercedes_benz_cla_klasse_preis_kwh_des_letzten_ladevorgangs",
    "kpi_rank_pos": "sensor.auto_mercedes_benz_cla_klasse_ranglistenposition",
    "kpi_rank_total": "sensor.auto_mercedes_benz_cla_klasse_gesamt_in_rangliste",
    "kpi_best_kwh100": "sensor.auto_mercedes_benz_cla_klasse_bester_verbrauch_in_rangliste",
    "kpi_worst_kwh100": "sensor.auto_mercedes_benz_cla_klasse_o_verbrauch_in_rangliste",
    "kpi_eco_index": "sensor.auto_mercedes_benz_cla_klasse_oko_fahrindex",
    "kpi_cost_per_km": "sensor.auto_mercedes_benz_cla_klasse_kosten_pro_distanz",
    "kpi_cost_per_100km": "sensor.auto_mercedes_benz_cla_klasse_kosten_pro_100_km_mi",
    "kpi_trend": "sensor.auto_mercedes_benz_cla_klasse_verbrauchstrend",
    "kpi_next_service_km": "sensor.auto_mercedes_benz_cla_klasse_kilometer_bis_zum_nachsten_service",
    "kpi_next_service_date": "sensor.auto_mercedes_benz_cla_klasse_datum_des_nachsten_service",
}


def vehicle_entities(opts: dict) -> dict:
    """Entity-IDs fuer die Fahrzeugseiten; Option vehicle_entities (dict) ueberschreibt."""
    overrides = opts.get("vehicle_entities") or {}
    return {k: str(overrides.get(k) or v) for k, v in _VEHICLE_ENTITY_DEFAULTS.items()}


def _state_full(entity_id: str):
    """Vollstaendiges State-Objekt (state + attributes) oder None."""
    if not entity_id:
        return None
    data = ha_request(f"/states/{urllib.parse.quote(entity_id, safe='')}")
    return data if isinstance(data, dict) else None


def collect_vehicle_snapshot(opts: dict) -> dict:
    """Momentaufnahme Status + KPI + Bordcomputer fuer /vehicle/status."""
    snap: dict = {"status": {}, "kpi": {}, "trip": {}}
    for key, eid in vehicle_entities(opts).items():
        if key.startswith("kpi_"):
            group, name = "kpi", key[4:]
        elif key.startswith("trip_"):
            group, name = "trip", key[5:]
        else:
            group, name = "status", key
        st = _state_full(eid)
        if not st:
            continue
        attrs = st.get("attributes") or {}
        snap[group][name] = {"state": st.get("state"),
                             "unit": attrs.get("unit_of_measurement"),
                             "last_changed": st.get("last_changed")}
    return snap


def collect_vehicle_history(opts: dict, days: int, tz: ZoneInfo) -> dict:
    """Zeitreihen SOC/Reichweite/Odometer/Ladeleistung/Verbrauch fuer Verlauf."""
    ents = vehicle_entities(opts)
    eids = [ents["soc"], ents["range"], ents["odometer"], ents["charging_power"],
            ents["trip_kwh100"]]
    end = datetime.now(tz)
    start = end - timedelta(days=max(1, min(int(days), 90)))
    series = ha_history([e for e in eids if e], start, end)
    return {eid: [[dt.isoformat(), v] for dt, v in samples]
            for eid, samples in series.items()}


def collect_charge_curve(opts: dict, start: datetime, end: datetime) -> dict:
    """Ladekurve (Leistung + SOC + Leistungslimit) ueber ein Session-Fenster."""
    ents = vehicle_entities(opts)
    eids = [ents["charging_power"], ents["soc"], ents["charging_power_limit"]]
    series = ha_history([e for e in eids if e], start, end)
    return {eid: [[dt.isoformat(), v] for dt, v in samples]
            for eid, samples in series.items()}


def _haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Großkreis-Distanz zwischen zwei WGS84-Punkten in Metern (Dedupe
    fuer GPS-Punkte der Fahrt-Aufzeichnung, Auftrag 28.12. Fahrt-Map)."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371000.0 * math.asin(math.sqrt(a))


def _trip_gps_point(opts: dict, active: dict, now: datetime) -> None:
    """GPS-Punkt der laufenden Fahrt vom Tracker aufzeichnen (Mercedes-Me-
    Attribute latitude/longitude/gps_accuracy; Auftrag 28.12. Fahrt-Map).
    Nur sinnvolle Positionen (|lat|<=90, |lon|<=180, Genauigkeit <= 100 m),
    Dedupe (>= 20 m Abstand zum letzten Punkt), max. 400 Punkte je Fahrt."""
    tr = _state_full(vehicle_entities(opts)["tracker"])
    if not tr:
        return
    attrs = tr.get("attributes") or {}
    lat = to_float(attrs.get("latitude"))
    lon = to_float(attrs.get("longitude"))
    if lat is None or lon is None or abs(lat) > 90 or abs(lon) > 180:
        return
    acc = to_float(attrs.get("gps_accuracy"))
    if acc is not None and acc > 100:
        return
    ts = str(attrs.get("timestamp") or now.isoformat())
    pts = active.setdefault("points", [])
    if pts and _haversine_m(lat, lon, pts[-1][1], pts[-1][2]) < 20:
        return
    pts.append([ts, round(lat, 5), round(lon, 5)])
    del pts[:-400]


def trip_tick(opts: dict, state: dict, tz: ZoneInfo) -> int:
    """Fahrt-Logging (Alpha): Parkbremse ON = steht, OFF = faehrt. Eine Fahrt
    mit >= 0,5 km und >= 1 min wird beim Zurueckstellen der Bremse erfasst:
    km aus Odometer, kWh aus SOC-Delta x Batteriekapazitaet; Liste max. 500.
    Waehrend der Fahrt kommen GPS-Punkte (Tracker) dazu fuer die Fahrt-Map."""
    ents = vehicle_entities(opts)
    park = _state_full(ents["park_brake"])
    odo_st = _state_full(ents["odometer"])
    soc_st = _state_full(ents["soc"])
    if not park or not odo_st:
        return 0
    odo = to_float(odo_st.get("state"))
    soc = to_float(soc_st.get("state")) if soc_st else None
    if odo is None:
        return 0
    now = datetime.now(tz)
    active = state.get("trip_log") or {}
    trips = state.setdefault("trips", [])
    added = 0
    if park.get("state") == "on":
        if active.get("start"):
            km = odo - to_float(active.get("odo0")) if to_float(active.get("odo0")) is not None else 0.0
            start_dt = parse_user_dt(active["start"], tz)
            minutes = (now - start_dt).total_seconds() / 60.0 if start_dt else 0.0
            soc0 = to_float(active.get("soc0"))
            kwh = None
            if soc0 is not None and soc is not None and soc0 >= soc:
                kwh = (soc0 - soc) / 100.0 * battery_capacity_kwh(opts)
            if km >= 0.5 and minutes >= 1.0:
                trip = {"start": active["start"], "end": now.isoformat(),
                        "km": round(km, 1), "minutes": round(minutes, 1),
                        "kwh": round(kwh, 2) if kwh is not None else None,
                        "kwh100": round(kwh / km * 100.0, 1) if kwh else None,
                        "avg_speed": round(km / minutes * 60.0, 1) if minutes else None,
                        "points": active.get("points") or []}
                trips.append(trip)
                del trips[:-500]
                added += 1
                log(f"Fahrt-Logging: {trip['km']} km / {trip['minutes']} min"
                    + (f" / {trip['kwh100']} kWh/100km" if trip["kwh100"] else ""))
            state["trip_log"] = {}
    else:
        if not active.get("start"):
            state["trip_log"] = {"start": now.isoformat(), "odo0": odo,
                                 "soc0": soc, "points": []}
        else:
            _trip_gps_point(opts, active, now)
    return added


def _history_positions(entity_id: str, start: datetime,
                       end: datetime) -> list[tuple[datetime, float, float]]:
    """Tracker-Positionen (lat/lon) aus der Recorder-Historie. ha_history
    warelt nur Float-States; fuer die Fahrt-Punkte brauchen wir die
    Attribute latitude/longitude (Auftrag 29.12. Fahrt-Backfill)."""
    if not entity_id:
        return []
    params = urllib.parse.urlencode({
        "filter_entity_id": entity_id,
        "end_time": end.astimezone(timezone.utc).isoformat(),
        "significant_changes_only": 0,
    })
    start_iso = start.astimezone(timezone.utc).isoformat()
    data = ha_request(f"/history/period/{start_iso}?{params}")
    out: list[tuple[datetime, float, float]] = []
    if not isinstance(data, list):
        return out
    for block in data:
        if not isinstance(block, list):
            continue
        for st in block:
            attrs = st.get("attributes") or {}
            lat = to_float(attrs.get("latitude"))
            lon = to_float(attrs.get("longitude"))
            if lat is None or lon is None or abs(lat) > 90 or abs(lon) > 180:
                continue
            try:
                ts = datetime.fromisoformat(
                    st.get("last_updated", "")).astimezone(timezone.utc)
            except ValueError:
                continue
            out.append((ts, lat, lon))
    out.sort(key=lambda item: item[0])
    return out


def backfill_trips_from_history(opts: dict, state: dict, tz: ZoneInfo) -> int:
    """Rekonstruiert vergangene Fahrten aus der Recorder-Historie (Auftrag
    29.12.): Odometer-Spruenge = Fahrten (Luecken unter 30 Min gehoeren
    zusammen), km aus Odometer-Delta, kWh aus SOC-Delta x Kapazitaet,
    GPS-Punkte aus dem Tracker. Idempotent ueber den Start-Zeitstempel;
    gesteuert ueber trip_backfill_days (0 = aus)."""
    days = int(opts.get("trip_backfill_days") or 0)
    if days <= 0:
        return 0
    ents = vehicle_entities(opts)
    now = datetime.now(tz)
    start = now - timedelta(days=days)
    odo_series = ha_history([ents["odometer"]], start, now).get(
        ents["odometer"], [])
    if len(odo_series) < 2:
        return 0
    soc_series = (ha_history([ents["soc"]], start, now).get(ents["soc"], [])
                  if ents.get("soc") else [])
    positions = _history_positions(ents.get("tracker", ""), start, now)

    # Odometer-Spruenge zu Fahrten gruppieren (Luecke > 30 Min = neue Fahrt)
    segments: list[dict] = []
    cur = None
    prev_v = None
    for ts, v in odo_series:
        if v is None:
            continue
        if prev_v is not None and v - prev_v >= 0.5:
            if cur is None or (ts - cur["end_ts"]).total_seconds() > 1800:
                if cur:
                    segments.append(cur)
                cur = {"start_ts": ts, "end_ts": ts, "km": v - prev_v}
            else:
                cur["end_ts"] = ts
                cur["km"] += v - prev_v
        prev_v = v
    if cur:
        segments.append(cur)

    def _soc_at(target: datetime) -> float | None:
        val = None
        for ts, v in soc_series:
            if ts <= target and v is not None:
                val = v
        return val

    trips = state.setdefault("trips", [])
    known_starts = {t.get("start") for t in trips}
    added = 0
    for seg in segments:
        km = seg["km"]
        minutes = (seg["end_ts"] - seg["start_ts"]).total_seconds() / 60.0
        if km < 0.5 or minutes < 1.0:
            continue
        start_local = seg["start_ts"].astimezone(tz)
        end_local = seg["end_ts"].astimezone(tz)
        start_iso = start_local.isoformat()
        if start_iso in known_starts:
            continue
        soc0 = _soc_at(seg["start_ts"])
        soc1 = _soc_at(seg["end_ts"])
        kwh = None
        if soc0 is not None and soc1 is not None and soc0 >= soc1:
            kwh = (soc0 - soc1) / 100.0 * battery_capacity_kwh(opts)
        points = []
        for ts, lat, lon in positions:
            if not (seg["start_ts"] <= ts <= seg["end_ts"]):
                continue
            if points and _haversine_m(lat, lon, points[-1][1],
                                       points[-1][2]) < 20:
                continue
            points.append([ts.astimezone(tz).isoformat(),
                           round(lat, 5), round(lon, 5)])
            if len(points) >= 400:
                break
        trip = {"start": start_iso, "end": end_local.isoformat(),
                "km": round(km, 1), "minutes": round(minutes, 1),
                "kwh": round(kwh, 2) if kwh is not None else None,
                "kwh100": round(kwh / km * 100.0, 1) if kwh else None,
                "avg_speed": round(km / minutes * 60.0, 1) if minutes else None,
                "points": points, "backfilled": True}
        trips.append(trip)
        known_starts.add(start_iso)
        added += 1
    trips.sort(key=lambda t: t.get("start") or "")
    del trips[:-500]
    if added:
        log(f"Fahrt-Backfill: {added} vergangene Fahrten aus der "
            f"Recorder-Historie rekonstruiert ({days} Tage)")
    return added


class ConnectorAPI(BaseHTTPRequestHandler):
    """Minimale HTTP-API. Der State wird als JSON-Datei ausgetauscht:
    Die GUI schreibt Kommandos in /data/.config/api_commands.json,
    der Connector verarbeitet sie im Hauptloop und schreibt Antworten
    zurueck in /data/.config/api_response.json."""

    def log_message(self, fmt, *args):  # stiller als Standard-Handler
        pass

    def _send_json(self, code: int, payload: dict) -> None:
        body = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _check_auth(self) -> bool:
        token = self.server.api_token  # noqa: S108
        if not token:
            return True
        auth = self.headers.get("Authorization", "")
        return auth == f"Bearer {token}"

    def do_GET(self):
        if not self._check_auth():
            self._send_json(401, {"error": "unauthorized"})
            return
        if self.path == "/sessions":
            state = load_state()
            sessions = state.get("sessions", [])
            self._send_json(200, {"sessions": sessions})
        elif self.path == "/vehicle":
            # Fahrzeugdaten fuer die Web-GUI (Name/Kennzeichen/Bild/Modell/Config)
            vehicle_info = {
                "id": self.server.vehicle_id,
                "name": self.server.vehicle_name,
                "make": getattr(self.server, "vehicle_make", ""),
                "model": getattr(self.server, "vehicle_model", ""),
                "image_url": self.server.vehicle_image,
                "config": getattr(self.server, "vehicle_config", {}),
                "tachometer": getattr(self.server, "vehicle_tachometer", 0),
                "trip": getattr(self.server, "vehicle_trip", 0),
            }
            self._send_json(200, vehicle_info)
        elif self.path == "/health":
            self._send_json(200, {"status": "ok"})
        elif self.path.startswith("/vehicle/status"):
            self._send_json(200, collect_vehicle_snapshot(getattr(self.server, "opts", {})))
        elif self.path.startswith("/vehicle/history"):
            opts = getattr(self.server, "opts", {})
            tz = get_tz(str(opts.get("timezone", "UTC")))
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            days = int(qs.get("days", ["14"])[0] or 14)
            self._send_json(200, {"days": days,
                                  "series": collect_vehicle_history(opts, days, tz)})
        elif self.path == "/trips":
            st = load_state()
            self._send_json(200, {"trips": st.get("trips", []),
                                  "active": st.get("trip_log") or {}})
        elif self.path.startswith("/curves"):
            opts = getattr(self.server, "opts", {})
            tz = get_tz(str(opts.get("timezone", "UTC")))
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            cstart = parse_user_dt(qs.get("start", [""])[0], tz)
            cend = parse_user_dt(qs.get("end", [""])[0], tz)
            if not cstart or not cend:
                self._send_json(400, {"error": "start und end (ISO) erforderlich"})
            else:
                self._send_json(200, collect_charge_curve(opts, cstart, cend))
        elif self.path == "/command_result":
            # Ergebnis des letzten API-Kommandos (nonce-Gleichheit fuer GUI-Polling)
            try:
                with open("/data/.config/api_response.json", encoding="utf-8") as fh:
                    self._send_json(200, json.load(fh))
            except (FileNotFoundError, json.JSONDecodeError, OSError):
                self._send_json(200, {"status": "pending"})
        elif self.path.startswith("/diagnose"):
            # Diagnose: Was gibt die Recorder-Historien-Abfrage zurueck?
            # ?start=JJJJ-MM-TT&end=JJJJ-MM-TT (ohne Parameter: letzte 60 Tage)
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            opts = getattr(self.server, "opts", {})
            tz = get_tz(str(opts.get("timezone", "UTC")))
            end = parse_user_dt(qs.get("end", [""])[0], tz) if qs.get("end") else None
            start = parse_user_dt(qs.get("start", [""])[0], tz) if qs.get("start") else None
            if not end:
                end = datetime.now(tz)
            if not start:
                start = end - timedelta(days=60)
            eids = [opts.get("charging_power_entity"), opts.get("soc_entity"),
                    opts.get("odometer_entity")]
            series = ha_history([e for e in eids if e], start, end)
            report: dict = {
                "range": {"start": start.isoformat(), "end": end.isoformat()},
                "entities": {},
            }
            for eid in eids:
                if not eid:
                    continue
                samples = series.get(eid, [])
                vals = [v for _, v in samples if v is not None]
                report["entities"][eid] = {
                    "samples": len(samples),
                    "first": samples[0][0].isoformat() if samples else None,
                    "last": samples[-1][0].isoformat() if samples else None,
                    "max": max(vals) if vals else None,
                    "min": min(vals) if vals else None,
                }
            self._send_json(200, report)
        else:
            self._send_json(404, {"error": "not found"})

    def do_POST(self):
        if not self._check_auth():
            self._send_json(401, {"error": "unauthorized"})
            return
        length = int(self.headers.get("Content-Length", 0))
        if length > 65536:  # Haertung (Phase C/D): Kommandos sind klein
            self._send_json(413, {"error": "payload too large"})
            return
        try:
            payload = json.loads(self.rfile.read(length).decode()) if length else {}
        except json.JSONDecodeError:
            self._send_json(400, {"error": "invalid JSON"})
            return
        if not isinstance(payload, dict) or not payload.get("action"):
            self._send_json(400, {"error": "payload muss ein JSON-Objekt mit action sein"})
            return

        # Kommando in die Queue legen — der Hauptloop verarbeitet es.
        cmd_path = "/data/.config/api_commands.json"
        os.makedirs(os.path.dirname(cmd_path), exist_ok=True)
        with open(cmd_path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh)
        _CMD_EVENT.set()  # Hauptloop sofort wecken
        self._send_json(202, {"status": "queued"})


def start_api_server(opts: dict) -> HTTPServer:
    """Startet den HTTP-API-Server in einem Daemon-Thread."""
    port = int(opts.get("api_port", 8091))
    token = str(opts.get("api_token") or "")
    server = HTTPServer(("0.0.0.0", port), ConnectorAPI)
    server.api_token = token  # noqa: S108
    server.opts = opts  # noqa: S108  (fuer /diagnose-Endpoint)
    # Fahrzeugdaten fuer /vehicle-Endpoint (werden in main() gesetzt)
    server.vehicle_id = opts.get("_sm_vehicle", 0)
    server.vehicle_name = opts.get("_sm_vehicle_name", "")
    server.vehicle_make = opts.get("_sm_vehicle_make", "")
    server.vehicle_model = opts.get("_sm_vehicle_model", "")
    server.vehicle_image = opts.get("_sm_vehicle_image", "")
    server.vehicle_config = opts.get("_sm_vehicle_config", {})
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    log(f"HTTP-API laeuft auf Port {port}" + (" (mit Token)" if token else " (ohne Token)"))
    return server


def process_api_commands(state: dict, sm: SpritmonitorClient | None, opts: dict,
                         tz: ZoneInfo) -> None:
    """Verarbeitet Kommandos aus /data/.config/api_commands.json."""
    cmd_path = "/data/.config/api_commands.json"
    resp_path = "/data/.config/api_response.json"
    try:
        with open(cmd_path, encoding="utf-8") as fh:
            cmd = json.load(fh)
    except (FileNotFoundError, json.JSONDecodeError):
        return

    os.remove(cmd_path)
    result: dict = {"status": "ok"}
    nonce = cmd.get("nonce")

    action = cmd.get("action")
    if action == "set_cost":
        session_id = cmd.get("session_id")
        try:
            cost = float(str(cmd.get("cost", 0)).replace(",", "."))
        except ValueError:
            cost = -1.0
        note = str(cmd.get("note", ""))[:500]
        if cost < 0:
            result = {"status": "error", "message": "ungueltiger cost-Wert"}
        else:
            for s in state.get("sessions", []):
                if s.get("id") == session_id:
                    s["total_cost"] = cost
                    s["note"] = note
                    # War der Eintrag schon auf Spritmonitor, gilt er jetzt
                    # als "changed" — er weicht dann von Spritmonitor ab.
                    s["status"] = "changed" if s.get("status") == "uploaded" else "cost_set"
                    break
            save_state(state)
    elif action == "delete_session":
        session_id = cmd.get("session_id")
        state["sessions"] = [s for s in state.get("sessions", []) if s.get("id") != session_id]
        save_state(state)
    elif action == "set_odometer":
        # km-Stand manuell setzen (nur fuer den km-Chart der Web-GUI,
        # kein Feld auf Spritmonitor). 0/leer entfernt den Wert.
        # odo_manual = True: Wert uebersteuert die Sensor-Werte auch
        # bei einem spaeteren Backfill/Re-Scan.
        session_id = cmd.get("session_id")
        try:
            odo = float(str(cmd.get("odometer", 0) or 0).replace(",", "."))
        except ValueError:
            odo = -1.0
        manual = bool(cmd.get("odo_manual", False))
        if odo < 0:
            result = {"status": "error", "message": "ungueltiger km-Stand"}
        else:
            for s in state.get("sessions", []):
                if s.get("id") == session_id:
                    s["start_odometer"] = odo
                    s["end_odometer"] = odo
                    s["odo_manual"] = manual and odo > 0
                    if s["odo_manual"]:
                        s["odo_from_ha"] = False  # manual verdraengt HA-Flag
                    # Kein "changed"-Status: der km-Stand wird nur lokal
                    # gefuehrt (Chart) und ist kein editierbares Feld auf
                    # Spritmonitor — eine Korrektur dort passiert manuell.
                    save_state(state)
                    break
            else:
                result = {"status": "error", "message": f"Session {session_id} nicht gefunden"}
    elif action == "set_charge_type":
        # Ladetyp manuell setzen (ac/dc) — ueberschreibt die automatische
        # Ableitung und wird beim naechsten Import nicht mehr ueberschrieben.
        # Rein lokale Korrektur: setzt NICHT den Status "changed" — der
        # Ladetyp wird nur beim Upload nach Spritmonitor mitgesendet, und
        # dort laesst sich ein Eintrag ohnehin nicht mehr aendern.
        session_id = cmd.get("session_id")
        ctype = str(cmd.get("charge_type", "")).lower()
        if ctype not in ("ac", "dc"):
            result = {"status": "error", "message": "ungueltiger Ladetyp"}
        else:
            for s in state.get("sessions", []):
                if s.get("id") == session_id:
                    s["charge_type"] = ctype
                    s["charge_type_manual"] = True
                    result = {"status": "ok", "session_status": s.get("status")}
                    save_state(state)
                    break
            else:
                result = {"status": "error",
                          "message": f"Session {session_id} nicht gefunden"}
    elif action == "set_soc":
        # Start- und Ziel-SOC manuell setzen (Anzeige der Session in der
        # Web-GUI; der Ziel-SOC wird beim Upload nach Spritmonitor als
        # `percent` mitgesendet)
        session_id = cmd.get("session_id")
        raw_start = str(cmd.get("start_soc") or "").strip()
        raw_end = str(cmd.get("end_soc") or "").strip()

        def parse_soc(raw: str) -> float:
            # Kommastellen erlaubt (z. B. 50,7) — eine Nachkommastelle, 0-100
            val = round(float(raw.replace(",", ".")), 1)
            if not 0.0 <= val <= 100.0:
                raise ValueError(raw)
            return val

        soc_val = end_val = None
        try:
            soc_val = parse_soc(raw_start) if raw_start else None
            end_val = parse_soc(raw_end) if raw_end else None
        except (TypeError, ValueError):
            result = {"status": "error",
                      "message": "ungueltiger SOC (0-100, max. 1 Nachkommastelle)"}
        if result.get("status") != "error" and soc_val is None and end_val is None:
            result = {"status": "error", "message": "kein SOC uebergeben"}
        if result.get("status") != "error":
            for s in state.get("sessions", []):
                if s.get("id") == session_id:
                    if soc_val is not None:
                        # Key-Remap: der Session-Key enthaelt den Start-SOC
                        old_key = session_key(str(s.get("start_time", "")),
                                              s.get("start_soc"))
                        s["start_soc"] = soc_val
                        new_key = session_key(str(s.get("start_time", "")), soc_val)
                        if old_key != new_key:
                            up = state.get("uploaded", [])
                            up = [new_key if k == old_key else k for k in up]
                            if new_key not in up:
                                up.append(new_key)
                            state["uploaded"] = up
                    if end_val is not None:
                        s["end_soc"] = end_val
                    s["soc_manual"] = True  # GUI-Markierung (farbig)
                    s["soc_from_ha"] = False  # manual verdraengt HA-Flag
                    # Kein "changed"-Status: SOC-Felder sind lokale
                    # GUI-Eingaben und werden nicht automatisch hochgeladen.
                    result = {"status": "ok", "session_status": s.get("status")}
                    save_state(state)
                    break
            else:
                result = {"status": "error",
                          "message": f"Session {session_id} nicht gefunden"}
    elif action == "set_station":
        # Anbieter/Ladesaeule der Session setzen (lokales Feld; wird beim
        # Upload als stationname an Spritmonitor uebergeben)
        session_id = cmd.get("session_id")
        name = str(cmd.get("stationname", "")).strip()
        for s in state.get("sessions", []):
            if s.get("id") == session_id:
                s["stationname"] = name
                s["station_manual"] = True
                result = {"status": "ok", "session_status": s.get("status")}
                save_state(state)
                break
        else:
            result = {"status": "error",
                      "message": f"Session {session_id} nicht gefunden"}
    elif action == "set_duration":
        # Ladedauer manuell setzen (Minuten, "H:MM" oder "H:MM:SS").
        # Rein lokale Korrektur wie Ladetyp/SOC/km: kein "changed"-Status;
        # die Dauer geht nur beim Upload als charging_duration (Minuten)
        # an Spritmonitor.
        session_id = cmd.get("session_id")
        raw = str(cmd.get("duration", "")).strip().replace(",", ".")
        dur_val = None
        try:
            if ":" in raw:
                parts = raw.split(":")
                if len(parts) not in (2, 3):
                    raise ValueError(raw)
                dur_val = float(parts[0]) * 60 + float(parts[1])
                if len(parts) == 3:
                    dur_val += float(parts[2]) / 60.0
            else:
                dur_val = float(raw)
        except (TypeError, ValueError):
            dur_val = None
        if dur_val is None or not 0 < dur_val <= 1440:
            result = {"status": "error",
                      "message": "ungueltige Ladedauer (Minuten, H:MM oder H:MM:SS, 1-1440)"}
        else:
            dur_val = round(dur_val, 2)
            for s in state.get("sessions", []):
                if s.get("id") == session_id:
                    s["duration_minutes"] = dur_val
                    s["duration_manual"] = True
                    s["dur_from_ha"] = False  # manual verdraengt HA-Flag
                    # Ø-Leistung aus der neuen Dauer neu berechnen
                    if s.get("kwh") and dur_val > 0:
                        s["avg_power_kw"] = round(s["kwh"] / (dur_val / 60.0), 1)
                    # Endzeit = Start + neue Dauer nachziehen (26.12.18):
                    # die Endzeit ist abgeleitet, keine eigenstaendige
                    # Messung — nach manueller Dauer darf sie nicht mehr
                    # als HA-Wert markiert sein
                    _recalc_end_time(s)
                    s["end_time_from_ha"] = False
                    result = {"status": "ok", "session_status": s.get("status")}
                    save_state(state)
                    break
            else:
                result = {"status": "error",
                          "message": f"Session {session_id} nicht gefunden"}
    elif action == "set_start_time":
        # Startzeit manuell korrigieren (HH:MM oder HH:MM:SS); der
        # Datums-Teil bleibt. Rein lokale Korrektur wie die Dauer. Der
        # Upload-Key wird mit umgeschrieben, damit eine hochgeladene
        # Session nach der Korrektur nicht erneut zu Spritmonitor geht;
        # die clientid bleibt (Spritmonitor dedupliziert darueber).
        session_id = cmd.get("session_id")
        raw = str(cmd.get("time", "")).strip()
        hms = None
        try:
            parts = raw.split(":")
            if len(parts) not in (2, 3):
                raise ValueError(raw)
            hh = int(parts[0]); mm = int(parts[1])
            ss = int(parts[2]) if len(parts) == 3 else 0
            if not (0 <= hh <= 23 and 0 <= mm <= 59 and 0 <= ss <= 59):
                raise ValueError(raw)
            hms = (hh, mm, ss)
        except (TypeError, ValueError):
            hms = None
        if hms is None:
            result = {"status": "error",
                      "message": "ungueltige Zeit (HH:MM oder HH:MM:SS)"}
        else:
            for s in state.get("sessions", []):
                if s.get("id") == session_id:
                    old_ts = str(s.get("start_time", ""))
                    try:
                        old_dt = datetime.fromisoformat(old_ts)
                    except (ValueError, TypeError):
                        old_dt = None
                    if old_dt is None:
                        result = {"status": "error",
                                  "message": "Startzeit der Session ungueltig"}
                        break
                    new_dt = old_dt.replace(hour=hms[0], minute=hms[1], second=hms[2])
                    _rewrite_session_start(state, s, new_dt)
                    s["start_time_manual"] = True
                    s["start_time_synced"] = False  # manual verdraengt HA-Flag
                    # Endzeit folgt der manuellen Startzeit — keine
                    # unabhaengige HA-Messung mehr (26.12.18)
                    s["end_time_from_ha"] = False
                    result = {"status": "ok", "session_status": s.get("status")}
                    save_state(state)
                    break
            else:
                result = {"status": "error",
                          "message": f"Session {session_id} nicht gefunden"}
    elif action == "import_ha_csv":
        # Einmaliger Historien-Import aus einem HA-Export-CSV
        # (entity_id,state,last_changed; UTC-Stempel) — echte HA-Zeiten
        # fuer 18:00-Platzhalter (Auftrag 27.12.)
        result = _import_ha_csv(state, str(cmd.get("csv", "")), opts, tz)
    elif action == "reset_changed":
        # "changed"-Status zuruecksetzen (Aenderungs-Warnung verwerfen):
        # der Status geht von "changed" zurueck auf "uploaded". Die Werte
        # selbst bleiben erhalten — nur die Warnung verschwindet.
        session_id = cmd.get("session_id")
        for s in state.get("sessions", []):
            if s.get("id") == session_id:
                if s.get("status") == "changed":
                    s["status"] = "uploaded"
                    save_state(state)
                result = {"status": "ok", "session_status": s.get("status")}
                break
        else:
            result = {"status": "error",
                      "message": f"Session {session_id} nicht gefunden"}
    elif action == "sync":
        # History-Backfill fuer einen bestimmten Zeitraum starten
        start = parse_user_dt(cmd.get("start", ""), tz)
        end = parse_user_dt(cmd.get("end", ""), tz)
        if start and end and sm:
            result["status"] = "sync_queued"
            result["start"] = start.isoformat()
            result["end"] = end.isoformat()
            # Backfill asynchron starten (nicht blockierend)
            threading.Thread(
                target=run_history_backfill,
                args=(opts | {"history_start": cmd.get("start", ""),
                              "history_end": cmd.get("end", "")}, state, sm, tz),
                daemon=True).start()
        else:
            result["status"] = "error"
            result["message"] = "ungueltiger Zeitraum oder kein Spritmonitor-Client"
    elif action == "import_last":
        # Letzte(n) Ladung aus der HA-History in die GUIliste holen —
        # Backfill nur fuer ein kurzes finales Fenster, ohne Upload zu
        # Spritmonitor (Status pending, echte Werte aus der Web-GUI).
        try:
            # 90 Tage statt 7: mit dem Statistics-Fallback (26.12.10+)
            # sind auch aeltere Tage mit echten Zeiten/SOC fuellbar
            days = max(1, int(cmd.get("days", 90) or 90))
        except (TypeError, ValueError):
            days = 90
        end = datetime.now(tz)
        start = end - timedelta(days=days)
        opts_last = dict(opts)
        opts_last["history_start"] = start.strftime("%Y-%m-%d %H:%M")
        opts_last["history_end"] = end.strftime("%Y-%m-%d %H:%M")
        opts_last["auto_upload"] = False
        result["status"] = "queued"
        result["start"] = start.isoformat()
        result["end"] = end.isoformat()
        threading.Thread(
            target=run_history_backfill,
            args=(opts_last, state, sm, tz),
            daemon=True).start()
    elif action == "import_sm":
        # Ladeeinträge von Spritmonitor in die GUIliste holen (List-Endpoint)
        result["status"] = "queued"
        threading.Thread(
            target=import_sm_fuelings,
            args=(opts, state, sm, tz),
            daemon=True).start()
    elif action == "upload_session":
        # Echte Werte (kWh, Preis) aus der Web-GUI: Der Eintrag wird JETZT
        # erstellt — ein Update bestehender Eintraege gibt es in der API nicht.
        session_id = cmd.get("session_id")
        kwh = float(cmd.get("kwh", 0) or 0)
        price = float(cmd.get("price", 0) or 0)
        note = str(cmd.get("note", ""))
        session = next((s for s in state.get("sessions", [])
                        if s.get("id") == session_id), None)
        if not sm:
            result = {"status": "error", "message": "kein Spritmonitor-Client konfiguriert"}
        elif session is None:
            result = {"status": "error", "message": f"Session {session_id} nicht gefunden"}
        elif session.get("status") == "uploaded":
            result = {"status": "error", "message": "Session ist bereits auf Spritmonitor"}
        elif kwh <= 0:
            result = {"status": "error", "message": "keine gueltige kWh-Menge uebergeben"}
        elif session.get("end_soc") is None:
            # add_charging sendet `percent` = End-SOC — ohne Wert wuerde
            # der Upload mit einem unklaren Fehler abbrechen
            result = {"status": "error",
                      "message": "Ziel-SOC fehlt — bitte zuerst in der Web-GUI eintragen"}
        else:
            try:
                attrs = build_attributes(opts, datetime.fromisoformat(session["end_time"]))
                streets = str(opts.get("streets") or "").strip() or "city,autobahn,land"
                fid = sm.add_charging(opts["_sm_vehicle"], opts["_sm_tank"], session,
                                      0.0, tz, attributes=attrs, streets=streets,
                                      quantity=kwh, price=price,
                                      stationname=str(cmd.get("stationname", "")))
                session["status"] = "uploaded"
                session["kwh"] = kwh
                session["total_cost"] = price
                # GUI-Markierung: echte Werte aus der Rechnung, nicht aus
                # Spritmonitor-Import oder HA-Sensor
                session["kwh_manual"] = True
                session["cost_manual"] = True
                session["measured"] = False  # Rechnung verdraengt HA-Messung
                station = str(cmd.get("stationname", "")).strip()
                if station:
                    session["stationname"] = station
                    session["station_manual"] = True
                if note:
                    session["note"] = note
                    session["note_manual"] = True
                state.setdefault("uploaded", []).append(
                    session_key(session["start_time"], session.get("start_soc")))
                save_state(state)
                log(f"Spritmonitor: Ladevorgang ueber GUI erstellt "
                    f"(id={fid}, {kwh:.2f} kWh, {price:.2f} EUR)")
                result = {"status": "uploaded", "id": fid}
            except (RuntimeError, urllib.error.URLError, OSError, json.JSONDecodeError,
                    KeyError, ValueError) as err:
                session["status"] = "error"
                save_state(state)
                result = {"status": "error", "message": str(err)}
    else:
        result["status"] = "error"
        result["message"] = f"unbekannte Aktion: {action}"

    result["nonce"] = nonce
    with open(resp_path, "w", encoding="utf-8") as fh:
        json.dump(result, fh)


# --------------------------------------------------------------------------
# Hauptprogramm
# --------------------------------------------------------------------------

METRICS_CACHE_PATH = "/data/.config/metrics_cache.json"
METRICS_REFRESH_INTERVAL = 1800  # s
_last_metrics_refresh = 0.0


def _sum_cost_amounts(obj) -> float:
    """Lenienter Summen-Parser fuer costsdistribution.json (Form nicht
    dokumentiert): nur Top-Level-Listen/Dicts mit amount/total waehlen."""
    total = 0.0
    if isinstance(obj, list):
        for entry in obj:
            total += _sum_cost_amounts(entry)
        return total
    if isinstance(obj, dict):
        for key in ("amount", "total", "sum"):
            if isinstance(obj.get(key), (int, float)):
                return float(obj[key])
    return total


def refresh_metrics_cache(sm, opts: dict, state: dict, tz) -> None:
    """Holt Verbrauch/Kosten-Stats von der Spritmonitor-API (details.json
    pro Jahr + Gesamt) und schreibt den Cache fuer die Web-GUI. CO2 wird
    mit dem konfigurierten Faktor aus den API-kWh gerechnet."""
    vid, tid = opts.get("_sm_vehicle", 0), opts.get("_sm_tank", 0)
    if not vid or not tid:
        return
    years = set()
    for s in state.get("sessions", []):
        st = s.get("start_time", "")
        if st:
            try:
                years.add(datetime.fromisoformat(st.replace("Z", "+00:00")).astimezone(tz).year)
            except (ValueError, TypeError):
                pass
    factor = float(opts.get("co2_g_per_kwh", 465) or 465)
    out: dict = {"generated_at": datetime.now(tz).isoformat(), "co2_factor": factor, "years": {}}
    periods = [("all", None)] + [(str(y), y) for y in sorted(years)]
    for key, year in periods:
        params = {"sdate": f"01.01.{year}", "edate": f"31.12.{year}"} if year else {}
        try:
            det = sm._check(sm._request(f"{SM_API}/vehicle/{vid}/tank/{tid}/details.json", params))
        except (RuntimeError, urllib.error.URLError, OSError, json.JSONDecodeError):
            continue
        kwh = km = 0.0
        groups = det if isinstance(det, list) else []
        for group in groups:
            for item in (group.get("content") or []):
                unit = str(item.get("quantunit", "")) + str(item.get("consumptionunit", ""))
                if "kWh" in unit:
                    kwh = float(item.get("quantsum") or 0)
                    km = float(item.get("tripsum") or 0)
                    break
            if km:
                break
        cost = None
        try:
            dist = sm._check(sm._request(f"{SM_API}/vehicle/{vid}/costsdistribution.json", params))
            cost = _sum_cost_amounts(dist)
            if cost <= 0:
                cost = None
        except (RuntimeError, urllib.error.URLError, OSError, json.JSONDecodeError):
            cost = None
        entry = {"kwh": round(kwh, 1), "km": round(km), "co2_kg": round(kwh * factor / 1000.0, 1)}
        if cost is not None:
            entry["cost"] = round(cost, 2)
        out["years"][key] = entry
    if out["years"]:
        tmp = METRICS_CACHE_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(out, fh)
        os.replace(tmp, METRICS_CACHE_PATH)
        log(f"Metrics-Cache aktualisiert ({len(out['years'])} Zeiträume)")


def main() -> None:
    try:
        opts = load_options()
        # Lokale Konfiguration ueberschreibt die Add-on-Options (Entities, Schwellen etc.)
        opts.update(load_local_config(opts))
        state = load_state()
        tz = get_tz(opts["timezone"])

        # Quellen-Markierung fuer Altsessions nachtragen (GUI-Faerbung);
        # zuerst das falsche odo_manual alter SM-Importe korrigieren
        # (26.12.15)
        if (_migrate_odo_markers(state) or _migrate_sm_src(state)
                or _migrate_start_time_markers(state)
                or _migrate_charge_type_markers(state)):
            save_state(state)

        # Zeiten-Sync (26.12.7): Offset-Normalisierung (UTC -> lokal) und
        # echte HA-Zeiten fuer 18:00-Platzhalter, vor dem Archiv-Seed
        synced = sync_ha_times(opts, state, tz)
        if synced:
            log(f"Zeiten-Sync: {synced} Session(s) nachgezogen/normalisiert")

        # Endzeit-Konsistenz (26.12.18): Endzeit = Start + Dauer; nach
        # manuellen Zeit-/Dauer-Korrekturen ist sie berechnet und darf
        # nicht mehr als eigenstaendige HA-Messung markiert sein
        if _fix_end_time_consistency(state):
            save_state(state)
            log("Endzeit-Konsistenz: veraltete Endzeiten nachgezogen")

        # SOC aus der HA-Historie nachziehen (26.12.18, HA > SM): nur
        # Sessions, denen der Start-SOC fehlt oder deren SOC von SM ist
        soc_synced = sync_soc_from_ha(opts, state, tz)
        if soc_synced:
            save_state(state)
            log(f"SOC-Sync: {soc_synced} Session(s) auf HA-SOC gezogen")

        # Einmalige Bereinigung vorhandener zeitlicher Duplikate (z. B.
        # aus dem GUI-Sync vom 27.12.); hochgeladene Eintraege gewinnen.
        # Erst nach dem Sync: normalisierte Zeiten lassen Duplikate
        # (SM-Import-Platzhalter vs. echte HA-Session) als Ueberlappung
        # erkennen.
        if _dedupe_sessions(state):
            save_state(state)

        # Archiv-Seed (Auftrag 27.12.): alle bekannten Sessions an die
        # Web-GUI pushen, damit das SQLite-Archiv der GUI von Anfang an
        # gefuellt ist (nach Add-on-Neuinstallation = Sofort-Wiederherstellung)
        if str(opts.get("gui_push_url") or "").strip():
            _push_enqueue_all(state)
            _push_flush(opts, state)
            save_state(state)

        # Token: erst secrets-Datei, dann Options-Fallback (UI)
        secrets = load_secrets(opts)
        bearer = str(secrets.get("sm_bearer_token") or opts.get("sm_bearer_token") or "")
        app_token = str(secrets.get("sm_app_token") or opts.get("sm_app_token") or "")

        if not SUPERVISOR_TOKEN:
            log("FEHLER: SUPERVISOR_TOKEN fehlt — Add-on muss ueber den Supervisor laufen.")
            sys.exit(1)

        sm = None
        if bearer and app_token:
            sm = SpritmonitorClient(bearer, app_token)
            try:
                vid, tid = sm.resolve_vehicle_tank(opts["sm_vehicle_id"], opts["sm_tank_id"])
                opts["_sm_vehicle"], opts["_sm_tank"] = vid, tid
                # Fahrzeugdaten vom Client uebernehmen (fuer /vehicle-Endpoint)
                opts["_sm_vehicle_name"] = getattr(sm, "vehicle_name", "")
                opts["_sm_vehicle_make"] = getattr(sm, "vehicle_make", "")
                opts["_sm_vehicle_model"] = getattr(sm, "vehicle_model", "")
                opts["_sm_vehicle_image"] = getattr(sm, "vehicle_image", "")
                opts["_sm_vehicle_config"] = getattr(sm, "vehicle_config", {})
            except (RuntimeError, urllib.error.URLError, OSError, json.JSONDecodeError,
                    KeyError, ValueError) as err:
                log(f"FEHLER: Spritmonitor-Zugang nicht moeglich: {err}")
                sys.exit(1)
        else:
            log("FEHLER: sm_bearer_token fehlt. Bitte in den App-Optionen "
                "(sm_bearer_token) oder in der secrets-Datei eintragen.")
            sys.exit(1)

        # Manuelle Kosteneintraege (Versicherung, Steuer, ...) hochladen
        upload_costs(opts, state, sm)

        # Optionaler HA-seitiger Trigger fuer «Ladehistorie von
        # Spritmonitor» (Auftrag 27.12.): idempotenter Import als Thread,
        # damit der Add-on-Start nicht blockiert
        if opts.get("import_sm_on_start"):
            log("import_sm_on_start=true — SM-Import laeuft beim Start")
            threading.Thread(target=import_sm_fuelings,
                             args=(opts, state, sm, tz), daemon=True).start()

        # HTTP-API fuer die Web-GUI starten
        start_api_server(opts)

        # Historischer Abgleich (falls Zeitraum gesetzt)
        if opts["history_start"] and opts["history_end"]:
            run_history_backfill(opts, state, sm, tz)
            if opts["history_only"]:
                log("history_only=true — Add-on wird beendet (kein Live-Modus).")
                return

        log(f"Spritmonitor Connector laeuft. Poll={opts['poll_interval']}s, "
            f"Batterie={battery_capacity_kwh(opts)} kWh, Fahrzeug={opts['_sm_vehicle']}")

        # Fahrt-Backfill aus der Recorder-Historie (Auftrag 29.12.):
        # vergangene Fahrten rekonstruieren, idempotent ueber Start-Zeit.
        try:
            if backfill_trips_from_history(opts, state, tz):
                save_state(state)
        except Exception as err:  # noqa: BLE001
            log(f"WARNING: Fahrt-Backfill fehlgeschlagen: {err}")

        while True:
            try:
                completed = process_live(opts, state)
                trip_tick(opts, state, tz)
                save_state(state)
                if completed:
                    # Session in die Sessions-Liste aufnehmen (fuer GUI) —
                    # zuerst Duplikats-Check (Auftrag 27.12.): existiert
                    # derselbe Ladevorgang schon (z. B. Backfill), wird er
                    # nicht doppelt angehaengt. Unbesetzte Eintraege
                    # (pending/error) werden mit den Live-Daten ersetzt.
                    existing = _find_overlapping(state.get("sessions", []),
                                                 completed)
                    if existing is None:
                        state.setdefault("sessions", []).append(completed)
                    elif (_STATUS_PRIORITY.get(str(existing.get("status", "")), 0)
                          <= 1):
                        keep_id = existing.get("id")
                        keep_sm = existing.get("sm_id")
                        completed["id"] = keep_id
                        if keep_sm:
                            completed["sm_id"] = keep_sm
                        state["sessions"][state["sessions"].index(existing)] = completed
                    else:
                        log(f"Live: Ladevorgang existiert bereits "
                            f"(Status {existing.get('status', '?')}) — nicht doppelt angehaengt")
                    # frische Live-Session sofort ins GUI-Archiv pushen
                    _push_enqueue(state, completed)
                    _push_flush(opts, state)
                    save_state(state)
                    if opts.get("auto_upload"):
                        upload_session(opts, state, sm, tz, completed)
                # Neue Kosteneintraege in der costs-Datei nachwiegen pruefen
                upload_costs(opts, state, sm)
                # API-Kommandos verarbeiten (set_cost, delete_session, sync, upload_session)
                process_api_commands(state, sm, opts, tz)
                # Metrics-Cache fuer die Web-GUI gedrosselt erneuern
                global _last_metrics_refresh
                if time.time() - _last_metrics_refresh > METRICS_REFRESH_INTERVAL:
                    _last_metrics_refresh = time.time()
                    try:
                        refresh_metrics_cache(sm, opts, state, tz)
                    except Exception as err:  # noqa: BLE001 — Cache darf den Loop nicht stoppen
                        log(f"Metrics-Cache: {err}")
                # Periodischer GUI-Archiv-Abgleich (faengt auch Status-
                # aenderungen wie 'uploaded' und Retry fehlgeschlagener
                # Pushes auf)
                if time.time() - float(state.get("_last_push", 0)) > PUSH_INTERVAL:
                    state["_last_push"] = time.time()
                    if str(opts.get("gui_push_url") or "").strip():
                        _push_enqueue_all(state)
                        _push_flush(opts, state)
                        save_state(state)
            except Exception as err:  # noqa: BLE001 — Loop darf nie sterben
                log(f"ERROR: Unerwarteter Fehler im Zyklus: {err}")
            # Schlaf, aber sofort aufweckbar wenn ein API-Kommando eingeht
            _CMD_EVENT.wait(timeout=max(10, opts["poll_interval"]))
            _CMD_EVENT.clear()
    except Exception as err:  # noqa: BLE001 — Top-Level-Fang, damit der Fehler im Log erscheint
        import traceback
        log(f"FEHLER beim Start: {err}")
        log(traceback.format_exc())
        sys.exit(1)


if __name__ == "__main__":
    main()