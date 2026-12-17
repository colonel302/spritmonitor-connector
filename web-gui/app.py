#!/usr/bin/env python3
"""Spritmonitor Connector Web-GUI.

Zeigt erkannte Ladesessions, laesst den Gesamtbetrag nachtragen,
Sessions loeschen und einen historischen Sync starten.

Lauf: python app.py  (Port 8091, oder env PORT)
"""

from __future__ import annotations

import json
import os
import urllib.request
import urllib.error
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
from flask import Flask, render_template, request, redirect, url_for, flash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-me-in-production")

# Zeitzone fuer die Anzeige (Standard: Europe/Berlin)
TIMEZONE = os.environ.get("TIMEZONE", "Europe/Berlin")
try:
    TZ = ZoneInfo(TIMEZONE)
except Exception:  # noqa: BLE001
    TZ = ZoneInfo("UTC")

# Version aus VERSION-Datei lesen (fuer Footer-Anzeige)
def get_version() -> str:
    try:
        with open(os.path.join(os.path.dirname(__file__), "VERSION"), encoding="utf-8") as fh:
            return fh.read().strip()
    except OSError:
        return "unbekannt"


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


def api_request(path: str, method: str = "GET", payload: dict | None = None) -> dict:
    """Sendet eine Anfrage an die Connector-API.

    Der Connector (HA Add-on) lauscht auf Port 8091 und erwartet POST-Kommandos
    unter /command (nicht /api/command).
    """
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


@app.route("/")
def index():
    """Listet alle Sessions + Fahrzeugdaten."""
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

    return render_template("index.html", sessions=sessions, now=datetime.now(TZ),
                           to_local=to_local, vehicle=vehicle, years=years,
                           version=get_version())


@app.route("/session/<session_id>/cost", methods=["POST"])
def set_cost(session_id):
    """Setzt den Gesamtbetrag fuer eine Session."""
    cost = float(request.form.get("cost", 0))
    note = request.form.get("note", "")

    result = api_request("/command", method="POST", payload={
        "action": "set_cost",
        "session_id": session_id,
        "cost": cost,
        "note": note,
    })

    if result.get("status") == "queued":
        flash(f"Kosten fuer Session {session_id} gesetzt: {cost:.2f} EUR", "success")
    else:
        flash(f"Fehler: {result.get('error', 'unbekannt')}", "error")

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


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8091))
    app.run(host="0.0.0.0", port=port, debug=False)