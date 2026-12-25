#!/usr/bin/env python3
"""Optionale Authentifizierung fuer die Web-GUI (Version A).

Betriebszustände (Konzept Phase B):
  1. LAN-Modus (Default): keine Passwort-Datei/Env  -> GUI ohne Login offen.
  2. Passwort-Modus:      Hash in .auth.json (gitignored) oder Env
     GUI_PASSWORD_HASH    -> Login noetig fuer alle Seiten.
  3. Wiederherstellung:   `python app.py --set-password` ueberschreibt den
     Hash (interaktiv), kein Datenverlust, keine Cloud-Abhaengigkeit.

Sicherheit: scrypt-Hash (werkzeug), Session-Cookie HttpOnly/SameSite=Lax,
CSRF-Token fuer alle POST-Formulare (hidden field `_csrf`, per JS injiziert),
minimales Login-Rate-Limit (10 Versuche / 5 min pro IP, In-Memory).
"""

from __future__ import annotations

import hmac
import json
import os
import re
import secrets
import time

from flask import (Blueprint, flash, redirect, render_template, request,
                   session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

def _state_dir() -> str:
    """State-Verzeichnis fuer .auth.json/.secret_key: DATA_DIR-Env
    (Docker-Volume ueberlebt Container-Rebuilds), sonst modulnah."""
    env = os.environ.get("DATA_DIR", "").strip()
    return env or os.path.dirname(os.path.abspath(__file__))


os.makedirs(_state_dir(), exist_ok=True)
AUTH_FILE = os.path.join(_state_dir(), ".auth.json")

# Login-Rate-Limit: IP -> [Versuche-Zeitstempel]
_LOGIN_ATTEMPTS: dict[str, list[float]] = {}
_LIMIT, _WINDOW = 10, 300


def load_password_hash() -> str | None:
    """Hash aus .auth.json (Vorrang) oder Env; None = LAN-Modus."""
    env = os.environ.get("GUI_PASSWORD_HASH", "")
    try:
        with open(AUTH_FILE, encoding="utf-8") as fh:
            stored = (json.load(fh) or {}).get("password_hash")
            if stored:
                return str(stored)
    except (OSError, ValueError):
        pass
    return env or None


def password_set() -> bool:
    return bool(load_password_hash())


def set_password(password: str) -> None:
    """Schreibt/ueberschreibt den Hash (Wiederherstellungspfad)."""
    with open(AUTH_FILE, "w", encoding="utf-8") as fh:
        json.dump({"password_hash": generate_password_hash(password)}, fh)


def is_logged_in() -> bool:
    return bool(session.get("auth_ok")) and password_set()


def verify_password(password: str) -> bool:
    """Prueft ein Passwort gegen den gesetzten Hash (für die
    Passwort-Änderung auf der Einstellungsseite)."""
    stored = load_password_hash()
    return bool(stored) and check_password_hash(stored, password)


# ---------- Passwort-Policy (BSI-Richtlinie) ----------
# BSI ("Sichere Passwörter erstellen", bsi.bund.de) nennt zwei gleichwertige
# Modelle: (A) mindestens 8 Zeichen aus allen vier Zeichenarten
# (Gross-/Kleinbuchstaben, Ziffern, Sonderzeichen) oder (B) mindestens 25
# Zeichen (Passphrase). Zusaetzlich Defense-in-Depth: eine kleine
# Blacklist gaengiger Passwoerter und appspezifischer Begriffe.
COMMON_PASSWORDS = {
    "password", "password1", "password123", "123456", "123456789",
    "12345678", "12345", "1234567", "111111", "11111111", "qwerty",
    "abc123", "123123", "987654321", "1234567890", "000000", "1234",
    "iloveyou", "monkey", "dragon", "master", "shadow", "sunshine",
    "princess", "login", "starwars", "letmein", "welcome", "admin",
    "passwort", "123456789a", "qwertz", "ssssss", "1q2w3e4r",
}
APP_TERMS = ("spritmonitor", "connector", "colonels", "sprit")
PW_MIN, PW_MAX = 8, 128


def _char_classes(pw: str) -> int:
    n = 0
    if re.search(r"[A-ZÄÖÜ]", pw):
        n += 1
    if re.search(r"[a-zäöüß]", pw):
        n += 1
    if re.search(r"[0-9]", pw):
        n += 1
    if re.search(r"[^A-Za-z0-9äöüÄÖÜß]", pw):
        n += 1
    return n


def password_policy_error(pw: str) -> str | None:
    """Prueft ein Passwort gegen die BSI-Policy; None = akzeptiert,
    sonst ein deutschsprachiger Fehlergrund fuer Flash/UI."""
    n = len(pw)
    if n < PW_MIN:
        return f"Mindestens {PW_MIN} Zeichen (BSI-Empfehlung)."
    if n > PW_MAX:
        return f"Maximal {PW_MAX} Zeichen."
    classes = _char_classes(pw)
    if not (n >= 25 and classes >= 2 or n >= PW_MIN and classes == 4):
        return ("Entweder alle vier Zeichenarten (Gross-/Kleinbuchstaben, "
                "Ziffer, Sonderzeichen) oder mindestens 25 Zeichen "
                "(Passphrase).")
    low = pw.lower()
    if low in COMMON_PASSWORDS:
        return "Zu gaengiges Passwort — bitte waehlen."
    for term in APP_TERMS:
        if term in low:
            return "Enthält einen appspezifischen Begriff."
    return None


def csrf_token() -> str:
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_hex(16)
    return str(session["_csrf"])


def csrf_ok() -> bool:
    sent = request.form.get("_csrf") or request.headers.get("X-CSRF-Token") or ""
    return hmac.compare_digest(sent, session.get("_csrf", ""))


def _rate_limited(ip: str) -> bool:
    now = time.time()
    hits = [t for t in _LOGIN_ATTEMPTS.get(ip, []) if now - t < _WINDOW]
    _LOGIN_ATTEMPTS[ip] = hits
    return len(hits) >= _LIMIT


def init_auth(app) -> None:
    """Haengt Login/Logout-Routen, Guard und CSRF in die App ein."""

    @app.context_processor
    def _inject_auth():
        return {
            "auth_required": password_set(),
            "auth_logged_in": is_logged_in,
            "csrf_token": csrf_token,
        }

    bp = Blueprint("auth", __name__)

    @bp.route("/login", methods=["GET", "POST"])
    def login():
        if not password_set():
            return redirect(url_for("index"))
        if request.method == "GET":
            if is_logged_in():
                return redirect(url_for("index"))
            return render_template("login.html", csrf_token=csrf_token)
        ip = request.remote_addr or "?"
        if _rate_limited(ip):
            flash("Zu viele Fehlversuche — bitte 5 Minuten warten.", "error")
            return render_template("login.html", csrf_token=csrf_token), 429
        pw = request.form.get("password", "")
        stored = load_password_hash() or ""
        if check_password_hash(stored, pw):
            session.clear()
            session["auth_ok"] = True
            _LOGIN_ATTEMPTS.pop(ip, None)
            flash("Angemeldet.", "success")
            nxt = request.args.get("next") or url_for("index")
            return redirect(nxt if nxt.startswith("/") else url_for("index"))
        _LOGIN_ATTEMPTS.setdefault(ip, []).append(time.time())
        flash("Passwort falsch.", "error")
        return render_template("login.html", csrf_token=csrf_token), 401

    @bp.route("/logout")
    def logout():
        session.clear()
        flash("Abgemeldet.", "success")
        return redirect(url_for("index"))

    app.register_blueprint(bp)

    @app.before_request
    def _guard():
        if not password_set():
            return  # LAN-Modus
        if request.endpoint in {"auth.login", "static"}:
            return
        if not is_logged_in():
            if request.method == "POST":
                flash("Bitte zuerst anmelden.", "error")
            return redirect(url_for("auth.login", next=request.path))
        if request.method == "POST" and not csrf_ok():
            flash("Sitzung abgelaufen (CSRF). Bitte erneut absenden.", "error")
            return redirect(url_for("index")), 400