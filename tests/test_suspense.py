from datetime import date

from src.db import add_entry, add_event, close_claim, connect, create_claim
from src.suspense import suspense


def test_leftover_fee_interest():
    conn = connect(":memory:")
    cid = create_claim(conn, date(2027, 3, 1), 5000)
    add_entry(conn, cid, date(2027, 3, 5), "fee_credit", 150)
    add_entry(conn, cid, date(2027, 3, 6), "interest_credit", 100)
    close_claim(conn, cid, "credit", "resolved", closed_date=date(2027, 3, 11))

    rows = suspense(conn, date(2027, 3, 15))
    assert len(rows) == 1
    row = rows[0]
    assert row["claim_id"] == cid
    assert row["outstanding"] == 250
    assert row["days_since_close"] == 4
    assert row["category"] == "leftover_fee_interest"


def test_closed_not_cleared():
    conn = connect(":memory:")
    cid = create_claim(conn, date(2027, 3, 1), 5000)
    add_entry(conn, cid, date(2027, 3, 5), "provisional_credit", 500)
    add_entry(conn, cid, date(2027, 3, 6), "fee_credit", 100)
    close_claim(conn, cid, "credit", "resolved", closed_date=date(2027, 3, 11))

    rows = suspense(conn, date(2027, 3, 15))
    assert len(rows) == 1
    row = rows[0]
    assert row["claim_id"] == cid
    assert row["outstanding"] == 600
    assert row["days_since_close"] == 4
    assert row["category"] == "closed_not_cleared"


def test_processing_problem():
    conn = connect(":memory:")
    cid = create_claim(conn, date(2027, 3, 1), 5000)
    add_event(conn, cid, date(2027, 3, 2), "doc_uploaded")
    add_entry(conn, cid, date(2027, 3, 3), "provisional_credit", 5000)

    rows = suspense(conn, date(2027, 3, 15))
    assert len(rows) == 1
    row = rows[0]
    assert row["claim_id"] == cid
    assert row["outstanding"] == 5000
    assert row["days_since_close"] is None
    assert row["category"] == "processing_problem"


def test_waiting():
    conn = connect(":memory:")
    cid = create_claim(conn, date(2027, 3, 1), 5000)
    add_entry(conn, cid, date(2027, 3, 3), "provisional_credit", 5000)

    rows = suspense(conn, date(2027, 3, 15))
    assert len(rows) == 1
    row = rows[0]
    assert row["claim_id"] == cid
    assert row["outstanding"] == 5000
    assert row["days_since_close"] is None
    assert row["category"] == "waiting"


def test_fully_cleared_claim_excluded():
    conn = connect(":memory:")
    cid = create_claim(conn, date(2027, 3, 1), 5000)
    add_entry(conn, cid, date(2027, 3, 5), "provisional_credit", 5000)
    add_entry(conn, cid, date(2027, 3, 6), "reversal", 5000)

    assert suspense(conn, date(2027, 3, 15)) == []