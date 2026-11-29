import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path

SCHEMA_PATH = Path(__file__).with_name("schema.sql")


def get_connection(db_path):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path):
    """Buat tabel transactions jika belum ada (aman dipanggil berulang)."""
    conn = get_connection(db_path)
    try:
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        conn.commit()
    finally:
        conn.close()


def save_transaction(db_path, user_id, amount, historical_average,
                     destination_new, transfers_10min, score, level, reasons):
    """Simpan satu transaksi + hasil analisis. Mengembalikan dict lengkap."""
    row = {
        "id": str(uuid.uuid4()),
        "user_id": user_id,
        "amount": int(amount),
        "historical_average": int(historical_average),
        "destination_new": 1 if destination_new else 0,
        "transfers_10min": int(transfers_10min),
        "score": int(score),
        "level": level,
        "reasons": json.dumps(reasons, ensure_ascii=False),
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    conn = get_connection(db_path)
    try:
        conn.execute(
            """INSERT INTO transactions
               (id, user_id, amount, historical_average, destination_new,
                transfers_10min, score, level, reasons, created_at)
               VALUES (:id, :user_id, :amount, :historical_average,
                       :destination_new, :transfers_10min, :score, :level,
                       :reasons, :created_at)""",
            row,
        )
        conn.commit()
    finally:
        conn.close()
    return _to_dict(row)


def list_transactions(db_path, limit=100):
    """Maksimal 100 transaksi terbaru (FR-02)."""
    limit = max(1, min(int(limit), 100))
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            "SELECT * FROM transactions ORDER BY created_at DESC, rowid DESC LIMIT ?",
            (limit,),
        ).fetchall()
    finally:
        conn.close()
    return [_to_dict(dict(r)) for r in rows]


def _to_dict(row):
    d = dict(row)
    d["destination_new"] = bool(d["destination_new"])  # API memakai boolean
    d["reasons"] = json.loads(d["reasons"])            # API memakai array
    return d