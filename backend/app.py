"""Flask REST API BankGuard: session, login/logout, transaksi, health.

Pengaturan lewat environment variable (jangan commit nilainya ke GitHub):
  SECRET_KEY           wajib, unik per VM
  DEMO_USERNAME        akun demo
  DEMO_PASSWORD_HASH   hash password (disarankan), ATAU
  DEMO_PASSWORD        password biasa (di-hash saat aplikasi mulai)
  VM_NAME              nama VM, mis. BankGuard-01
"""
import hmac
import os
import secrets
import uuid
from datetime import datetime, timezone

from flask import Flask, jsonify, request, session
from werkzeug.security import check_password_hash, generate_password_hash

from backend.risk_engine import hitung_skor, validate_transaction

MAX_LIST = 100


def error(status, message):
    return jsonify({"error": message}), status


def create_app(test_config=None, db=None):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.environ.get("SECRET_KEY"),
        DEMO_USERNAME=os.environ.get("DEMO_USERNAME", "petugas"),
        DEMO_PASSWORD_HASH=os.environ.get("DEMO_PASSWORD_HASH"),
        VM_NAME=os.environ.get("VM_NAME", "BankGuard-local"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=False,  # demo memakai HTTP di jaringan tepercaya
    )
    if test_config:
        app.config.update(test_config)

    if not app.config["SECRET_KEY"]:
        raise RuntimeError("SECRET_KEY belum diatur (lihat .env.example)")

    if not app.config["DEMO_PASSWORD_HASH"] and os.environ.get("DEMO_PASSWORD"):
        app.config["DEMO_PASSWORD_HASH"] = generate_password_hash(os.environ["DEMO_PASSWORD"])

    if db is None:
        from backend import database as db  # dikerjakan Achmad Ibra
    app.extensions["bankguard_db"] = db

    db_ready = {"ok": False}
    try:
        db.init_db()
        db_ready["ok"] = True
    except Exception:  # database belum siap -> endpoint data membalas 503
        app.logger.exception("init_db gagal")

    # ---------- helper CSRF ----------
    def new_csrf():
        session["csrf_token"] = secrets.token_urlsafe(32)
        return session["csrf_token"]

    def current_csrf():
        return session.get("csrf_token") or new_csrf()

    def csrf_valid():
        sent = request.headers.get("X-CSRF-Token", "")
        expected = session.get("csrf_token", "")
        return bool(expected) and hmac.compare_digest(sent, expected)

    def read_json():
        """Return (data, response_error)."""
        if not request.is_json:
            return None, error(415, "Content-Type harus application/json")
        data = request.get_json(silent=True)
        if data is None:
            return None, error(400, "Body JSON tidak valid")
        return data, None

    # ---------- endpoint ----------
    @app.get("/api/health")
    def health():
        if not db_ready["ok"]:
            return error(503, "Database belum siap")
        return jsonify({"status": "ok", "vm_name": app.config["VM_NAME"]})

    @app.get("/api/session")
    def get_session():
        return jsonify({
            "authenticated": bool(session.get("authenticated")),
            "csrf_token": current_csrf(),
            "vm_name": app.config["VM_NAME"],
        })

    @app.post("/api/login")
    def login():
        if not csrf_valid():
            return error(403, "Token CSRF salah")
        data, err = read_json()
        if err:
            return err
        if not isinstance(data, dict):
            return error(400, "Body harus berupa objek JSON")

        username = data.get("username")
        password = data.get("password")
        if not isinstance(username, str) or not isinstance(password, str):
            return error(400, "username dan password wajib diisi")

        pw_hash = app.config["DEMO_PASSWORD_HASH"]
        user_ok = hmac.compare_digest(username, app.config["DEMO_USERNAME"])
        pass_ok = bool(pw_hash) and check_password_hash(pw_hash, password)
        if not (user_ok and pass_ok):
            return error(401, "Username atau password salah")

        session.clear()                 # cegah session fixation
        session["authenticated"] = True
        return jsonify({"authenticated": True, "csrf_token": new_csrf()})

    @app.post("/api/logout")
    def logout():
        if not session.get("authenticated"):
            return error(401, "Belum login")
        if not csrf_valid():
            return error(403, "Token CSRF salah")
        session.clear()
        return jsonify({"authenticated": False, "csrf_token": new_csrf()})

    @app.get("/api/transactions")
    def list_transactions():
        if not session.get("authenticated"):
            return error(401, "Belum login")
        if not db_ready["ok"]:
            return error(503, "Database belum siap")
        try:
            rows = list(db.list_transactions(MAX_LIST))
        except Exception:
            app.logger.exception("list_transactions gagal")
            return error(503, "Database belum siap")
        counts = {"RENDAH": 0, "SEDANG": 0, "TINGGI": 0}
        for row in rows:
            if row.get("level") in counts:
                counts[row["level"]] += 1
        return jsonify({"transactions": rows, "total": len(rows), "counts": counts})

    @app.post("/api/transactions")
    def create_transaction():
        if not session.get("authenticated"):
            return error(401, "Belum login")
        if not csrf_valid():
            return error(403, "Token CSRF salah")
        data, err = read_json()
        if err:
            return err
        clean, problems = validate_transaction(data)
        if problems:
            return jsonify({"error": "Input tidak valid", "details": problems}), 400
        if not db_ready["ok"]:
            return error(503, "Database belum siap")

        hasil = hitung_skor(clean["amount"], clean["historical_average"],
                            clean["destination_new"], clean["transfers_10min"])
        record = {
            "id": str(uuid.uuid4()),
            **clean,
            **hasil,
            "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        try:
            db.save_transaction(record)
        except Exception:
            app.logger.exception("save_transaction gagal")
            return error(503, "Database belum siap")
        return jsonify({"transaction": record}), 201

    # ---------- error JSON ----------
    @app.errorhandler(404)
    def not_found(_):
        return error(404, "Alamat tidak ditemukan")

    @app.errorhandler(405)
    def not_allowed(_):
        return error(405, "Metode tidak diizinkan")

    @app.errorhandler(500)
    def server_error(_):
        return error(500, "Terjadi kesalahan pada server")

    return app
