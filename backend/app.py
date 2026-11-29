"""Flask REST API BankGuard sesuai docs/contracts.md v0.2.

Pengaturan lewat environment variable (jangan commit nilainya ke GitHub):
  BANKGUARD_SECRET_KEY          wajib, unik per VM
  BANKGUARD_DEMO_USER           username akun demo
  BANKGUARD_DEMO_PASSWORD_HASH  wajib, hash password (Werkzeug)
  BANKGUARD_DB_PATH             lokasi SQLite (default instance/bankguard.sqlite3)
  BANKGUARD_COOKIE_SECURE       "1" jika HTTPS, "0" untuk demo HTTP
  BANKGUARD_INSTANCE_NAME       nama VM (default: hostname komputer)
"""
import hmac
import os
import secrets
import socket
import uuid
from datetime import datetime, timezone

from flask import Flask, jsonify, request, session
from werkzeug.security import check_password_hash

from backend.risk_engine import score_transaction, validate_transaction

MAX_LIST = 100


def error(status, message):
    return jsonify({"error": message}), status


def safe_equal(a, b):
    """Bandingkan teks dengan waktu konstan (aman untuk karakter non-ASCII)."""
    return hmac.compare_digest(str(a).encode("utf-8"), str(b).encode("utf-8"))


def create_app(test_config=None, db=None):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.environ.get("BANKGUARD_SECRET_KEY"),
        DEMO_USER=os.environ.get("BANKGUARD_DEMO_USER", "petugas"),
        DEMO_PASSWORD_HASH=os.environ.get("BANKGUARD_DEMO_PASSWORD_HASH"),
        DB_PATH=os.environ.get("BANKGUARD_DB_PATH", os.path.join("instance", "bankguard.sqlite3")),
        INSTANCE_NAME=os.environ.get("BANKGUARD_INSTANCE_NAME") or socket.gethostname(),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("BANKGUARD_COOKIE_SECURE", "0") == "1",
    )
    if test_config:
        app.config.update(test_config)

    if not app.config["SECRET_KEY"]:
        raise RuntimeError("BANKGUARD_SECRET_KEY belum diatur")
    if not app.config["DEMO_PASSWORD_HASH"]:
        raise RuntimeError("BANKGUARD_DEMO_PASSWORD_HASH belum diatur")

    if db is None:
        from backend import database as db  # dikerjakan Achmad Ibra
    db_path = app.config["DB_PATH"]

    db_ready = {"ok": False}
    try:
        folder = os.path.dirname(db_path)
        if folder:
            os.makedirs(folder, exist_ok=True)
        db.init_db(db_path)
        db_ready["ok"] = True
    except Exception:  # database belum siap -> endpoint data membalas 503
        app.logger.exception("init_db gagal")

    # ---------- helper ----------
    def instance_name():
        return app.config["INSTANCE_NAME"]

    def new_csrf():
        session["csrf_token"] = secrets.token_urlsafe(32)
        return session["csrf_token"]

    def current_csrf():
        return session.get("csrf_token") or new_csrf()

    def csrf_valid():
        sent = request.headers.get("X-CSRF-Token", "")
        expected = session.get("csrf_token", "")
        return bool(expected) and safe_equal(sent, expected)

    def auth_state(authenticated):
        return {
            "authenticated": authenticated,
            "username": session.get("username") if authenticated else None,
            "csrf_token": current_csrf(),
            "instance_name": instance_name(),
        }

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
        return jsonify({"status": "ok", "instance": instance_name()})

    @app.get("/api/session")
    def get_session():
        return jsonify(auth_state(bool(session.get("authenticated"))))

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

        user_ok = safe_equal(username, app.config["DEMO_USER"])
        pass_ok = check_password_hash(app.config["DEMO_PASSWORD_HASH"], password)
        if not (user_ok and pass_ok):
            return error(401, "Username atau password salah")

        session.clear()  # cegah session fixation
        session["authenticated"] = True
        session["username"] = app.config["DEMO_USER"]
        new_csrf()
        return jsonify(auth_state(True))

    @app.post("/api/logout")
    def logout():
        if not session.get("authenticated"):
            return error(401, "Belum login")
        if not csrf_valid():
            return error(403, "Token CSRF salah")
        session.clear()
        new_csrf()
        return jsonify(auth_state(False))

    @app.get("/api/transactions")
    def list_transactions():
        if not session.get("authenticated"):
            return error(401, "Belum login")
        if not db_ready["ok"]:
            return error(503, "Database belum siap")
        try:
            rows = list(db.list_transactions(db_path, MAX_LIST))
        except Exception:
            app.logger.exception("list_transactions gagal")
            return error(503, "Database belum siap")
        levels = [row.get("level") for row in rows]
        return jsonify({
            "transactions": rows,
            "total": len(rows),
            "high_count": levels.count("TINGGI"),
            "medium_count": levels.count("SEDANG"),
            "low_count": levels.count("RENDAH"),
            "instance_name": instance_name(),
        })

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
            return error(400, "Input tidak valid: " + "; ".join(problems))
        if not db_ready["ok"]:
            return error(503, "Database belum siap")

        try:
            hasil = score_transaction(clean["amount"], clean["historical_average"],
                                      clean["destination_new"], clean["transfers_10min"])
        except ValueError as exc:
            return error(400, f"Input tidak valid: {exc}")

        record = {
            "id": str(uuid.uuid4()),
            **clean,
            **hasil,
            "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
        try:
            saved_id = db.save_transaction(db_path, record)
        except Exception:
            app.logger.exception("save_transaction gagal")
            return error(503, "Database belum siap")
        if saved_id:
            record["id"] = saved_id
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
