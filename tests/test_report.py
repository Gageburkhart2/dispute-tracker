from datetime import date

from src.db import add_event, close_claim, connect, create_claim
from src.report import report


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


def test_report_empty_when_nothing_flagged():
    conn = connect(":memory:")
    create_claim(conn, date(2027, 3, 2), 5000)
    assert report(conn, date(2027, 3, 2)) == []