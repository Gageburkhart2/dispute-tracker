import sqlite3
from datetime import date

import pytest

from src.db import add_entry, add_event, close_claim, connect, create_claim


@pytest.fixture
def conn_with_claim():
    conn = connect(":memory:")
    conn.execute(
        "INSERT INTO claims (notice_date, amount_cents) VALUES ('2027-03-01', 1234)"
    )
    conn.commit()
    return conn


def test_insert_and_read_back(conn_with_claim):
    conn = conn_with_claim
    conn.execute(
        "INSERT INTO events (claim_id, event_date, event_type, note) "
        "VALUES (1, '2027-03-02', 'doc_uploaded', 'customer sent receipt')"
    )
    conn.commit()
    assert conn.execute("SELECT notice_date, amount_cents FROM claims").fetchone() == ("2027-03-01", 1234)
    assert conn.execute(
        "SELECT claim_id, event_date, event_type, note FROM events"
    ).fetchone() == (1, "2027-03-02", "doc_uploaded", "customer sent receipt")


def test_invalid_event_type_raises(conn_with_claim):
    conn = conn_with_claim
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO events (claim_id, event_date, event_type) "
            "VALUES (1, '2027-03-02', 'bogus_type')"
        )


def test_create_and_add_event(conn_with_claim):
    conn = conn_with_claim
    claim_id = create_claim(conn, date(2027, 3, 1), 1234, new_account=True, pos_debit=False, foreign_txn=True)
    assert conn.execute(
        "SELECT notice_date, amount_cents, new_account, pos_debit, foreign_txn FROM claims WHERE id = ?",
        (claim_id,),
    ).fetchone() == ("2027-03-01", 1234, 1, 0, 1)
    event_id = add_event(conn, claim_id, date(2027, 3, 2), "doc_uploaded", "receipt")
    assert conn.execute(
        "SELECT claim_id, event_date, event_type, note FROM events WHERE id = ?", (event_id,)
    ).fetchone() == (claim_id, "2027-03-02", "doc_uploaded", "receipt")


def test_create_claim_nonpositive_amount_raises():
    conn = connect(":memory:")
    with pytest.raises(ValueError):
        create_claim(conn, date(2027, 3, 1), 0)
    with pytest.raises(ValueError):
        create_claim(conn, date(2027, 3, 1), -5)


def test_close_claim_empty_reason_raises(conn_with_claim):
    conn = conn_with_claim
    with pytest.raises(ValueError):
        close_claim(conn, 1, "deny", "")


def test_event_missing_claim_raises(conn_with_claim):
    conn = conn_with_claim
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO events (claim_id, event_date, event_type) "
            "VALUES (999, '2027-03-02', 'doc_uploaded')"
        )


def test_close_missing_claim_raises():
    conn = connect(":memory:")
    with pytest.raises(ValueError):
        close_claim(conn, 999, "credit", "ok")


def test_close_twice_raises(conn_with_claim):
    conn = conn_with_claim
    close_claim(conn, 1, "credit", "first")
    with pytest.raises(ValueError):
        close_claim(conn, 1, "credit", "second")


def test_add_entry_round_trip(conn_with_claim):
    entry_id = add_entry(conn_with_claim, 1, date(2027, 3, 5), "provisional_credit", 1234)
    row = conn_with_claim.execute(
        "SELECT claim_id, entry_date, entry_type, amount_cents FROM ledger WHERE id = ?",
        (entry_id,),
    ).fetchone()
    assert row == (1, "2027-03-05", "provisional_credit", 1234)


def test_add_entry_invalid_type_raises(conn_with_claim):
    with pytest.raises(sqlite3.IntegrityError):
        add_entry(conn_with_claim, 1, date(2027, 3, 5), "bogus_type", 500)


def test_add_entry_nonpositive_amount_raises(conn_with_claim):
    with pytest.raises(sqlite3.IntegrityError):
        add_entry(conn_with_claim, 1, date(2027, 3, 5), "recovery", 0)


def test_entry_missing_claim_raises(conn_with_claim):
    with pytest.raises(sqlite3.IntegrityError):
        add_entry(conn_with_claim, 999, date(2027, 3, 5), "fee_credit", 500)


def test_close_none_outcome_raises(conn_with_claim):
    conn = conn_with_claim
    with pytest.raises(ValueError):
        close_claim(conn, 1, None, "reason given")