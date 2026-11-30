import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path

SCHEMA_PATH = Path(__file__).with_name("schema.sql")

INT_FIELDS = ("amount", "historical_average", "transfers_10min", "score")
REQUIRED_FIELDS = (
    "user_id", "amount", "historical_average", "destination_new",
    "transfers_10min", "score", "level", "reasons",
)


def get_connection(db_path):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path):
    """Buat folder database (jika belum ada) dan tabel transactions.
    Tidak menghapus data yang sudah ada."""
    if str(db_path) != ":memory:":
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = get_connection(db_path)
    try:
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        conn.commit()
    finally:
        conn.close()


def _validate_types(transaction):
    if not isinstance(transaction, dict):
        raise ValueError("transaction harus dictionary")
    missing = [f for f in REQUIRED_FIELDS if f not in transaction]
    if missing:
        raise ValueError(f"Field transaksi belum lengkap: {', '.join(missing)}")
    if not isinstance(transaction["user_id"], str):
        raise ValueError("user_id harus string")
    for f in INT_FIELDS:
        v = transaction[f]
        if isinstance(v, bool) or not isinstance(v, int):
            raise ValueError(f"{f} harus bilangan bulat")
    if not isinstance(transaction["destination_new"], bool):
        raise ValueError("destination_new harus boolean")
    if not isinstance(transaction["level"], str):
        raise ValueError("level harus string")
    reasons = transaction["reasons"]
    if not isinstance(reasons, list) or not all(isinstance(r, str) for r in reasons):
        raise ValueError("reasons harus list berisi string")


def save_transaction(db_path, transaction: dict) -> str:
    """Simpan input + score, level, reasons. id (UUID4) dan created_at
    (UTC ISO) dibuat di sini. Mengembalikan id."""
    _validate_types(transaction)
    row = {
        "id": str(uuid.uuid4()),
        "user_id": transaction["user_id"],
        "amount": transaction["amount"],
        "historical_average": transaction["historical_average"],
        "destination_new": 1 if transaction["destination_new"] else 0,
        "transfers_10min": transaction["transfers_10min"],
        "score": transaction["score"],
        "level": transaction["level"],
        "reasons": json.dumps(transaction["reasons"], ensure_ascii=False),
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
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
    return row["id"]


def list_transactions(db_path, limit=100):
    """Paling baru dahulu, maksimal 100 (FR-02)."""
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


def get_transaction(db_path, transaction_id):
    """Baca record berdasarkan ID, termasuk ketika daftar terbaru sudah penuh."""
    conn = get_connection(db_path)
    try:
        row = conn.execute("SELECT * FROM transactions WHERE id = ?", (transaction_id,)).fetchone()
    finally:
        conn.close()
    return _to_dict(dict(row)) if row is not None else None


def _to_dict(row):
    d = dict(row)
    d["destination_new"] = bool(d["destination_new"])  # API memakai boolean
    d["reasons"] = json.loads(d["reasons"])            # API memakai list
    return d