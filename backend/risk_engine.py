"""Logika validasi input dan skor risiko BankGuard (data fiktif, hanya simulasi).

Aturan skor (PRD bagian 6):
  - Rekening tujuan baru                              +40
  - Nominal LEBIH DARI 3 kali rata-rata historis      +35
  - LEBIH DARI 3 transfer dalam 10 menit              +25
Kategori: 0-39 RENDAH, 40-59 SEDANG, 60-100 TINGGI.
Tepat 3 kali rata-rata atau tepat 3 transfer TIDAK menambah skor.
"""

MAX_AMOUNT = 10**12        # batas nominal & rata-rata (PRD bagian 7)
MAX_TRANSFERS = 10**6      # batas frekuensi
MAX_USER_ID_LEN = 64

SKOR_TUJUAN_BARU = 40
SKOR_NOMINAL = 35
SKOR_FREKUENSI = 25


def hitung_skor(amount, historical_average, destination_new, transfers_10min):
    """Hitung skor, kategori dan alasan. Input harus sudah tervalidasi."""
    skor = 0
    alasan = []

    if destination_new:
        skor += SKOR_TUJUAN_BARU
        alasan.append("Rekening tujuan baru")
    if amount > 3 * historical_average:
        skor += SKOR_NOMINAL
        alasan.append("Nominal tidak biasa (lebih dari 3 kali rata-rata historis)")
    if transfers_10min > 3:
        skor += SKOR_FREKUENSI
        alasan.append("Frekuensi transfer tinggi (lebih dari 3 dalam 10 menit)")

    if skor >= 60:
        level = "TINGGI"
    elif skor >= 40:
        level = "SEDANG"
    else:
        level = "RENDAH"

    return {"score": skor, "level": level, "reasons": alasan}


def _is_int(value):
    # bool adalah turunan int di Python, jadi True/False harus ditolak eksplisit
    return isinstance(value, int) and not isinstance(value, bool)


def validate_transaction(data):
    """Validasi body JSON. Return (data_bersih, daftar_error)."""
    if not isinstance(data, dict):
        return None, ["Body harus berupa objek JSON"]

    errors = []
    clean = {}

    user_id = data.get("user_id")
    if not isinstance(user_id, str) or not (1 <= len(user_id.strip()) <= MAX_USER_ID_LEN):
        errors.append(f"user_id wajib teks 1-{MAX_USER_ID_LEN} karakter")
    else:
        clean["user_id"] = user_id.strip()

    for field, label in (("amount", "amount (nominal)"),
                         ("historical_average", "historical_average (rata-rata historis)")):
        value = data.get(field)
        if not _is_int(value) or not (1 <= value <= MAX_AMOUNT):
            errors.append(f"{label} wajib bilangan bulat 1-{MAX_AMOUNT}")
        else:
            clean[field] = value

    dest = data.get("destination_new")
    if not isinstance(dest, bool):
        errors.append("destination_new wajib true atau false")
    else:
        clean["destination_new"] = dest

    freq = data.get("transfers_10min")
    if not _is_int(freq) or not (1 <= freq <= MAX_TRANSFERS):
        errors.append(f"transfers_10min wajib bilangan bulat 1-{MAX_TRANSFERS}")
    else:
        clean["transfers_10min"] = freq

    if errors:
        return None, errors
    return clean, []
