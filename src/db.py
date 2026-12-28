"""SQLite storage for disputes."""
import sqlite3
from datetime import date

_SCHEMA = """
CREATE TABLE IF NOT EXISTS claims (
    id INTEGER PRIMARY KEY,
    notice_date TEXT,
    amount_cents INTEGER,
    new_account INTEGER,
    pos_debit INTEGER,
    foreign_txn INTEGER,
    outcome TEXT CHECK(outcome IN ('credit','deny')),
    decision_reason TEXT,
    closed_date TEXT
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
CREATE TABLE IF NOT EXISTS ledger (
    id INTEGER PRIMARY KEY,
    claim_id INTEGER REFERENCES claims(id),
    entry_date TEXT,
    amount_cents INTEGER CHECK(amount_cents > 0),
    entry_type TEXT CHECK(entry_type IN (
        'provisional_credit','fee_credit','interest_credit',
        'reversal','charge_off','recovery'))
);
"""


def connect(path):
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(_SCHEMA)
    return conn


def create_claim(conn, notice_date, amount_cents, new_account=False, pos_debit=False, foreign_txn=False):
    if amount_cents <= 0:
        raise ValueError("amount_cents must be positive")
    cur = conn.execute(
        "INSERT INTO claims (notice_date, amount_cents, new_account, pos_debit, foreign_txn) "
        "VALUES (?, ?, ?, ?, ?)",
        (notice_date.isoformat(), amount_cents, int(new_account), int(pos_debit), int(foreign_txn)),
    )
    conn.commit()
    return cur.lastrowid


def add_event(conn, claim_id, event_date, event_type, note=""):
    cur = conn.execute(
        "INSERT INTO events (claim_id, event_date, event_type, note) VALUES (?, ?, ?, ?)",
        (claim_id, event_date.isoformat(), event_type, note),
    )
    conn.commit()
    return cur.lastrowid


def add_entry(conn, claim_id, entry_date, entry_type, amount_cents):
    cur = conn.execute(
        "INSERT INTO ledger (claim_id, entry_date, entry_type, amount_cents) "
        "VALUES (?, ?, ?, ?)",
        (claim_id, entry_date.isoformat(), entry_type, amount_cents),
    )
    conn.commit()
    return cur.lastrowid


def close_claim(conn, claim_id, outcome, reason, closed_date=None):
    if not reason or not str(reason).strip():
        raise ValueError("reason is required")
    if outcome not in ("credit", "deny"):
        raise ValueError(f"outcome must be 'credit' or 'deny', got {outcome!r}")
    if closed_date is None:
        closed_date = date.today()
    cur = conn.execute(
        "UPDATE claims SET outcome = ?, decision_reason = ?, closed_date = ? "
        "WHERE id = ? AND outcome IS NULL",
        (outcome, reason, closed_date.isoformat(), claim_id),
    )
    if cur.rowcount == 0:
        raise ValueError(f"claim {claim_id} not found or already closed")
    conn.commit()