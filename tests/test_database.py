import sqlite3
import tempfile
import unittest
import uuid
from pathlib import Path

from backend import database as db


class TestDatabase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = str(Path(self.tmp.name) / "bankguard_test.sqlite3")
        db.init_db(self.path)

    def tearDown(self):
        self.tmp.cleanup()

    def contoh(self, user="USER-001"):
        return dict(user_id=user, amount=10_000_000, historical_average=500_000,
                    destination_new=True, transfers_10min=1, score=75,
                    level="TINGGI",
                    reasons=["Rekening tujuan baru", "Nominal tidak biasa"])

    def test_save_mengembalikan_uuid_str(self):
        tid = db.save_transaction(self.path, self.contoh())
        self.assertIsInstance(tid, str)
        self.assertEqual(str(uuid.UUID(tid)), tid)

    def test_get_transaction_by_id(self):
        tid = db.save_transaction(self.path, self.contoh())
        other = db.save_transaction(self.path, self.contoh("USER-002"))
        self.assertNotEqual(tid, other)
        self.assertEqual(db.get_transaction(self.path, tid)["user_id"], "USER-001")
        self.assertIsNone(db.get_transaction(self.path, "tidak-ada"))

    def test_record_memuat_semua_field_kontrak(self):
        db.save_transaction(self.path, self.contoh())
        rec = db.list_transactions(self.path)[0]
        self.assertEqual(set(rec), {
            "id", "created_at", "user_id", "amount", "historical_average",
            "destination_new", "transfers_10min", "score", "level", "reasons"})

    def test_data_tetap_ada_setelah_restart(self):
        tid = db.save_transaction(self.path, self.contoh())
        db.init_db(self.path)  # "restart": tanpa koneksi tersisa
        hasil = db.list_transactions(self.path)
        self.assertEqual(len(hasil), 1)
        self.assertEqual(hasil[0]["id"], tid)
        self.assertEqual(hasil[0]["score"], 75)
        self.assertEqual(hasil[0]["level"], "TINGGI")
        self.assertIs(hasil[0]["destination_new"], True)
        self.assertEqual(hasil[0]["reasons"],
                         ["Rekening tujuan baru", "Nominal tidak biasa"])
        self.assertTrue(hasil[0]["created_at"].endswith("Z"))

    def test_init_db_membuat_folder_otomatis(self):
        nested = Path(self.tmp.name) / "data" / "sub" / "bankguard.sqlite3"
        db.init_db(str(nested))
        self.assertTrue(nested.exists())

    def test_init_db_berulang_tidak_menghapus_data(self):
        db.save_transaction(self.path, self.contoh())
        db.init_db(self.path)
        db.init_db(self.path)
        self.assertEqual(len(db.list_transactions(self.path)), 1)

    def test_maksimal_100_terbaru(self):
        for i in range(105):
            db.save_transaction(self.path, self.contoh(f"USER-{i:03d}"))
        hasil = db.list_transactions(self.path)
        self.assertEqual(len(hasil), 100)
        self.assertEqual(hasil[0]["user_id"], "USER-104")  # terbaru di atas

    def test_parameter_sql_menahan_injection(self):
        nakal = "x'); DROP TABLE transactions;--"
        db.save_transaction(self.path, self.contoh(nakal))
        hasil = db.list_transactions(self.path)  # tabel masih ada
        self.assertEqual(hasil[0]["user_id"], nakal)

    def test_field_kurang_ditolak(self):
        data = self.contoh()
        del data["score"]
        with self.assertRaises(ValueError):
            db.save_transaction(self.path, data)

    def test_tipe_salah_ditolak(self):
        salah = [
            ("amount", "5000"),            # angka berbentuk string
            ("amount", True),              # boolean sebagai angka
            ("amount", 5.9),               # desimal
            ("destination_new", 1),        # angka sebagai boolean
            ("reasons", "Rekening baru"),  # bukan list
        ]
        for field, nilai in salah:
            data = self.contoh()
            data[field] = nilai
            with self.subTest(field=field, nilai=nilai):
                with self.assertRaises(ValueError):
                    db.save_transaction(self.path, data)
        self.assertEqual(db.list_transactions(self.path), [])

    def test_constraint_menolak_nilai_di_luar_batas(self):
        buruk = self.contoh()
        buruk["score"] = 101
        with self.assertRaises(sqlite3.IntegrityError):
            db.save_transaction(self.path, buruk)
        self.assertEqual(db.list_transactions(self.path), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)