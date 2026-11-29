"""Logika validasi input dan skor risiko BankGuard (data fiktif, hanya simulasi).

Sesuai docs/contracts.md v0.2:
  - Rekening tujuan baru                              +40
  - Nominal LEBIH DARI 3 kali rata-rata historis      +35
  - LEBIH DARI 3 transfer dalam 10 menit              +25
Kategori: 0-39 RENDAH, 40-59 SEDANG, 60-100 TINGGI.
Tepat 3 kali rata-rata atau tepat 3 transfer TIDAK menambah skor.
"""

MAX_AMOUNT = 10**12
MAX_TRANSFERS = 10**6
MAX_USER_ID_LEN = 64


def _is_int(value):
    # bool adalah turunan int di Python, jadi True/False harus ditolak eksplisit
    return isinstance(value, int) and not isinstance(value, bool)


def _numeric_errors(amount, historical_average, destination_new, transfers_10min):
    errors = []
    for name, value in (("amount", amount), ("historical_average", historical_average)):
        if not _is_int(value) or not (1 <= value <= MAX_AMOUNT):
            errors.append(f"{name} wajib bilangan bulat 1-{MAX_AMOUNT}")
    if not isinstance(destination_new, bool):
        errors.append("destination_new wajib true atau false")
    if not _is_int(transfers_10min) or not (1 <= transfers_10min <= MAX_TRANSFERS):
        errors.append(f"transfers_10min wajib bilangan bulat 1-{MAX_TRANSFERS}")
    return errors


def score_transaction(amount, historical_average, destination_new, transfers_10min):
    """Hitung skor. Return dict {score, level, reasons}. Input salah -> ValueError."""
    errors = _numeric_errors(amount, historical_average, destination_new, transfers_10min)
    if errors:
        raise ValueError("; ".join(errors))

    score = 0
    reasons = []
    if destination_new:
        score += 40
        reasons.append("Rekening tujuan baru")
    if amount > 3 * historical_average:
        score += 35
        reasons.append("Nominal tidak biasa")
    if transfers_10min > 3:
        score += 25
        reasons.append("Frekuensi tinggi")

    if score >= 60:
        level = "TINGGI"
    elif score >= 40:
        level = "SEDANG"
    else:
        level = "RENDAH"
    return {"score": score, "level": level, "reasons": reasons}


def validate_transaction(data):
    """Validasi body JSON transaksi. Return (data_bersih, daftar_pesan_error)."""
    if not isinstance(data, dict):
        return None, ["Body harus berupa objek JSON"]

    errors = []
    user_id = data.get("user_id")
    if not isinstance(user_id, str) or not (1 <= len(user_id.strip()) <= MAX_USER_ID_LEN):
        errors.append(f"user_id wajib teks 1-{MAX_USER_ID_LEN} karakter")

    errors += _numeric_errors(data.get("amount"), data.get("historical_average"),
                              data.get("destination_new"), data.get("transfers_10min"))
    if errors:
        return None, errors

    return {
        "user_id": user_id.strip(),
        "amount": data["amount"],
        "historical_average": data["historical_average"],
        "destination_new": data["destination_new"],
        "transfers_10min": data["transfers_10min"],
    }, []
