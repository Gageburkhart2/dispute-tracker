"""Report claims that need attention as of a given date."""
import argparse
import os
import sys
from datetime import date

from .db import connect
from .deadlines import deadlines
from .flags import flags


def report(conn, as_of, holidays=()):
    """Return (claim_id, notice_date, amount_cents, flags, next_due) for flagged open claims."""
    rows = conn.execute(
        "SELECT id, notice_date, amount_cents, new_account, pos_debit, foreign_txn "
        "FROM claims WHERE outcome IS NULL"
    ).fetchall()
    out = []
    for claim_id, notice_date, amount_cents, new_account, pos_debit, foreign_txn in rows:
        f = flags(conn, claim_id, as_of, holidays)
        if not f:
            continue
        dl = deadlines(date.fromisoformat(notice_date), new_account=bool(new_account),
                       pos_debit=bool(pos_debit), foreign=bool(foreign_txn),
                       holidays=holidays)
        next_due = dl["provisional_credit"] if "provisional_due" in f else dl["final_resolution"]
        out.append((claim_id, notice_date, amount_cents, f, next_due))
    out.sort(key=lambda r: (r[4], r[0]))
    return out


def _age_bucket(days):
    if days <= 7:
        return "0-7"
    if days <= 30:
        return "8-30"
    return "31+"


def suspense(conn, as_of):
    """Return (claim_id, notice_date, amount_cents, days_since_close, bucket) for all claims.

    A claim counts as closed only if it has an outcome and closed_date <= as_of.
    Closed claims come first ordered by days_since_close (largest first),
    then open claims by age (largest first).
    """
    rows = conn.execute(
        "SELECT id, notice_date, amount_cents, outcome, closed_date FROM claims"
    ).fetchall()
    out = []
    for claim_id, notice_date, amount_cents, outcome, closed_date in rows:
        notice = date.fromisoformat(notice_date)
        age = (as_of - notice).days
        bucket = _age_bucket(age)
        if outcome is not None and closed_date is not None and date.fromisoformat(closed_date) <= as_of:
            days_since_close = (as_of - date.fromisoformat(closed_date)).days
        else:
            days_since_close = None
        out.append((claim_id, notice_date, amount_cents, days_since_close, bucket))
    out.sort(key=lambda r: (r[3] is None, -(r[3] if r[3] is not None else (as_of - date.fromisoformat(r[1])).days)))
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("db_path")
    parser.add_argument("--as-of", type=date.fromisoformat, default=date.today(),
                        help="YYYY-MM-DD (default: today)")
    parser.add_argument("--holiday", type=date.fromisoformat, action="append", default=[],
                        help="YYYY-MM-DD; repeatable")
    args = parser.parse_args(argv)
    if not os.path.exists(args.db_path):
        parser.error(f"no such database: {args.db_path}")
    conn = connect(args.db_path)
    rows = report(conn, args.as_of, args.holiday)
    for claim_id, notice_date, amount_cents, f, next_due in rows:
        overdue = " OVERDUE" if args.as_of > next_due else ""
        print(f"claim {claim_id} notice {notice_date} ${amount_cents / 100:.2f} "
              f"due {next_due}{overdue} needs attention: {', '.join(f)}")
    if not rows:
        print("Nothing needs attention.")


if __name__ == "__main__":
    main()