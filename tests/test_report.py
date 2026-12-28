from datetime import date

from src.db import add_event, close_claim, connect, create_claim
from src.report import report, suspense


def test_report_lists_flagged_open_claims_oldest_first():
    conn = connect(":memory:")
    # Older notice, flagged: upload from 03-02 unconfirmed past +1 business day.
    old = create_claim(conn, date(2027, 3, 2), 5000)
    add_event(conn, old, date(2027, 3, 2), "doc_uploaded")
    # Newer notice, also flagged.
    new = create_claim(conn, date(2027, 3, 3), 7500)
    add_event(conn, new, date(2027, 3, 3), "doc_uploaded")
    # Unflagged open claim.
    quiet = create_claim(conn, date(2027, 3, 1), 1000)
    # Closed claim with a flag-worthy event is excluded.
    done = create_claim(conn, date(2027, 2, 1), 2000)
    add_event(conn, done, date(2027, 2, 1), "doc_uploaded")
    close_claim(conn, done, "credit", "resolved")

    rows = report(conn, date(2027, 3, 5))
    assert [r[0] for r in rows] == [old, new]
    assert rows[0][1] == "2027-03-02"
    assert rows[0][2] == 5000
    assert "unconfirmed_upload" in rows[0][3]


def test_overdue_claim_sorts_first():
    conn = connect(":memory:")
    # Old claim: final resolution 2027-02-19 (overdue as of 03-15).
    overdue = create_claim(conn, date(2027, 1, 5), 5000)
    # Recent claim: due 2027-04-24, not overdue.
    recent = create_claim(conn, date(2027, 3, 10), 7000)
    add_event(conn, recent, date(2027, 3, 10), "doc_uploaded")

    rows = report(conn, date(2027, 3, 15))
    assert [r[0] for r in rows] == [overdue, recent]
    assert rows[0][4] < date(2027, 3, 15) < rows[1][4]


def test_holiday_moves_next_due():
    conn = connect(":memory:")
    create_claim(conn, date(2027, 3, 1), 5000)  # provisional due 2027-03-15
    plain = report(conn, date(2027, 3, 13))
    with_holiday = report(conn, date(2027, 3, 13), holidays=[date(2027, 3, 10)])
    assert plain[0][4] == date(2027, 3, 15)
    assert with_holiday[0][4] == date(2027, 3, 16)


def test_suspense_closed_sorted_before_older_open():
    conn = connect(":memory:")
    # Open claim with an old notice date.
    old_open = create_claim(conn, date(2027, 1, 1), 5000)
    # Closed 10 days before as_of.
    closed = create_claim(conn, date(2027, 2, 1), 6000)
    close_claim(conn, closed, "credit", "resolved", closed_date=date(2027, 3, 1))
    # Outcome set but closed after as_of -> still treated as open.
    future_closed = create_claim(conn, date(2027, 1, 15), 7000)
    close_claim(conn, future_closed, "credit", "will close later", closed_date=date(2027, 3, 20))

    rows = suspense(conn, date(2027, 3, 11))
    ids = [r[0] for r in rows]
    assert ids[0] == closed               # closed 10 days ago sorts first
    assert rows[0][3] == 10
    assert ids[1] == old_open               # open claims by age, oldest first
    assert ids[2] == future_closed          # future-closed counts as open
    assert rows[1][3] is None
    assert rows[2][3] is None


def test_suspense_buckets():
    conn = connect(":memory:")
    fresh = create_claim(conn, date(2027, 3, 8), 1000)   # 3 days old -> 0-7
    mid = create_claim(conn, date(2027, 2, 20), 2000)    # 19 days old -> 8-30
    old = create_claim(conn, date(2027, 1, 1), 3000)     # 69 days old -> 31+
    rows = {r[0]: r for r in suspense(conn, date(2027, 3, 11))}
    assert rows[fresh][4] == "0-7"
    assert rows[mid][4] == "8-30"
    assert rows[old][4] == "31+"


def test_report_empty_when_nothing_flagged():
    conn = connect(":memory:")
    create_claim(conn, date(2027, 3, 2), 5000)
    assert report(conn, date(2027, 3, 2)) == []