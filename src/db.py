"""SQLite storage for disputes."""
import sqlite3

_SCHEMA = """
CREATE TABLE IF NOT EXISTS claims (
    id INTEGER PRIMARY KEY,
    notice_date TEXT,
    amount_cents INTEGER,
    new_account INTEGER,
    pos_debit INTEGER,
    foreign_txn INTEGER,
    outcome TEXT CHECK(outcome IN ('credit','deny')),
    decision_reason TEXT
);
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY,
    claim_id INTEGER REFERENCES claims(id),
    event_date TEXT,
    event_type TEXT CHECK(event_type IN (
        'doc_uploaded','processor_confirmed','merchant_response',
        'customer_contacted','customer_responded','provisional_credit')),
    note TEXT
);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(_SCHEMA)
    return conn


def close_claim(conn, claim_id, outcome, reason):
    if not reason or not str(reason).strip():
        raise ValueError("reason is required")
    if outcome not in ("credit", "deny"):
        raise ValueError(f"outcome must be 'credit' or 'deny', got {outcome!r}")
    cur = conn.execute(
        "UPDATE claims SET outcome = ?, decision_reason = ? "
        "WHERE id = ? AND outcome IS NULL",
        (outcome, reason, claim_id),
    )
    if cur.rowcount == 0:
        raise ValueError(f"claim {claim_id} not found or already closed")
    conn.commit()