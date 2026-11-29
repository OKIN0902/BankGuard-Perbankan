import sqlite3
import tempfile
import unittest
from pathlib import Path

import database as db


class TestPersistence(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = str(Path(self.tmp.name) / "bankguard_test.db")
        db.init_db(self.path)

    def tearDown(self):
        self.tmp.cleanup()

    def contoh(self, user="USER-001"):
        return dict(user_id=user, amount=10_000_000, historical_average=500_000,
                    destination_new=True, transfers_10min=1, score=75,
                    level="TINGGI",
                    reasons=["Rekening tujuan baru", "Nominal tidak biasa"])

    def test_data_tetap_ada_setelah_restart(self):
        saved = db.save_transaction(self.path, **self.contoh())
        # "restart": tidak ada koneksi tersisa, init_db dipanggil lagi
        db.init_db(self.path)
        hasil = db.list_transactions(self.path)
        self.assertEqual(len(hasil), 1)
        self.assertEqual(hasil[0]["id"], saved["id"])
        self.assertEqual(hasil[0]["score"], 75)
        self.assertEqual(hasil[0]["level"], "TINGGI")
        self.assertIs(hasil[0]["destination_new"], True)
        self.assertEqual(hasil[0]["reasons"],
                         ["Rekening tujuan baru", "Nominal tidak biasa"])

    def test_init_db_berulang_tidak_menghapus_data(self):
        db.save_transaction(self.path, **self.contoh())
        db.init_db(self.path)
        db.init_db(self.path)
        self.assertEqual(len(db.list_transactions(self.path)), 1)

    def test_maksimal_100_terbaru(self):
        for i in range(105):
            db.save_transaction(self.path, **self.contoh(f"USER-{i:03d}"))
        hasil = db.list_transactions(self.path)
        self.assertEqual(len(hasil), 100)
        self.assertEqual(hasil[0]["user_id"], "USER-104")  # terbaru di atas

    def test_parameter_sql_menahan_injection(self):
        nakal = "x'); DROP TABLE transactions;--"
        self.assertEqual(
            db.save_transaction(self.path, **self.contoh(nakal))["user_id"], nakal)
        hasil = db.list_transactions(self.path)  # tabel masih ada
        self.assertEqual(hasil[0]["user_id"], nakal)

    def test_constraint_menolak_data_buruk(self):
        buruk = self.contoh()
        buruk["score"] = 101
        with self.assertRaises(sqlite3.IntegrityError):
            db.save_transaction(self.path, **buruk)
        self.assertEqual(db.list_transactions(self.path), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)