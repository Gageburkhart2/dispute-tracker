from datetime import date

from src.db import add_entry, close_claim, connect
from src.flags import flags


def _claim(conn):
    conn.execute(
        "INSERT INTO claims (notice_date, amount_cents, new_account, pos_debit, foreign_txn) "
        "VALUES ('2027-03-01', 1000, 0, 0, 0)"
    )


def _event(conn, day, etype):
    conn.execute(
        "INSERT INTO events (claim_id, event_date, event_type) VALUES (1, ?, ?)", (day, etype)
    )


def test_unconfirmed_upload():
    conn = connect(":memory:")
    _claim(conn)
    _event(conn, "2027-03-02", "doc_uploaded")
    # +1 business day after Tue 03-02 is 03-03
    assert "unconfirmed_upload" not in flags(conn, 1, date(2027, 3, 3))
    assert "unconfirmed_upload" in flags(conn, 1, date(2027, 3, 4))


def test_partial_confirmation_clears_only_oldest_upload():
    conn = connect(":memory:")
    _claim(conn)
    _event(conn, "2027-03-02", "doc_uploaded")
    _event(conn, "2027-03-03", "doc_uploaded")
    _event(conn, "2027-03-04", "processor_confirmed")  # clears the 03-02 upload
    # 03-03 upload still uncleared; +1 business day is 03-04, as_of 03-05 exceeds it
    assert "unconfirmed_upload" in flags(conn, 1, date(2027, 3, 5))


def test_no_customer_response():
    conn = connect(":memory:")
    _claim(conn)
    _event(conn, "2027-03-02", "customer_contacted")
    # +5 business days after 03-02 is 03-09
    assert "no_customer_response" not in flags(conn, 1, date(2027, 3, 9))
    assert "no_customer_response" in flags(conn, 1, date(2027, 3, 10))


def test_provisional_due():
    conn = connect(":memory:")
    _claim(conn)
    # provisional deadline 2027-03-15; flagged when as_of >= 03-12
    assert "provisional_due" not in flags(conn, 1, date(2027, 3, 11))
    assert "provisional_due" in flags(conn, 1, date(2027, 3, 12))
    _event(conn, "2027-03-10", "provisional_credit")
    assert "provisional_due" not in flags(conn, 1, date(2027, 3, 12))


def test_provisional_due_suppressed_by_ledger_entry():
    conn = connect(":memory:")
    _claim(conn)
    add_entry(conn, 1, date(2027, 3, 14), "provisional_credit", 1000)
    # Ledger entry dated 03-14 is not visible as of 03-13, so still flagged.
    assert "provisional_due" in flags(conn, 1, date(2027, 3, 13))
    # As of 03-14 the ledger row counts and suppresses the flag.
    assert "provisional_due" not in flags(conn, 1, date(2027, 3, 14))


def test_resolution_due():
    conn = connect(":memory:")
    _claim(conn)
    # final deadline 2027-04-15; flagged when as_of >= 04-08
    assert "resolution_due" not in flags(conn, 1, date(2027, 4, 7))
    assert "resolution_due" in flags(conn, 1, date(2027, 4, 8))


def test_closed_claim_returns_empty():
    conn = connect(":memory:")
    _claim(conn)
    close_claim(conn, 1, "credit", "done")
    assert flags(conn, 1, date(2027, 4, 20)) == []