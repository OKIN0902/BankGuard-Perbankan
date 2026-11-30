"""Tes API memakai database palsu (in-memory) dengan tanda tangan fungsi yang sama
seperti kontrak. Tes dengan SQLite asli ada di tests/test_integration.py."""
import inspect
import os
import sqlite3
from unittest import mock

from werkzeug.security import generate_password_hash

import backend.app as app_module
from backend.app import create_app, normalize_instance_name, session_cookie_name

HASH = generate_password_hash("rahasia123")


class FakeDB:
    """Meniru backend/database.py: id dan created_at dibuat DI SINI (database),
    bukan oleh Flask. Error diatur lewat atribut raise_on_*."""

    def __init__(self, ready=True):
        self.rows, self.ready = [], ready
        self.raise_on_save = None
        self.raise_on_list = None
        self.last_payload = None
        self.list_limits = []

    def init_db(self, db_path):
        if not self.ready:
            raise sqlite3.OperationalError("db belum siap")

    def save_transaction(self, db_path, transaction):
        assert "id" not in transaction and "created_at" not in transaction, \
            "Flask tidak boleh mengirim id/created_at"
        if self.raise_on_save:
            raise self.raise_on_save
        self.last_payload = dict(transaction)
        new_id = f"id-{len(self.rows) + 1}"
        self.rows.insert(0, {"id": new_id, **transaction, "created_at": "2026-01-01T00:00:00Z"})
        return new_id

    def get_transaction(self, db_path, transaction_id):
        if self.raise_on_list:
            raise self.raise_on_list
        return next((row for row in self.rows if row['id'] == transaction_id), None)

    def list_transactions(self, db_path, limit=100):
        self.list_limits.append(limit)
        if self.raise_on_list:
            raise self.raise_on_list
        return self.rows[:limit]


VALID = {"user_id": "USER-001", "amount": 10_000_000, "historical_average": 500_000,
         "destination_new": True, "transfers_10min": 1}


def make_client(db=None, instance="BankGuard-01"):
    app = create_app({"SECRET_KEY": "test", "DEMO_USER": "petugas", "DEMO_PASSWORD_HASH": HASH,
                      "DB_PATH": "", "INSTANCE_NAME": instance, "SESSION_COOKIE_SECURE": False,
                      "TESTING": True, "PROPAGATE_EXCEPTIONS": False},
                     db=db or FakeDB())
    return app.test_client()


def csrf(client):
    return client.get("/api/session").get_json()["csrf_token"]


def login(client):
    r = client.post("/api/login", json={"username": "petugas", "password": "rahasia123"},
                    headers={"X-CSRF-Token": csrf(client)})
    assert r.status_code == 200
    return r.get_json()["csrf_token"]


def app_from_hostname(host, env_name=None):
    """Buat app tanpa INSTANCE_NAME di config, supaya hostname/env yang dipakai."""
    with mock.patch.dict(os.environ, {}, clear=False):
        os.environ.pop("BANKGUARD_INSTANCE_NAME", None)
        if env_name:
            os.environ["BANKGUARD_INSTANCE_NAME"] = env_name
        with mock.patch("backend.app.socket.gethostname", return_value=host):
            return create_app({"SECRET_KEY": "t", "DEMO_PASSWORD_HASH": HASH, "DB_PATH": "",
                               "SESSION_COOKIE_SECURE": False}, db=FakeDB())


# ---------- item 3: nama instance ----------
def test_normalisasi_nama_instance():
    kasus = {
        "bankguard-01": "BankGuard-01", "BANKGUARD01": "BankGuard-01",
        "bankguard-2": "BankGuard-02", "BankGuard-03": "BankGuard-03",
        "bankguard-vm-02.local": "BankGuard-02", "bankguard_003": "BankGuard-03",
        "ubuntu-server": "ubuntu-server", "": "BankGuard-local", None: "BankGuard-local",
    }
    for raw, expected in kasus.items():
        assert normalize_instance_name(raw) == expected, raw


def test_nama_instance_diambil_dari_hostname():
    for host, expected in (("bankguard-01", "BankGuard-01"), ("bankguard-02", "BankGuard-02"),
                           ("BANKGUARD-3", "BankGuard-03")):
        assert app_from_hostname(host).config["INSTANCE_NAME"] == expected


def test_env_instance_name_mengalahkan_hostname():
    app = app_from_hostname("bankguard-01", env_name="bankguard-02")
    assert app.config["INSTANCE_NAME"] == "BankGuard-02"


def test_nama_instance_muncul_di_semua_respons():
    c = make_client(instance="bankguard-02")
    assert c.get("/api/health").get_json()["instance"] == "BankGuard-02"
    assert c.get("/api/session").get_json()["instance_name"] == "BankGuard-02"


# ---------- item 1: nama cookie unik ----------
def test_nama_cookie_unik_per_vm():
    assert session_cookie_name("BankGuard-01") == "session_bankguard-01"
    nama = set()
    for instance in ("BankGuard-01", "BankGuard-02", "BankGuard-03"):
        c = make_client(instance=instance)
        cookie = c.get("/api/session").headers.get("Set-Cookie", "")
        awal = cookie.split("=", 1)[0]
        assert awal == f"session_bankguard-0{instance[-1]}"
        nama.add(awal)
    assert len(nama) == 3


def test_cookie_vm_lain_tidak_dianggap_login():
    c1 = make_client(instance="BankGuard-01")
    login(c1)
    cookie_vm1 = c1.get_cookie("session_bankguard-01")
    assert cookie_vm1 is not None
    c2 = make_client(instance="BankGuard-02")
    c2.set_cookie("session_bankguard-01", cookie_vm1.value)
    assert c2.get("/api/session").get_json()["authenticated"] is False


# ---------- item 2: health memeriksa akses database ----------
def test_health_ok():
    r = make_client().get("/api/health")
    assert r.status_code == 200 and r.get_json() == {"status": "ok", "instance": "BankGuard-01"}


def test_health_membaca_database_langsung():
    db = FakeDB()
    c = make_client(db)
    db.list_limits.clear()
    c.get("/api/health")
    assert db.list_limits == [1]   # benar-benar membaca satu baris, bukan hanya cek status


def test_health_503_jika_database_rusak_setelah_start():
    db = FakeDB()
    c = make_client(db)                       # init_db berhasil saat start
    assert c.get("/api/health").status_code == 200
    db.raise_on_list = sqlite3.OperationalError("no such table: transactions")
    r = c.get("/api/health")
    assert r.status_code == 503 and r.get_json()["error"]
    db.raise_on_list = RuntimeError("apa pun")  # error jenis lain juga 503 di health
    assert c.get("/api/health").status_code == 503
    db.raise_on_list = None
    assert c.get("/api/health").status_code == 200  # pulih otomatis


def test_health_503_jika_init_gagal_lalu_pulih():
    db = FakeDB(ready=False)
    c = make_client(db)
    assert c.get("/api/health").status_code == 503
    db.ready = True                            # database akhirnya siap, tanpa restart
    assert c.get("/api/health").status_code == 200


# ---------- item 4 & 5: kontrak save_transaction, id/created_at dari database ----------
def test_app_tidak_membuat_uuid_atau_timestamp():
    sumber = inspect.getsource(app_module).lower()
    for kata in ("uuid", "datetime", "utcnow", "strftime"):
        assert kata not in sumber, kata


def test_flask_tidak_mengirim_id_dan_created_at_ke_database():
    db = FakeDB()
    c = make_client(db)
    c.post("/api/transactions", json=VALID, headers={"X-CSRF-Token": login(c)})
    assert set(db.last_payload) == {"user_id", "amount", "historical_average",
                                    "destination_new", "transfers_10min",
                                    "score", "level", "reasons"}


def test_respons_201_memakai_record_dari_database():
    c = make_client(FakeDB())
    token = login(c)
    t1 = c.post("/api/transactions", json=VALID, headers={"X-CSRF-Token": token}).get_json()["transaction"]
    t2 = c.post("/api/transactions", json=VALID, headers={"X-CSRF-Token": token}).get_json()["transaction"]
    assert (t1["id"], t2["id"]) == ("id-1", "id-2")
    assert t1["created_at"] == "2026-01-01T00:00:00Z"


# ---------- login, sesi, CSRF ----------
def test_gagal_start_tanpa_secret_atau_hash():
    for cfg in ({"SECRET_KEY": "", "DEMO_PASSWORD_HASH": HASH},
                {"SECRET_KEY": "x", "DEMO_PASSWORD_HASH": ""}):
        try:
            create_app(cfg, db=FakeDB())
        except RuntimeError as exc:
            assert "belum diatur" in str(exc)
            continue
        raise AssertionError("harus gagal start")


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


# ---------- transaksi ----------
def test_post_transaksi_sukses_skor_75():
    c = make_client()
    r = c.post("/api/transactions", json=VALID, headers={"X-CSRF-Token": login(c)})
    assert r.status_code == 201
    t = r.get_json()["transaction"]
    assert t["score"] == 75 and t["level"] == "TINGGI"
    assert t["reasons"] == ["Rekening tujuan baru", "Nominal tidak biasa"]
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


def test_post_transaksi_db_belum_siap_503():
    c = make_client(FakeDB(ready=False))
    r = c.post("/api/transactions", json=VALID, headers={"X-CSRF-Token": login(c)})
    assert r.status_code == 503


def test_database_operationalerror_503():
    db = FakeDB()
    c = make_client(db)
    token = login(c)
    db.raise_on_save = sqlite3.OperationalError("database is locked")
    r = c.post("/api/transactions", json=VALID, headers={"X-CSRF-Token": token})
    assert r.status_code == 503 and r.get_json()["error"]
    db.raise_on_list = sqlite3.OperationalError("database is locked")
    assert c.get("/api/transactions").status_code == 503


def test_database_menolak_data_jadi_400():
    for exc in (ValueError("tipe salah"), sqlite3.IntegrityError("CHECK constraint failed")):
        db = FakeDB()
        c = make_client(db)
        token = login(c)
        db.raise_on_save = exc
        r = c.post("/api/transactions", json=VALID, headers={"X-CSRF-Token": token})
        assert r.status_code == 400 and r.get_json()["error"]


def test_error_tak_terduga_500_tanpa_stack_trace():
    db = FakeDB()
    c = make_client(db)
    token = login(c)
    db.raise_on_save = KeyError("rahasia-internal")
    r = c.post("/api/transactions", json=VALID, headers={"X-CSRF-Token": token})
    assert r.status_code == 500
    assert r.get_json() == {"error": "Terjadi kesalahan pada server"}
    assert "rahasia-internal" not in r.get_data(as_text=True)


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
    for _ in range(120):
        db.save_transaction("", {"level": "RENDAH"})
    c = make_client(db)
    login(c)
    d = c.get("/api/transactions").get_json()
    assert d["total"] == 100 and d["low_count"] == 100


def test_404_json():
    assert make_client().get("/api/tidak-ada").get_json()["error"]


def test_post_tidak_mengembalikan_201_jika_record_tidak_terbaca():
    db = FakeDB()
    c = make_client(db)
    token = login(c)
    db.raise_on_list = sqlite3.OperationalError("database is locked")
    r = c.post("/api/transactions", json=VALID, headers={"X-CSRF-Token": token})
    assert r.status_code == 503
    assert "tersimpan" in r.get_json()["error"]
    assert len(db.rows) == 1
