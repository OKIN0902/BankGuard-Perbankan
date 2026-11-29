from backend.risk_engine import hitung_skor, validate_transaction

BASE = {"user_id": "USER-001", "amount": 10_000_000, "historical_average": 500_000,
        "destination_new": True, "transfers_10min": 1}


def test_contoh_wajib_prd():
    h = hitung_skor(10_000_000, 500_000, True, 1)
    assert h["score"] == 75 and h["level"] == "TINGGI"
    assert len(h["reasons"]) == 2


def test_delapan_skor_wajib():
    # (amount, avg, dest_new, freq) -> skor
    kasus = {
        0: (100, 100, False, 1),
        25: (100, 100, False, 4),
        35: (301, 100, False, 1),
        40: (100, 100, True, 1),
        60: (301, 100, False, 4),
        65: (100, 100, True, 4),
        75: (301, 100, True, 1),
        100: (301, 100, True, 4),
    }
    for skor, args in kasus.items():
        assert hitung_skor(*args)["score"] == skor, skor


def test_kategori_batas():
    assert hitung_skor(100, 100, False, 4)["level"] == "RENDAH"   # 25
    assert hitung_skor(100, 100, True, 1)["level"] == "SEDANG"    # 40
    assert hitung_skor(301, 100, False, 4)["level"] == "TINGGI"   # 60


def test_batas_tepat_tidak_menambah_skor():
    assert hitung_skor(300, 100, False, 3)["score"] == 0   # tepat 3x & tepat 3 transfer
    assert hitung_skor(301, 100, False, 1)["score"] == 35
    assert hitung_skor(100, 100, False, 4)["score"] == 25


def test_validasi_valid():
    clean, errs = validate_transaction(dict(BASE))
    assert errs == [] and clean["user_id"] == "USER-001"


def test_validasi_menolak_input_salah():
    buruk = [
        {**BASE, "user_id": ""},
        {**BASE, "user_id": "x" * 65},
        {**BASE, "amount": 0},
        {**BASE, "amount": 10**12 + 1},
        {**BASE, "amount": "100"},
        {**BASE, "amount": True},
        {**BASE, "amount": 1.5},
        {**BASE, "historical_average": -5},
        {**BASE, "destination_new": 1},
        {**BASE, "transfers_10min": 0},
        {**BASE, "transfers_10min": 10**6 + 1},
        {"user_id": "A"},
        [],
    ]
    for data in buruk:
        clean, errs = validate_transaction(data)
        assert clean is None and errs, data


def test_validasi_batas_atas_diterima():
    clean, errs = validate_transaction({**BASE, "amount": 10**12, "transfers_10min": 10**6})
    assert errs == []
