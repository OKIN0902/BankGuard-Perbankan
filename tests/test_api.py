"""Tes API memakai database palsu (in-memory), jadi tidak bergantung pada
backend/database.py. Setelah database asli selesai, tambahkan tes integrasi."""
from backend.app import create_app


class FakeDB:
    def __init__(self, ready=True):
        self.rows, self.ready = [], ready

    def init_db(self):
        if not self.ready:
            raise RuntimeError("db belum siap")

    def save_transaction(self, record):
        self.rows.insert(0, dict(record))

    def list_transactions(self, limit=100):
        return self.rows[:limit]


VALID = {"user_id": "USER-001", "amount": 10_000_000, "historical_average": 500_000,
         "destination_new": True, "transfers_10min": 1}


def make_client(db=None):
    app = create_app({"SECRET_KEY": "test", "DEMO_USERNAME": "petugas", "TESTING": True,
                      "DEMO_PASSWORD_HASH": None}, db=db or FakeDB())
    from werkzeug.security import generate_password_hash
    app.config["DEMO_PASSWORD_HASH"] = generate_password_hash("rahasia123")
    return app.test_client()


def csrf(client):
    return client.get("/api/session").get_json()["csrf_token"]


def login(client):
    token = csrf(client)
    r = client.post("/api/login", json={"username": "petugas", "password": "rahasia123"},
                    headers={"X-CSRF-Token": token})
    assert r.status_code == 200
    return r.get_json()["csrf_token"]


def test_health_dan_session():
    c = make_client()
    r = c.get("/api/health")
    assert r.status_code == 200 and r.get_json()["status"] == "ok"
    s = c.get("/api/session").get_json()
    assert s["authenticated"] is False and s["csrf_token"]


def test_health_503_jika_db_belum_siap():
    assert make_client(FakeDB(ready=False)).get("/api/health").status_code == 503


def test_login_benar_dan_salah():
    c = make_client()
    token = csrf(c)
    salah = c.post("/api/login", json={"username": "petugas", "password": "x"},
                   headers={"X-CSRF-Token": token})
    assert salah.status_code == 401
    assert login(c)
    assert c.get("/api/session").get_json()["authenticated"] is True


def test_login_tanpa_csrf_403():
    c = make_client()
    r = c.post("/api/login", json={"username": "petugas", "password": "rahasia123"})
    assert r.status_code == 403


def test_login_bukan_json_415():
    c = make_client()
    r = c.post("/api/login", data="a=b", headers={"X-CSRF-Token": csrf(c)})
    assert r.status_code == 415


def test_data_butuh_login_401():
    c = make_client()
    assert c.get("/api/transactions").status_code == 401
    assert c.post("/api/transactions", json=VALID,
                  headers={"X-CSRF-Token": csrf(c)}).status_code == 401


def test_post_transaksi_sukses_skor_75():
    c = make_client()
    token = login(c)
    r = c.post("/api/transactions", json=VALID, headers={"X-CSRF-Token": token})
    assert r.status_code == 201
    t = r.get_json()["transaction"]
    assert t["score"] == 75 and t["level"] == "TINGGI" and t["id"] and t["created_at"]


def test_post_transaksi_csrf_salah_403():
    c = make_client()
    login(c)
    r = c.post("/api/transactions", json=VALID, headers={"X-CSRF-Token": "salah"})
    assert r.status_code == 403


def test_post_transaksi_input_salah_400():
    c = make_client()
    token = login(c)
    r = c.post("/api/transactions", json={**VALID, "amount": -1},
               headers={"X-CSRF-Token": token})
    assert r.status_code == 400 and r.get_json()["details"]


def test_post_transaksi_json_rusak_400():
    c = make_client()
    token = login(c)
    r = c.post("/api/transactions", data="{bukan json", content_type="application/json",
               headers={"X-CSRF-Token": token})
    assert r.status_code == 400


def test_post_transaksi_db_rusak_503():
    c = make_client(FakeDB(ready=False))
    token = login(c)
    r = c.post("/api/transactions", json=VALID, headers={"X-CSRF-Token": token})
    assert r.status_code == 503


def test_list_dan_hitungan_kategori():
    c = make_client()
    token = login(c)
    c.post("/api/transactions", json=VALID, headers={"X-CSRF-Token": token})
    c.post("/api/transactions",
           json={**VALID, "amount": 100_000, "destination_new": False},
           headers={"X-CSRF-Token": token})
    d = c.get("/api/transactions").get_json()
    assert d["total"] == 2 and d["counts"] == {"RENDAH": 1, "SEDANG": 0, "TINGGI": 1}


def test_list_maksimal_100():
    db = FakeDB()
    for i in range(120):
        db.save_transaction({"id": str(i), "level": "RENDAH"})
    c = make_client(db)
    login(c)
    assert c.get("/api/transactions").get_json()["total"] == 100


def test_logout_mengakhiri_sesi_dan_token_baru():
    c = make_client()
    token = login(c)
    r = c.post("/api/logout", headers={"X-CSRF-Token": token})
    assert r.status_code == 200 and r.get_json()["csrf_token"] != token
    assert c.get("/api/transactions").status_code == 401


def test_cookie_httponly_samesite():
    c = make_client()
    r = c.get("/api/session")
    cookie = r.headers.get("Set-Cookie", "")
    assert "HttpOnly" in cookie and "SameSite=Lax" in cookie


def test_404_json():
    assert make_client().get("/api/tidak-ada").get_json()["error"]
