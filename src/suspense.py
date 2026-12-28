"""Suspense report for claims with outstanding balances."""
import argparse
import os
from datetime import date

from .db import connect
from .flags import flags

_CREDIT_TYPES = ("provisional_credit", "fee_credit", "interest_credit")
_DEBIT_TYPES = ("reversal", "charge_off", "recovery")


def _bucket(age):
    if age <= 29:
        return "0-29"
    if age <= 44:
        return "30-44"
    if age <= 59:
        return "45-59"
    return "60+"


def suspense(conn, as_of):
    """Return dicts for claims with outstanding balance, ignoring later ledger entries.

    outstanding = sum(provisional_credit, fee_credit, interest_credit)
                  - sum(reversal, charge_off, recovery), entries dated on or
                  before as_of only. A claim is closed only if it has an outcome
    and closed_date <= as_of.
    Categories (first match): leftover_fee_interest, closed_not_cleared,
    processing_problem, waiting.
    Sorted closed first by days_since_close descending, then open by age descending.
    """
    claims = conn.execute(
        "SELECT id, outcome, closed_date FROM claims"
    ).fetchall()
    as_of_iso = as_of.isoformat()
    out = []
    for claim_id, outcome, closed_date in claims:
        entries = conn.execute(
            "SELECT entry_type, entry_date, amount_cents FROM ledger "
            "WHERE claim_id = ? AND entry_date <= ?",
            (claim_id, as_of_iso),
        ).fetchall()
        credits = sum(a for t, _, a in entries if t in _CREDIT_TYPES)
        debits = sum(a for t, _, a in entries if t in _DEBIT_TYPES)
        outstanding = credits - debits
        if outstanding <= 0:
            continue
        credit_dates = [date.fromisoformat(d) for t, d, a in entries if t in _CREDIT_TYPES]
        age = (as_of - min(credit_dates)).days
        fee_interest = sum(a for t, _, a in entries if t in ("fee_credit", "interest_credit"))
        closed = (outcome is not None and closed_date is not None
                  and date.fromisoformat(closed_date) <= as_of)
        days_since_close = (as_of - date.fromisoformat(closed_date)).days if closed else None
        if closed and outstanding <= fee_interest:
            category = "leftover_fee_interest"
        elif closed:
            category = "closed_not_cleared"
        elif "unconfirmed_upload" in flags(conn, claim_id, as_of):
            category = "processing_problem"
        else:
            category = "waiting"
        out.append({
            "claim_id": claim_id,
            "outstanding": outstanding,
            "age": age,
            "bucket": _bucket(age),
            "days_since_close": days_since_close,
            "category": category,
        })
    out.sort(key=lambda r: (r["days_since_close"] is None,
                            -(r["days_since_close"] if r["days_since_close"] is not None else r["age"])))
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("db_path")
    parser.add_argument("--as-of", type=date.fromisoformat, default=date.today(),
                        help="YYYY-MM-DD (default: today)")
    args = parser.parse_args(argv)
    if not os.path.exists(args.db_path):
        parser.error(f"no such database: {args.db_path}")
    conn = connect(args.db_path)
    rows = suspense(conn, args.as_of)
    for row in rows:
        line = (f"claim {row['claim_id']} outstanding ${row['outstanding'] / 100:.2f} "
                f"category {row['category']} bucket {row['bucket']} age {row['age']} days")
        if row["days_since_close"] is not None:
            line += f" closed {row['days_since_close']} days ago"
        print(line)
    if not rows:
        print("Nothing outstanding.")


if __name__ == "__main__":
    main()