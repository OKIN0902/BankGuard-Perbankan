"""Tes integrasi: Flask + backend/database.py ASLI dengan file SQLite sementara.

Alur: POST -> GET -> aplikasi dimulai ulang (create_app lagi dengan file DB yang sama)
-> data harus tetap ada (FR-05). Tidak memakai FakeDB sama sekali.
"""
import os
import re
import sqlite3
import tempfile

from werkzeug.security import generate_password_hash

from backend.app import create_app

HASH = generate_password_hash("rahasia123")
VALID = {"user_id": "USER-001", "amount": 10_000_000, "historical_average": 500_000,
         "destination_new": True, "transfers_10min": 1}


def start_app(db_path, instance="BankGuard-01"):
    """Satu 'start' aplikasi = satu create_app baru dengan file DB yang sama."""
    app = create_app({"SECRET_KEY": "test", "DEMO_USER": "petugas", "DEMO_PASSWORD_HASH": HASH,
                      "DB_PATH": db_path, "INSTANCE_NAME": instance,
                      "SESSION_COOKIE_SECURE": False, "TESTING": True,
                      "PROPAGATE_EXCEPTIONS": False})
    return app.test_client()


def login(client):
    token = client.get("/api/session").get_json()["csrf_token"]
    r = client.post("/api/login", json={"username": "petugas", "password": "rahasia123"},
                    headers={"X-CSRF-Token": token})
    assert r.status_code == 200
    return r.get_json()["csrf_token"]


def post(client, token, **override):
    return client.post("/api/transactions", json={**VALID, **override},
                       headers={"X-CSRF-Token": token})


def test_post_get_lalu_restart_data_tetap_ada():
    with tempfile.TemporaryDirectory() as folder:
        db_path = os.path.join(folder, "uji.sqlite3")

        c1 = start_app(db_path)
        token = login(c1)
        r = post(c1, token)
        assert r.status_code == 201
        t = r.get_json()["transaction"]
        assert t["score"] == 75 and t["level"] == "TINGGI"
        assert t["reasons"] == ["Rekening tujuan baru", "Nominal tidak biasa"]
        assert t["destination_new"] is True

        d = c1.get("/api/transactions").get_json()
        assert d["total"] == 1 and d["high_count"] == 1
        assert d["transactions"][0] == t  # GET sama persis dengan respons POST

        # --- aplikasi dimulai ulang ---
        c2 = start_app(db_path)
        token2 = login(c2)
        d2 = c2.get("/api/transactions").get_json()
        assert d2["total"] == 1 and d2["transactions"][0] == t

        post(c2, token2, amount=100_000, destination_new=False)  # RENDAH
        d3 = c2.get("/api/transactions").get_json()
        assert d3["total"] == 2 and d3["high_count"] == 1 and d3["low_count"] == 1
        assert d3["transactions"][1]["id"] == t["id"]  # paling baru dahulu


def test_id_dan_created_at_dibuat_database():
    with tempfile.TemporaryDirectory() as folder:
        c = start_app(os.path.join(folder, "uji.sqlite3"))
        token = login(c)
        records = [post(c, token).get_json()["transaction"] for _ in range(3)]
        assert len({r["id"] for r in records}) == 3                  # id unik
        for r in records:
            assert r["created_at"].endswith("Z")                      # waktu UTC
            assert re.match(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}", r["created_at"])
            assert re.match(r"^[0-9a-f-]{36}$", r["id"])              # bentuk UUID


def test_nilai_batas_tersimpan():
    with tempfile.TemporaryDirectory() as folder:
        c = start_app(os.path.join(folder, "uji.sqlite3"))
        token = login(c)
        r = post(c, token, amount=10**12, historical_average=10**12, transfers_10min=10**6)
        assert r.status_code == 201
        t = c.get("/api/transactions").get_json()["transactions"][0]
        assert t["amount"] == 10**12 and t["transfers_10min"] == 10**6


def test_input_salah_ditolak_flask_400_dan_tidak_tersimpan():
    with tempfile.TemporaryDirectory() as folder:
        c = start_app(os.path.join(folder, "uji.sqlite3"))
        token = login(c)
        for buruk in ({"amount": 0}, {"amount": 10**12 + 1}, {"transfers_10min": 10**6 + 1},
                      {"amount": "100"}, {"destination_new": 1}):
            assert post(c, token, **buruk).status_code == 400, buruk
        assert c.get("/api/transactions").get_json()["total"] == 0


def test_health_ok_dan_503_jika_database_tidak_bisa_dibuka():
    with tempfile.TemporaryDirectory() as folder:
        ok = start_app(os.path.join(folder, "uji.sqlite3"))
        assert ok.get("/api/health").get_json() == {"status": "ok", "instance": "BankGuard-01"}

        # jalur DB berupa folder -> SQLite tidak bisa membukanya
        rusak = start_app(folder)
        assert rusak.get("/api/health").status_code == 503
        token = login(rusak)
        assert post(rusak, token).status_code == 503
        assert rusak.get("/api/transactions").status_code == 503


def test_health_memeriksa_akses_database_bukan_hanya_init():
    with tempfile.TemporaryDirectory() as folder:
        db_path = os.path.join(folder, "uji.sqlite3")
        c = start_app(db_path)
        assert c.get("/api/health").status_code == 200   # init_db berhasil saat start

        conn = sqlite3.connect(db_path)                   # tabel hilang setelah aplikasi jalan
        conn.execute("DROP TABLE transactions")
        conn.commit()
        conn.close()

        r = c.get("/api/health")
        assert r.status_code == 503 and r.get_json()["error"]


def test_nama_cookie_dan_instance_per_vm_dengan_database_asli():
    with tempfile.TemporaryDirectory() as folder:
        for nomor in ("01", "02", "03"):
            c = start_app(os.path.join(folder, f"vm{nomor}.sqlite3"), instance=f"bankguard-{nomor}")
            cookie = c.get("/api/session").headers.get("Set-Cookie", "")
            assert cookie.startswith(f"session_bankguard-{nomor}=")
            assert c.get("/api/health").get_json()["instance"] == f"BankGuard-{nomor}"
