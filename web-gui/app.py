#!/usr/bin/env python3
"""Spritmonitor Connector Web-GUI.

Zeigt erkannte Ladesessions, laesst den Gesamtbetrag nachtragen,
Sessions loeschen und einen historischen Sync starten.

Lauf: python app.py  (Port 8091, oder env PORT)
"""

from __future__ import annotations

import getpass
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import time
import uuid
import urllib.request
import urllib.error
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
from flask import (Flask, render_template, request, redirect, url_for, flash,
                   jsonify, make_response, send_from_directory, send_file,
                   abort, session)

import auth as auth_mod

app = Flask(__name__)


def _load_secret_key() -> str:
    """SECRET_KEY aus Env, sonst persistierte lokale Datei, sonst neu
    generieren — kein bekannter Default-Fallback mehr (Phase-A-Befund)."""
    env = os.environ.get("SECRET_KEY", "")
    if env:
        return env
    data_dir = os.environ.get("DATA_DIR", "").strip() or os.path.dirname(os.path.abspath(__file__))
    os.makedirs(data_dir, exist_ok=True)
    path = os.path.join(data_dir, ".secret_key")
    try:
        with open(path, encoding="utf-8") as fh:
            stored = fh.read().strip()
            if stored:
                return stored
    except OSError:
        pass
    key = secrets.token_hex(32)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(key)
    return key


app.secret_key = _load_secret_key()
auth_mod.init_auth(app)


@app.context_processor
def _inject_globals():
    return {"now": datetime.now(TZ), "version": get_version(), "cache_key": get_cache_key()}


@app.after_request
def security_headers(resp):
    """Bestehendes no-store fuer HTML (keine veralteten Seiten nach
    Deployments) + Sicherheitsheader; statische Assets cached lang."""
    if request.path.startswith("/static/"):
        # Kein 'immutable': Dateinamen sind nicht versioniert; der Browser
        # darf per ETag/Last-Modified revalidieren (304).
        resp.headers["Cache-Control"] = "public, max-age=86400"
    else:
        resp.headers["Cache-Control"] = "no-store, max-age=0"
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "same-origin"
    # Hinweis: 'unsafe-inline' fuer script/style ist eine bewusste
    # Uebergangsregelung (Bestand hat Inline-Skripte/Style-Attribute);
    # externe CDN-Ressourcen sind damit weiterhin vollstaendig gesperrt.
    resp.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "img-src 'self' data: https://www.spritmonitor.de; "
        "style-src 'self' 'unsafe-inline'; script-src 'self'; "
        "font-src 'self' data:; connect-src 'self'; frame-ancestors 'none'"
    )
    return resp

# Zeitzone fuer die Anzeige (Standard: Europe/Berlin)
TIMEZONE = os.environ.get("TIMEZONE", "Europe/Berlin")
try:
    TZ = ZoneInfo(TIMEZONE)
except Exception:  # noqa: BLE001
    try:
        TZ = ZoneInfo("UTC")
    except Exception:  # noqa: BLE001  (z. B. Windows ohne tzdata-Paket)
        TZ = timezone.utc

# Basiswert fuer den km-Chart ("gefahrene km seit Kauf").
# Keine hart kodierten Fahrzeugwerte: Konfiguration nur per .env
# (KM_BASE_VALUE / KM_BASE_DATE); KM_BASE_VALUE=0 oder leer deaktiviert
# den Basispunkt.
try:
    KM_BASE_VALUE = float(os.environ.get("KM_BASE_VALUE", "") or 0)
except ValueError:
    KM_BASE_VALUE = 0.0
KM_BASE_DATE = os.environ.get("KM_BASE_DATE", "") or None

# Version aus VERSION-Datei lesen (fuer Footer-Anzeige)
def get_cache_key() -> str:
    """Cache-Bust-Schluessel fuer statische Dateien: git short SHA, damit
    die Version nicht mehr fuer Cache-Busting hochgezaehlt werden muss
    (Order 25.12.). Ohne .git (z. B. Docker-Build): Fallback auf Version."""
    try:
        import subprocess
        out = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=os.path.dirname(__file__), capture_output=True, text=True, timeout=5)
        sha = out.stdout.strip()
        if out.returncode == 0 and sha:
            return sha
    except Exception:
        pass
    return get_version()


def get_version() -> str:
    try:
        with open(os.path.join(os.path.dirname(__file__), "VERSION"), encoding="utf-8") as fh:
            return fh.read().strip()
    except OSError:
        return "unbekannt"


def dur_parts(minutes: float) -> dict:
    """Zerlegt eine Dauer in Minuten fuer die GUI-Anzeige.

    Liefert {'main': '2 h 25 min', 'secs': '44 s'} — Sekunden leer,
    wenn keine uebrig sind. Spritmonitor herself erhaelt unveraendert
    die ganzzahlige Minutenangabe (charging_duration).
    """
    try:
        minutes = float(minutes)
    except (TypeError, ValueError):
        minutes = 0.0
    h = int(minutes // 60)
    m = int(minutes % 60)
    s = int(round((minutes * 60) % 60))
    if s == 60:
        s = 0
        m += 1
        if m == 60:
            m = 0
            h += 1
    main: list[str] = []
    if h:
        main.append(f"{h} h")
    if m or h:
        main.append(f"{m} min")
    if not main:
        main.append(f"{s} s")
    return {"main": " ".join(main), "secs": f"{s} s" if s else ""}


def to_local(iso_str: str) -> str:
    """Konvertiert eine ISO-Zeit (UTC oder mit Offset) in die lokale Zeitzone."""
    if not iso_str:
        return ""
    try:
        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(TZ).strftime("%d.%m.%Y %H:%M")
    except (ValueError, TypeError):
        return iso_str

# Connector-API-Konfiguration (aus Umgebung oder Secrets-Datei)
CONNECTOR_URL = os.environ.get("CONNECTOR_URL", "http://host.docker.internal:8091")
CONNECTOR_TOKEN = os.environ.get("CONNECTOR_TOKEN", "")


def _build_mock_sessions() -> list[dict]:
    """Fiktive Beispieldaten fuer den Dev-Mock-Modus (GUI_MOCK=1)."""
    sessions: list[dict] = []
    odo = 12000.0
    base = datetime(2025, 3, 5, 8, 0, tzinfo=timezone.utc)
    statuses = ["uploaded"] * 10 + ["cost_set", "pending", "uploaded", "pending"]
    stations = ["Home", "Electra", "EnBW", "Aldi Nord", "Shell", "Lidl",
                "Mercedes", "Ionity", "Home", "Kaufland", "Freshmile",
                "Home", "Tesla", "Esso"]
    for i in range(14):
        dt = base + timedelta(days=27 * i)
        odo += 350 + (i % 5) * 120
        kwh = round(38 + (i * 7) % 25, 1)
        dur = 45 + (i * 13) % 90
        cost = round(kwh * (0.35 + (i % 4) * 0.03), 2) if i % 5 else 0.0
        sessions.append({
            "id": f"mock{i:02d}",
            "start_time": dt.isoformat(),
            "kwh": kwh,
            "duration_minutes": dur,
            "avg_power_kw": round(kwh / (dur / 60), 1),
            "total_cost": cost,
            "start_soc": 10 + (i * 5) % 20,
            "end_soc": 80 + (i * 3) % 15,
            "charge_type": "dc" if i % 3 == 0 else "ac",
            "charge_type_manual": False,
            "stationname": stations[i],
            "note": "" if i % 4 else "Ladung unterwegs",
            "status": statuses[i],
            "start_odometer": odo - 400,
            "end_odometer": odo,
        })
    sessions.reverse()
    return sessions


MOCK_SESSIONS = _build_mock_sessions()
# Config-Keys wie echte getconfig.json (Stand 25.12.2026, Fahrzeug 1777912):
# constyear, modelname, fuelconfiguration (5=Elektro), catalogmileage, tankvolume
MOCK_VEHICLE = {"id": 1777912, "name": "EN-BW 33E", "make": "Mercedes-Benz",
                "model": "CLA-Klasse (Mock)", "image_url": "",
                "config": {"modelname": "350 EQ 4Matic", "signcity": "EN",
                           "signrest": "BW  33E", "country": "D", "constyear": 2026,
                           "power": 354, "tankvolume": "85.0", "transmission": 2,
                           "fuelconfiguration": 5, "catalogmileage": "16.9"}}


def compute_km_per_charge(sessions: list[dict]) -> dict:
    """Gefahrene km pro Ladung: Odometer-Delta aufeinanderfolgender
    Sessions (Basispunkt aus KM_BASE_VALUE/KM_BASE_DATE wenn gesetzt).
    Liefert Liste, Gesamt, Durchschnitt und Summen pro Jahr (neues
    Feature, Freigabe 24.12.2026)."""
    asc = sorted((s for s in sessions if s.get("start_time")),
                 key=lambda s: s["start_time"])
    points: list[tuple[str, float]] = []
    if KM_BASE_VALUE > 0 and KM_BASE_DATE:
        try:
            points.append((KM_BASE_DATE, float(KM_BASE_VALUE)))
        except ValueError:
            pass
    for s in asc:
        odo = s.get("start_odometer") or s.get("end_odometer")
        if odo:
            points.append((s["start_time"][:10], float(odo)))
    per: list[dict] = []
    for (_d0, o0), (d1, o1) in zip(points, points[1:]):
        delta = o1 - o0
        if 0 < delta < 2000:
            per.append({"date": d1, "km": round(delta), "year": d1[:4]})
    total = sum(p["km"] for p in per)
    by_year: dict[str, int] = {}
    for p in per:
        by_year[p["year"]] = by_year.get(p["year"], 0) + p["km"]
    return {"per": per, "total": total,
            "avg": round(total / len(per), 1) if per else 0.0,
            "years": sorted(by_year, reverse=True), "by_year": by_year}


# Dev-only Mock-Modus (GUI_MOCK=1): Beispieldaten ohne laufenden Connector,
# fuer lokale Tests/Demos. Nicht produktiv aktiv (Env fehlt = echte API).
MOCK = os.environ.get("GUI_MOCK", "") == "1"
_MOCK_NONCE: dict[str, str] = {}


def mock_response(path: str, method: str, payload: dict | None) -> dict:
    if path == "/sessions":
        return {"sessions": MOCK_SESSIONS}
    if path == "/vehicle":
        return MOCK_VEHICLE
    if path == "/command":
        _MOCK_NONCE["nonce"] = (payload or {}).get("nonce", uuid.uuid4().hex)
        return {"status": "queued"}
    if path == "/command_result":
        return {"nonce": _MOCK_NONCE.get("nonce"), "status": "ok",
                "message": "mock"}
    return {"error": "mock: unbekannter Pfad"}


def api_request(path: str, method: str = "GET", payload: dict | None = None) -> dict:
    """Sendet eine Anfrage an die Connector-API.

    Der Connector (HA Add-on) lauscht auf Port 8091 und erwartet POST-Kommandos
    unter /command (nicht /api/command).
    """
    if MOCK:
        return mock_response(path, method, payload)
    url = f"{CONNECTOR_URL}{path}"
    headers = {"Content-Type": "application/json"}
    if CONNECTOR_TOKEN:
        headers["Authorization"] = f"Bearer {CONNECTOR_TOKEN}"

    data = json.dumps(payload).encode() if payload else None
    req = urllib.request.Request(url, data=data, headers=headers, method=method)

    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as err:
        return {"error": f"HTTP {err.code}: {err.reason}"}
    except Exception as err:  # noqa: BLE001
        return {"error": str(err)}


def _serve_js(template_name: str):
    """JS-Templates enthalten Jinja-Platzhalter (Serverdaten-Injektion) und
    werden deshalb gerendert statt als statische Dateien ausgeliefert
    (CSP: script-src 'self' ohne unsafe-inline)."""
    resp = make_response(render_template(template_name, **_index_context()))
    resp.headers["Content-Type"] = "application/javascript; charset=utf-8"
    resp.headers["Cache-Control"] = "public, max-age=86400"
    return resp


@app.route("/js/app-common.js")
def app_common_js():
    """Gemeinsame Skripte fuer Uebersicht UND Ladesessions-Seite
    (Theme, Pagination, Ajax-Save, Wiring) — alle Elemente optional."""
    return _serve_js("js/app-common.js")


@app.route("/js/app-index.js")
def app_index_js():
    """Uebersicht-spezifische Skripte (Charts, Top-5, km-Auswertung)."""
    return _serve_js("js/app-index.js")


METRICS_CACHE_PATH = os.environ.get("METRICS_CACHE", "/data/.config/metrics_cache.json")


def _de_num(x: float, dec: int = 0) -> str:
    """Deutsche Zahlformatierung (1.234,56) fuer die Kennzahlen."""
    return f"{x:,.{dec}f}".replace(",", "\x00").replace(".", ",").replace("\x00", ".")


def _local_metrics(sessions: list, km_points: list, years: list, co2_factor: float) -> dict:
    """Kennzahlen pro 100 km aus der lokalen DB: Summen pro Jahr + Gesamt,
    km aus den Odometer-Segmenten (Basispunkt zaehlt mit)."""
    metrics: dict = {}

    def _acc(key):
        return metrics.setdefault(key, {"kwh": 0.0, "cost": 0.0, "km": 0.0})

    for y in years:
        _acc(str(y))
    _acc("all")
    for s in sessions:
        st = s.get("start_time", "")
        try:
            y = str(datetime.fromisoformat(st.replace("Z", "+00:00")).astimezone(TZ).year)
        except (ValueError, TypeError):
            continue
        if y not in metrics:
            continue
        metrics[y]["kwh"] += s.get("kwh") or 0
        metrics[y]["cost"] += s.get("total_cost") or 0
        metrics["all"]["kwh"] += s.get("kwh") or 0
        metrics["all"]["cost"] += s.get("total_cost") or 0
    for a, b in zip(km_points, km_points[1:]):
        try:
            dtb = datetime.fromisoformat(b["ts"].replace("Z", "+00:00"))
            if dtb.tzinfo is None:
                dtb = dtb.replace(tzinfo=TZ)
            y = str(dtb.astimezone(TZ).year)
        except (ValueError, TypeError):
            continue
        delta = max(0.0, float(b["odo"]) - float(a["odo"]))
        if y in metrics:
            metrics[y]["km"] += delta
        metrics["all"]["km"] += delta
    for m in metrics.values():
        m["co2_kg"] = m["kwh"] * co2_factor / 1000.0
    return metrics


def load_metrics_cache() -> dict | None:
    """Metrics-Cache des Connectors (Stats von der Spritmonitor-API)."""
    try:
        with open(METRICS_CACHE_PATH, encoding="utf-8") as fh:
            cache = json.load(fh)
        years = cache.get("years") or {}
        return years or None
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        return None


def build_metrics(sessions: list, km_points: list, years: list, co2_factor: float) -> tuple:
    """Kombiniert den Connector-Cache (API-Stats) mit der lokalen Rechnung:
    kwh/km bevorzugen den Cache, Kosten/CO2 fallen auf lokal zurueck, wenn
    der Cache sie nicht liefert. Returned (metrics, years)."""
    local = _local_metrics(sessions, km_points, years, co2_factor)
    cache = load_metrics_cache()
    metrics = local
    if cache:
        metrics = {}
        for k, m in cache.items():
            lm = local.get(k) or local.get("all") or {"kwh": 0.0, "cost": 0.0, "km": 0.0, "co2_kg": 0.0}
            cost = m.get("cost")
            co2 = m.get("co2_kg")
            metrics[str(k)] = {
                "kwh": float(m.get("kwh") or 0),
                "km": float(m.get("km") or 0),
                "cost": float(cost) if cost is not None else lm["cost"],
                "co2_kg": float(co2) if co2 is not None else lm["co2_kg"],
            }
    for m in metrics.values():
        km = m["km"]
        if km > 0:
            m["d"] = {
                "verbrauch": _de_num(m["kwh"] / km * 100, 2),
                "co2": _de_num(m["co2_kg"] * 1000 / km, 0),
                "kosten": _de_num(m["cost"] / km * 100, 2),
                "verbrauch_base": f"{_de_num(km)} km · {_de_num(m['kwh'], 1)} kWh",
                "co2_base": f"{_de_num(km)} km · {_de_num(m['co2_kg'], 1)} kg",
                "kosten_base": f"{_de_num(km)} km · {_de_num(m['cost'], 2)} €",
            }
        else:
            m["d"] = {"verbrauch": "—", "co2": "—", "kosten": "—",
                      "verbrauch_base": "keine km-Werte", "co2_base": "keine km-Werte",
                      "kosten_base": "keine km-Werte"}
    years_out = sorted((int(k) for k in metrics if k != "all"), reverse=True)
    return metrics, years_out


# ---------------------------------------------------------------------------
# Kennzeichen-PNG ueber den vendorierten Generator (Node-CLI, third_party/)
#
# Das Add-on-Image enthaelt ein vorgebautes Plate-CLI (Dockerfile, Stage 1).
# Fehlt Node/CLI, oder laesst sich der Name nicht parsen, faellt die GUI auf
# die reine SVG-Replike zurueck (templates/partials/_vehicle.html) — ohne
# jede externe Abhaengigkeit. Upstream:
# https://github.com/niklaswa/license-plate-generator
# Lizenz: PolyForm Noncommercial 1.0.0 (third_party/.../LICENSE + VENDOR.md)
# ---------------------------------------------------------------------------
PLATE_CLI_PATH = os.environ.get("PLATE_CLI_PATH", "/opt/plate-cli/index.mjs")
PLATE_CACHE_DIR = os.environ.get("PLATE_CACHE_DIR", "/data/.config")
PLATE_RENDER = os.environ.get("PLATE_RENDER", "auto").lower()  # auto | off


def _plate_args(name: str) -> list:
    """Bildet einen Namen wie 'EN-BW 33E' auf D-CLI-Argumente ab.

    Land D akzeptiert keinen Freitext: upstream cli/settings.ts validiert je
    Feld (city code / letters / numbers / suffix). Bei Parsing-Fehlern leer —
    dann greift die SVG-Replike.
    """
    toks = [t for t in re.split(r"[-·\s]+", (name or "").strip().upper()) if t]
    if not 2 <= len(toks) <= 3:
        return []
    code, *rest = toks
    if not re.fullmatch(r"[A-ZÄÖÜ]{1,4}", code):
        return []
    if len(rest) == 1:  # 'EN 33E': D-Platten brauchen Buchstaben
        return []
    letters, numbers = rest[0], rest[1]
    m = re.fullmatch(r"(\d{1,3})([EH]?)", numbers)
    if not m or not re.fullmatch(r"[A-ZÄÖÜ]{1,3}", letters):
        return []
    digits, suffix = m.groups()
    args = ["-c", "D", "--city-code", code, "--letters", letters, "--numbers", digits]
    if suffix:
        args += ["--suffix", suffix]
    return args


def plate_image_url(name: str):
    """URL des gerenderten Plate-PNG oder None (→ SVG-Fallback).

    Pro Name einmal gerendert und in PLATE_CACHE_DIR zwischengespeichert;
    erneuert sich nur bei Namenswechsel. Fehler (fehlendes Node, CLI-Abbruch,
    Timeout) sind harmlos: Log + Fallback.
    """
    if PLATE_RENDER != "auto" or not name:
        return None
    if not os.path.exists(PLATE_CLI_PATH) or shutil.which("node") is None:
        return None
    args = _plate_args(name)
    if not args:
        return None
    key = hashlib.sha1(name.encode("utf-8")).hexdigest()[:12]
    filename = f"plate-{key}.png"
    path = os.path.join(PLATE_CACHE_DIR, filename)
    if not os.path.exists(path):
        os.makedirs(PLATE_CACHE_DIR, exist_ok=True)
        tmp = path + ".tmp.png"
        try:
            subprocess.run(
                ["node", PLATE_CLI_PATH, *args, "-o", tmp, "--scale", "2"],
                capture_output=True, timeout=30, check=True,
            )
            os.replace(tmp, path)
        except (subprocess.SubprocessError, OSError) as exc:
            app.logger.warning("Plate-Rendering fehlgeschlagen (%s): %s", name, exc)
            return None
    return url_for("plate_image", key=key)


@app.route("/plate/<key>.png")
def plate_image(key: str):
    """Gerendertes Plate-PNG aus dem Cache (strenges Namensmuster, kein
    Path-Traversal). URL: /plate/<12-stellig-hash>.png, Datei: plate-<hash>.png"""
    if not re.fullmatch(r"[0-9a-f]{12}", key):
        abort(404)
    return send_from_directory(PLATE_CACHE_DIR, f"plate-{key}.png", max_age=86400)


def _index_context():
    """Kontextdaten fuer die Uebersicht (HTML und gerendertes app-a.js)."""
    result = api_request("/sessions")
    if "error" in result:
        flash(f"Fehler beim Laden der Sessions: {result['error']}", "error")
        sessions = []
    else:
        sessions = result.get("sessions", [])

    # Fahrzeugdaten vom Connector holen (Name/Kennzeichen/Bild)
    vehicle = api_request("/vehicle")
    if "error" in vehicle:
        vehicle = {}

    # Neueste zuerst
    sessions.sort(key=lambda s: s.get("start_time", ""), reverse=True)

    # Verfuegbare Jahre fuer den Kosten-Dropdown (aus Session-Zeitstempeln)
    years = set()
    for s in sessions:
        st = s.get("start_time", "")
        if st:
            try:
                dt = datetime.fromisoformat(st.replace("Z", "+00:00"))
                years.add(dt.astimezone(TZ).year)
            except (ValueError, TypeError):
                pass
    years = sorted(years, reverse=True)

    # Datenpunkte fuer den km-Chart ("gefahrene km seit Kauf"):
    # Basispunkt (Kauf) + Odometer-Werte aus allen Sessions mit
    # gueltigem km-Stand (0/leer = Sensorwert fehlte, wird uebersprungen).
    km_points: list[dict] = []
    km_base_label = ""
    base_point = None
    if KM_BASE_VALUE > 0 and KM_BASE_DATE:
        try:
            base_dt = datetime.strptime(KM_BASE_DATE, "%Y-%m-%d").replace(tzinfo=TZ)
            base_point = {"ts": base_dt.isoformat(), "odo": KM_BASE_VALUE}
            km_base_label = base_dt.strftime("%d.%m.%Y")
        except ValueError:
            pass
    session_dates: set[str] = set()
    for s in sessions:
        odo = s.get("start_odometer") or s.get("end_odometer") or 0
        st = s.get("start_time", "")
        if st and odo and odo > 0:
            session_dates.add(st[:10])
            km_points.append({"ts": st, "odo": float(odo)})
    # Basispunkt nur ergaenzen, wenn es an diesem Tag keine Session gibt
    # (sonst zwei Punkte mit demselben Datum im Chart)
    if base_point and base_point["ts"][:10] not in session_dates:
        km_points.append(base_point)
    km_points.sort(key=lambda p: p["ts"])

    # Nur Jahre mit echten km-Werten im Dropdown (wie beim Kosten-Filter)
    km_years = set()
    for p in km_points:
        try:
            dt = datetime.fromisoformat(p["ts"].replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=TZ)
            km_years.add(dt.astimezone(TZ).year)
        except (ValueError, TypeError):
            pass
    km_years = sorted(km_years, reverse=True)

    # Gesamtsummen auch im View-Context verfuegbar (Inline-Skripte im
    # Scripts-Block brauchen sie; includes teilen ihre {% set %} nicht)
    total_kwh = sum(s.get("kwh") or 0 for s in sessions)
    total_cost = sum(s.get("total_cost") or 0 for s in sessions)
    total_sessions = len(sessions)

    co2_factor = float(os.environ.get("CO2_G_PER_KWH", "465"))
    metrics, metrics_years = build_metrics(sessions, km_points, years, co2_factor)

    return dict(
        sessions=sessions, now=datetime.now(TZ),
        total_kwh=total_kwh, total_cost=total_cost,
        total_sessions=total_sessions,
        to_local=to_local, vehicle=vehicle, years=years,
        dur_parts=dur_parts, version=get_version(),
        station_logo=station_logo,
        km_points=km_points, km_years=km_years,
        km_base_value=KM_BASE_VALUE, km_base_label=km_base_label,
        km_per_charge=compute_km_per_charge(sessions),
        metrics=metrics, metrics_years=metrics_years,
        co2_factor=co2_factor,
        plate_png_url=plate_image_url(vehicle.get("name", "")),
        custom_photo_url=url_for("vehicle_photo") if _vehicle_photo_path() else None)


@app.route("/")
def index():
    """Uebersicht: Fahrzeug, Kennzahlen, Charts, km-Auswertung."""
    return render_template("index.html", **_index_context())


@app.route("/sessions")
def sessions_page():
    """Separate Seite fuer Ladesessions + Upload/Sync (Auftrag 24.12.)."""
    return render_template("sessions_page.html", **_index_context())


def parse_float(value, default: float = 0.0) -> float:
    """Parst eine Zahl aus einem Formularfeld — deutschliches Komma
    (50,7) wird als Punkt interpretiert."""
    try:
        return float(str(value if value is not None else "").replace(",", ".") or default)
    except (TypeError, ValueError):
        return default


def send_command_and_wait(payload: dict, timeout_s: int = 20) -> dict:
    """Sendet ein Kommando an den Connector und wartet auf das ECHTE
    Ergebnis (Connector validiert erst im Hauptloop — ein "queued" ohne
    Ergebnis-Pollingblendet spaetere Ablehnungen ueber!).

    Liefert das Ergebnis-Objekt; bei Zeitueberschreitung
    {"status": "pending"}.
    """
    nonce = uuid.uuid4().hex
    payload = dict(payload)
    payload["nonce"] = nonce
    result = api_request("/command", method="POST", payload=payload)
    if result.get("status") != "queued":
        return {"status": "error", "message": result.get("error", "unbekannt")}
    outcome: dict = {"status": "pending"}
    for _ in range(timeout_s):
        time.sleep(1)
        outcome = api_request("/command_result")
        if outcome.get("nonce") == nonce:
            return outcome
    return outcome


def wants_json() -> bool:
    """True, wenn der Aufrufer per fetch/JS kommt (AJAX) — dann wird das
    Connector-Ergebnis als JSON zurueckgegeben statt per Redirect+Flash."""
    return (request.headers.get("X-Requested-With") == "XMLHttpRequest"
            or "application/json" in (request.headers.get("Accept") or ""))


@app.route("/session/<session_id>/cost", methods=["POST"])
def set_cost(session_id):
    """Setzt den Gesamtbetrag fuer eine Session."""
    cost = parse_float(request.form.get("cost", 0))
    note = request.form.get("note", "")

    outcome = send_command_and_wait({
        "action": "set_cost",
        "session_id": session_id,
        "cost": cost,
        "note": note,
    })

    if wants_json():
        return jsonify(outcome)
    if outcome.get("status") == "ok":
        flash(f"Kosten fuer Session {session_id} gesetzt: {cost:.2f} EUR", "success")
    else:
        flash(f"Fehler: {outcome.get('message', outcome.get('status', 'unbekannt'))}", "error")

    return redirect(url_for("index"))


@app.route("/session/<session_id>/odometer", methods=["POST"])
def set_odometer(session_id):
    """Setzt den km-Stand fuer eine Session (nur Web-GUI-Chart,
    kein Feld auf Spritmonitor)."""
    odo = parse_float(request.form.get("odometer", 0) or 0)

    outcome = send_command_and_wait({
        "action": "set_odometer",
        "session_id": session_id,
        "odometer": odo,
        "odo_manual": True,
    })

    if wants_json():
        return jsonify(outcome)
    if outcome.get("status") == "ok":
        flash(f"km-Stand für Session {session_id} gesetzt", "success")
    else:
        flash(f"Fehler: {outcome.get('message', outcome.get('status', 'unbekannt'))}", "error")

    return redirect(url_for("index"))


@app.route("/session/<session_id>/charge_type", methods=["POST"])
def set_charge_type(session_id):
    """Setzt den Ladetyp (AC/DC) manuell fuer eine Session; die manuelle
    Wahl wird beim Import nicht ueberschrieben."""
    ctype = request.form.get("charge_type", "")

    outcome = send_command_and_wait({
        "action": "set_charge_type",
        "session_id": session_id,
        "charge_type": ctype,
    })

    if wants_json():
        return jsonify(outcome)
    if outcome.get("status") == "ok":
        flash(f"Ladetyp für Session {session_id} gesetzt: {ctype.upper()}", "success")
    else:
        flash(f"Fehler: {outcome.get('message', outcome.get('status', 'unbekannt'))}", "error")

    return redirect(url_for("index"))


@app.route("/session/<session_id>/soc", methods=["POST"])
def set_soc(session_id):
    """Setzt Start- und Ziel-SOC fuer eine Session. Der Ziel-SOC wird
    beim Upload nach Spritmonitor als `percent` mitgesendet."""
    soc = request.form.get("start_soc", "")
    end_soc = request.form.get("end_soc", "")

    outcome = send_command_and_wait({
        "action": "set_soc",
        "session_id": session_id,
        "start_soc": soc,
        "end_soc": end_soc,
    })

    if wants_json():
        return jsonify(outcome)
    if outcome.get("status") == "ok":
        flash(f"SOC für Session {session_id} gesetzt", "success")
    else:
        flash(f"Fehler: {outcome.get('message', outcome.get('status', 'unbekannt'))}", "error")

    return redirect(url_for("index"))


# Anbieter -> Domain fuer die Logo-Anzeige (Google-Favicon-Service).
# Nur sicher bekannte Domains; unbekannte Anbieter bekommen kein Logo.
STATION_LOGOS = {
    "enbw": "enbw.de",
    "aldi nord": "aldi-nord.de",
    "aldi": "aldi-nord.de",
    "kaufland": "kaufland.de",
    "lidl": "lidl.de",
    "electra": "go-electra.com",
    "freshmile": "freshmile.com",
    "allego": "allego.eu",
    "ionity": "ionity.eu",
    "fastned": "fastned.nl",
    "tesla": "tesla.com",
    "aral": "aral-pulse.de",
    "shell": "shell.de",
    "esso": "esso.de",
    "total": "totalenergies.de",
    "atu": "atu.de",
    "eneo": "eneo.com",
    "ewe": "ewe.de",
    "mercedes": "mercedes-benz.de",
}


STATION_LOGO_DIR = "station-logos"


def station_logo(name: str) -> str:
    """Original-Anbieter-Icons, self-hosted (static/vendor/station-logos,
    einmalig lokal abgelegt — kein Google-Favicon-Service mehr, DSGVO/
    Supply-Chain wie Phase C). Unbekannte Anbieter oder fehlende Datei
    liefern "" — die Karte zeigt dann das lokale Initialen-Badge."""
    key = (name or "").strip().lower()
    domain = STATION_LOGOS.get(key)
    if not domain:
        for known, dom in STATION_LOGOS.items():
            if known in key:
                domain = dom
                break
    if not domain:
        return ""
    path = os.path.join(os.path.dirname(__file__), "static", "vendor",
                        STATION_LOGO_DIR, f"{domain}.png")
    if not os.path.exists(path):
        return ""
    return url_for("static", filename=f"vendor/{STATION_LOGO_DIR}/{domain}.png")


@app.route("/session/<session_id>/duration", methods=["POST"])
def set_duration(session_id):
    """Setzt die Ladedauer fuer eine Session (Minuten oder H:MM).
    Rein lokale Korrektur; wird nur beim Upload als charging_duration
    an Spritmonitor gesendet."""
    dur = request.form.get("duration", "")

    outcome = send_command_and_wait({
        "action": "set_duration",
        "session_id": session_id,
        "duration": dur,
    })

    if wants_json():
        return jsonify(outcome)
    if outcome.get("status") == "ok":
        flash(f"Ladedauer für Session {session_id} gesetzt", "success")
    else:
        flash(f"Fehler: {outcome.get('message', outcome.get('status', 'unbekannt'))}", "error")
    return redirect(url_for("index"))


@app.route("/session/<session_id>/reset_changed", methods=["POST"])
def reset_changed(session_id):
    """Setzt den 'changed'-Status einer Session zurueck auf 'uploaded'
    (Aenderungs-Warnung verwerfen; die Werte bleiben erhalten)."""
    outcome = send_command_and_wait({
        "action": "reset_changed",
        "session_id": session_id,
    })

    if wants_json():
        return jsonify(outcome)
    if outcome.get("status") == "ok":
        flash(f"Änderung für Session {session_id} zurückgesetzt", "success")
    else:
        flash(f"Fehler: {outcome.get('message', outcome.get('status', 'unbekannt'))}", "error")
    return redirect(url_for("index"))


@app.route("/session/<session_id>/station", methods=["POST"])
def set_station(session_id):
    """Setzt den Anbieter / die Ladesaeule fuer eine Session (lokales
    Feld; wird beim Upload als stationname an Spritmonitor gesendet)."""
    name = request.form.get("stationname", "")

    outcome = send_command_and_wait({
        "action": "set_station",
        "session_id": session_id,
        "stationname": name,
    })

    if wants_json():
        return jsonify(outcome)
    if outcome.get("status") == "ok":
        flash(f"Anbieter für Session {session_id} gesetzt", "success")
    else:
        flash(f"Fehler: {outcome.get('message', outcome.get('status', 'unbekannt'))}", "error")
    return redirect(url_for("index"))


@app.route("/session/<session_id>/upload", methods=["POST"])
def upload_session(session_id):
    """Uebertraegt eine Session mit ECHTEN Werten (kWh, Preis) zu Spritmonitor.

    Der Connector erstellt den Eintrag dabei einmalig mit diesen Werten —
    ein Update bestehender Eintraege gibt es in der API nicht.
    """
    kwh = parse_float(request.form.get("kwh", 0) or 0)
    price = parse_float(request.form.get("price", 0) or 0)
    note = request.form.get("note", "")
    stationname = request.form.get("stationname", "")
    outcome = send_command_and_wait({
        "action": "upload_session",
        "session_id": session_id,
        "kwh": kwh,
        "price": price,
        "note": note,
        "stationname": stationname,
    })
    if outcome.get("status") == "uploaded":
        flash(f"Session {session_id} zu Spritmonitor übertragen: "
              f"{kwh:.2f} kWh, {price:.2f} EUR", "success")
    else:
        flash(f"Übertragung fehlgeschlagen: "
              f"{outcome.get('message', outcome.get('status', 'unbekannt'))}", "error")
    return redirect(url_for("index"))


@app.route("/upload_all", methods=["POST"])
def upload_all():
    """Uebertraegt mehrere Sessions in einem Rutsch zu Spritmonitor.

    Pro Karte werden die eingetragenen Werte (kwh, price, stationname,
    note) einzeln als upload_session-Kommando gesendet; fuer jede Karte
    wird auf das Connector-Ergebnis gewartet, bis alle durch sind.
    """
    ids = request.form.getlist("session_id")
    kwhs = request.form.getlist("kwh")
    prices = request.form.getlist("price")
    stations = request.form.getlist("stationname")
    notes = request.form.getlist("note")
    ok = 0
    failed: list[str] = []
    for i, sid in enumerate(ids):
        if i >= len(kwhs) or i >= len(prices):
            failed.append(f"{sid}: ungueltige Werte")
            continue
        kwh = parse_float(kwhs[i])
        price = parse_float(prices[i])
        if kwh <= 0:
            failed.append(f"{sid}: keine gueltige kWh-Menge")
            continue
        outcome = send_command_and_wait({
            "action": "upload_session",
            "session_id": sid,
            "kwh": kwh,
            "price": price,
            "note": notes[i] if i < len(notes) else "",
            "stationname": stations[i] if i < len(stations) else "",
        })
        if outcome.get("status") == "uploaded":
            ok += 1
        else:
            failed.append(f"{sid}: {outcome.get('message', outcome.get('status', 'unbekannt'))}")
    if ok:
        flash(f"{ok} Session(s) zu Spritmonitor übertragen", "success")
    if failed:
        flash(f"Fehler bei {len(failed)} Session(s): " + "; ".join(failed), "error")
    if not ok and not failed:
        flash("Keine Sessions zum Übertragen übermittelt", "error")
    return redirect(url_for("index"))


@app.route("/session/<session_id>/delete", methods=["POST"])
def delete_session(session_id):
    """Loescht eine Session aus der Liste."""
    result = api_request("/command", method="POST", payload={
        "action": "delete_session",
        "session_id": session_id,
    })

    if result.get("status") == "queued":
        flash(f"Session {session_id} geloescht", "success")
    else:
        flash(f"Fehler: {result.get('error', 'unbekannt')}", "error")

    return redirect(url_for("index"))


@app.route("/import_last", methods=["POST"])
def import_last():
    """Holt die letzte(n) Ladung aus der HA-History in die GUIliste
    (ohne Upload zu Spritmonitor)."""
    days = request.form.get("days", "7")

    result = api_request("/command", method="POST", payload={
        "action": "import_last",
        "days": days,
    })

    if result.get("status") == "queued":
        flash(f"Import der letzten Ladungen ({days} Tage) gestartet", "success")
    else:
        flash(f"Fehler: {result.get('error', 'unbekannt')}", "error")

    return redirect(url_for("index"))


@app.route("/import_sm", methods=["POST"])
def import_sm():
    """Holt Ladeeinträge von Spritmonitor in die GUIliste."""
    result = api_request("/command", method="POST", payload={
        "action": "import_sm",
    })

    if result.get("status") == "queued":
        flash("Import der Ladeeinträge von Spritmonitor gestartet", "success")
    else:
        flash(f"Fehler: {result.get('error', 'unbekannt')}", "error")

    return redirect(url_for("index"))


@app.route("/sync", methods=["POST"])
def sync():
    """Startet einen historischen Sync fuer einen Zeitraum."""
    start = request.form.get("start", "")
    end = request.form.get("end", "")

    result = api_request("/command", method="POST", payload={
        "action": "sync",
        "start": start,
        "end": end,
    })

    if result.get("status") == "queued":
        flash(f"Sync gestartet: {start} bis {end}", "success")
    else:
        flash(f"Fehler: {result.get('error', 'unbekannt')}", "error")

    return redirect(url_for("index"))


# ---------- Einstellungen: Fahrzeugfoto + Passwort (Auftrag 25.12.) ----------

DATA_DIR = os.environ.get("DATA_DIR", "").strip() or os.path.dirname(os.path.abspath(__file__))
PHOTO_EXTS = ("jpg", "jpeg", "png", "webp")
PHOTO_MAX_BYTES = 8 * 1024 * 1024


def _vehicle_photo_path() -> str | None:
    """Eigenes Fahrzeugfoto aus dem State-Verzeichnis (Volume ueberlebt
    Rebuilds), sonst None."""
    for ext in PHOTO_EXTS:
        p = os.path.join(DATA_DIR, f"vehicle-photo.{ext}")
        if os.path.isfile(p):
            return p
    return None


def _remove_vehicle_photos() -> None:
    for ext in PHOTO_EXTS:
        try:
            os.remove(os.path.join(DATA_DIR, f"vehicle-photo.{ext}"))
        except OSError:
            pass


@app.route("/vehicle-photo")
def vehicle_photo():
    p = _vehicle_photo_path()
    if not p:
        abort(404)
    # no-store: nach einem Upload muss das neue Foto sofort sichtbar sein
    resp = send_file(p)
    resp.headers["Cache-Control"] = "no-store"
    return resp


@app.route("/settings")
def settings_page():
    """Seite fuer Fahrzeugfoto-Upload und Passwort-Verwaltung (Menuepunkt)."""
    return render_template(
        "settings.html",
        custom_photo_url=url_for("vehicle_photo") if _vehicle_photo_path() else None)


@app.route("/settings/photo", methods=["POST"])
def settings_photo():
    f = request.files.get("photo")
    if not f or not f.filename:
        flash("Keine Datei gewählt.", "error")
    else:
        ext = f.filename.rsplit(".", 1)[-1].lower() if "." in f.filename else ""
        if ext not in PHOTO_EXTS:
            flash("Nur JPG, PNG oder WebP erlaubt.", "error")
        else:
            data = f.read()
            if not data:
                flash("Datei ist leer.", "error")
            elif len(data) > PHOTO_MAX_BYTES:
                flash("Datei zu gross (max. 8 MB).", "error")
            else:
                _remove_vehicle_photos()
                with open(os.path.join(DATA_DIR, f"vehicle-photo.{ext}"), "wb") as fh:
                    fh.write(data)
                flash("Eigenes Fahrzeugfoto übernommen.", "success")
    return redirect(url_for("settings_page"))


@app.route("/settings/photo/delete", methods=["POST"])
def settings_photo_delete():
    _remove_vehicle_photos()
    flash("Eigenes Fahrzeugfoto entfernt — wieder Spritmonitor-Bild.", "success")
    return redirect(url_for("settings_page"))


@app.route("/settings/password", methods=["POST"])
def settings_password():
    """Passwort festlegen (LAN-Modus) oder ändern (Login-Modus, altes
    Passwort noetig). Danach bleibt die Sitzung eingeloggt."""
    pw1 = request.form.get("pw1", "")
    pw2 = request.form.get("pw2", "")
    had = auth_mod.password_set()
    if had and not auth_mod.verify_password(request.form.get("current", "")):
        flash("Aktuelles Passwort ist falsch.", "error")
        return redirect(url_for("settings_page"))
    if pw1 != pw2:
        flash("Passwörter ungleich.", "error")
        return redirect(url_for("settings_page"))
    policy_err = auth_mod.password_policy_error(pw1)
    if policy_err:
        flash(f"Passwort-Regeln (BSI): {policy_err}", "error")
        return redirect(url_for("settings_page"))
    auth_mod.set_password(pw1)
    session["auth_ok"] = True
    flash("Passwort geändert." if had else
          "Passwort festgelegt — Login ab sofort Pflicht.", "success")
    return redirect(url_for("settings_page"))


if __name__ == "__main__":
    if "--set-password" in sys.argv:
        pw1 = getpass.getpass("Neues Passwort: ")
        pw2 = getpass.getpass("Passwort wiederholen: ")
        if pw1 != pw2:
            print("Abbruch: Passwörter ungleich.")
            sys.exit(1)
        policy_err = auth_mod.password_policy_error(pw1)
        if policy_err:
            print(f"Abbruch: Passwort-Regeln (BSI): {policy_err}")
            sys.exit(1)
        auth_mod.set_password(pw1)
        print(f"Passwort-Hash geschrieben: {auth_mod.AUTH_FILE}")
        sys.exit(0)
    port = int(os.environ.get("PORT", 8091))
    app.run(host="0.0.0.0", port=port, debug=False)
