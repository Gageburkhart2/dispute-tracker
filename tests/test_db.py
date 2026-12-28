import sqlite3

import pytest

from src.db import close_claim, connect


def test_insert_and_read_back():
    conn = connect(":memory:")
    conn.execute(
        "INSERT INTO claims (notice_date, amount_cents) VALUES ('2027-03-01', 1234)"
    )
    conn.execute(
        "INSERT INTO events (claim_id, event_date, event_type, note) "
        "VALUES (1, '2027-03-02', 'doc_uploaded', 'customer sent receipt')"
    )
    conn.commit()
    assert conn.execute("SELECT notice_date, amount_cents FROM claims").fetchone() == ("2027-03-01", 1234)
    assert conn.execute(
        "SELECT claim_id, event_date, event_type, note FROM events"
    ).fetchone() == (1, "2027-03-02", "doc_uploaded", "customer sent receipt")


def test_invalid_event_type_raises():
    conn = connect(":memory:")
    conn.execute("INSERT INTO claims (notice_date, amount_cents) VALUES ('2027-03-01', 1234)")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO events (claim_id, event_date, event_type) "
            "VALUES (1, '2027-03-02', 'bogus_type')"
        )


def test_close_claim_empty_reason_raises():
    conn = connect(":memory:")
    conn.execute("INSERT INTO claims (notice_date, amount_cents) VALUES ('2027-03-01', 1234)")
    with pytest.raises(ValueError):
        close_claim(conn, 1, "deny", "")


def test_event_missing_claim_raises():
    conn = connect(":memory:")
    conn.execute("INSERT INTO claims (notice_date, amount_cents) VALUES ('2027-03-01', 1234)")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO events (claim_id, event_date, event_type) "
            "VALUES (999, '2027-03-02', 'doc_uploaded')"
        )


def test_close_missing_claim_raises():
    conn = connect(":memory:")
    with pytest.raises(ValueError):
        close_claim(conn, 999, "credit", "ok")


def test_close_twice_raises():
    conn = connect(":memory:")
    conn.execute("INSERT INTO claims (notice_date, amount_cents) VALUES ('2027-03-01', 1234)")
    close_claim(conn, 1, "credit", "first")
    with pytest.raises(ValueError):
        close_claim(conn, 1, "credit", "second")


def test_close_none_outcome_raises():
    conn = connect(":memory:")
    conn.execute("INSERT INTO claims (notice_date, amount_cents) VALUES ('2027-03-01', 1234)")
    with pytest.raises(ValueError):
        close_claim(conn, 1, None, "reason given")