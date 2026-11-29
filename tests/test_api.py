"""Tes API memakai database palsu (in-memory) dengan tanda tangan fungsi yang sama
seperti kontrak: init_db(db_path), save_transaction(db_path, trx)->id,
list_transactions(db_path, limit)."""
from werkzeug.security import generate_password_hash

from backend.app import create_app

HASH = generate_password_hash("rahasia123")


class FakeDB:
    def __init__(self, ready=True):
        self.rows, self.ready = [], ready

    def init_db(self, db_path):
        if not self.ready:
            raise RuntimeError("db belum siap")

    def save_transaction(self, db_path, transaction):
        self.rows.insert(0, dict(transaction))
        return transaction["id"]

    def list_transactions(self, db_path, limit=100):
        return self.rows[:limit]


VALID = {"user_id": "USER-001", "amount": 10_000_000, "historical_average": 500_000,
         "destination_new": True, "transfers_10min": 1}


def make_client(db=None):
    app = create_app({"SECRET_KEY": "test", "DEMO_USER": "petugas", "DEMO_PASSWORD_HASH": HASH,
                      "DB_PATH": "", "INSTANCE_NAME": "BankGuard-01", "TESTING": True},
                     db=db or FakeDB())
    return app.test_client()


def csrf(client):
    return client.get("/api/session").get_json()["csrf_token"]


def login(client):
    r = client.post("/api/login", json={"username": "petugas", "password": "rahasia123"},
                    headers={"X-CSRF-Token": csrf(client)})
    assert r.status_code == 200
    return r.get_json()["csrf_token"]


def test_gagal_start_tanpa_secret_atau_hash():
    for cfg in ({"SECRET_KEY": "", "DEMO_PASSWORD_HASH": HASH},
                {"SECRET_KEY": "x", "DEMO_PASSWORD_HASH": ""}):
        try:
            create_app(cfg, db=FakeDB())
        except RuntimeError as exc:
            assert "belum diatur" in str(exc)
            continue
        raise AssertionError("harus gagal start")


def test_health():
    r = make_client().get("/api/health")
    assert r.status_code == 200 and r.get_json() == {"status": "ok", "instance": "BankGuard-01"}


def test_health_503_jika_db_belum_siap():
    r = make_client(FakeDB(ready=False)).get("/api/health")
    assert r.status_code == 503 and r.get_json()["error"]


def test_session_awal():
    s = make_client().get("/api/session").get_json()
    assert s["authenticated"] is False and s["username"] is None
    assert s["csrf_token"] and s["instance_name"] == "BankGuard-01"


def test_login_benar_dan_salah():
    c = make_client()
    salah = c.post("/api/login", json={"username": "petugas", "password": "x"},
                   headers={"X-CSRF-Token": csrf(c)})
    assert salah.status_code == 401
    token = csrf(c)
    benar = c.post("/api/login", json={"username": "petugas", "password": "rahasia123"},
                   headers={"X-CSRF-Token": token})
    body = benar.get_json()
    assert benar.status_code == 200 and body["authenticated"] is True
    assert body["username"] == "petugas" and body["instance_name"] == "BankGuard-01"
    assert body["csrf_token"] != token
    assert c.get("/api/session").get_json()["authenticated"] is True


def test_login_username_non_ascii_tidak_crash():
    c = make_client()
    r = c.post("/api/login", json={"username": "pétugas", "password": "x"},
               headers={"X-CSRF-Token": csrf(c)})
    assert r.status_code == 401


def test_login_tanpa_csrf_403():
    c = make_client()
    r = c.post("/api/login", json={"username": "petugas", "password": "rahasia123"})
    assert r.status_code == 403


def test_login_bukan_json_415():
    c = make_client()
    r = c.post("/api/login", data="a=b", headers={"X-CSRF-Token": csrf(c)})
    assert r.status_code == 415


def test_login_field_kurang_400():
    c = make_client()
    r = c.post("/api/login", json={"username": "petugas"}, headers={"X-CSRF-Token": csrf(c)})
    assert r.status_code == 400


def test_data_butuh_login_401():
    c = make_client()
    assert c.get("/api/transactions").status_code == 401
    assert c.post("/api/transactions", json=VALID,
                  headers={"X-CSRF-Token": csrf(c)}).status_code == 401
    assert c.post("/api/logout", headers={"X-CSRF-Token": csrf(c)}).status_code == 401


def test_post_transaksi_sukses_skor_75():
    c = make_client()
    r = c.post("/api/transactions", json=VALID, headers={"X-CSRF-Token": login(c)})
    assert r.status_code == 201
    t = r.get_json()["transaction"]
    assert t["score"] == 75 and t["level"] == "TINGGI"
    assert t["reasons"] == ["Rekening tujuan baru", "Nominal tidak biasa"]
    assert t["id"] and t["created_at"].endswith("Z")
    for k, v in VALID.items():
        assert t[k] == v


def test_post_transaksi_csrf_salah_403():
    c = make_client()
    login(c)
    r = c.post("/api/transactions", json=VALID, headers={"X-CSRF-Token": "salah"})
    assert r.status_code == 403


def test_post_transaksi_input_salah_400_pesan_string():
    c = make_client()
    token = login(c)
    r = c.post("/api/transactions", json={**VALID, "amount": -1}, headers={"X-CSRF-Token": token})
    assert r.status_code == 400 and isinstance(r.get_json()["error"], str)


def test_post_transaksi_json_rusak_400():
    c = make_client()
    r = c.post("/api/transactions", data="{bukan json", content_type="application/json",
               headers={"X-CSRF-Token": login(c)})
    assert r.status_code == 400


def test_post_transaksi_bukan_json_415():
    c = make_client()
    r = c.post("/api/transactions", data="x=1", headers={"X-CSRF-Token": login(c)})
    assert r.status_code == 415


def test_post_transaksi_db_rusak_503():
    c = make_client(FakeDB(ready=False))
    r = c.post("/api/transactions", json=VALID, headers={"X-CSRF-Token": login(c)})
    assert r.status_code == 503


def test_list_dan_hitungan_kategori():
    c = make_client()
    token = login(c)
    c.post("/api/transactions", json=VALID, headers={"X-CSRF-Token": token})            # TINGGI
    c.post("/api/transactions", json={**VALID, "amount": 100_000, "destination_new": False},
           headers={"X-CSRF-Token": token})                                              # RENDAH
    c.post("/api/transactions", json={**VALID, "amount": 100_000},
           headers={"X-CSRF-Token": token})                                              # SEDANG
    d = c.get("/api/transactions").get_json()
    assert d["total"] == 3
    assert (d["high_count"], d["medium_count"], d["low_count"]) == (1, 1, 1)
    assert d["instance_name"] == "BankGuard-01"
    assert d["transactions"][0]["level"] == "SEDANG"  # paling baru dahulu


def test_list_maksimal_100():
    db = FakeDB()
    for i in range(120):
        db.save_transaction("", {"id": str(i), "level": "RENDAH"})
    c = make_client(db)
    login(c)
    d = c.get("/api/transactions").get_json()
    assert d["total"] == 100 and d["low_count"] == 100


def test_logout_mengakhiri_sesi_dan_token_baru():
    c = make_client()
    token = login(c)
    r = c.post("/api/logout", headers={"X-CSRF-Token": token})
    b = r.get_json()
    assert r.status_code == 200 and b["authenticated"] is False and b["username"] is None
    assert b["csrf_token"] != token and b["instance_name"] == "BankGuard-01"
    assert c.get("/api/transactions").status_code == 401


def test_cookie_httponly_samesite():
    cookie = make_client().get("/api/session").headers.get("Set-Cookie", "")
    assert "HttpOnly" in cookie and "SameSite=Lax" in cookie


def test_404_json():
    assert make_client().get("/api/tidak-ada").get_json()["error"]
