"""Report claims that need attention as of a given date."""
import argparse
import os
import sys
from datetime import date

from .db import connect
from .flags import flags


def report(conn, as_of):
    """Return (claim_id, notice_date, amount_cents, flags) for open claims with flags."""
    rows = conn.execute(
        "SELECT id, notice_date, amount_cents FROM claims WHERE outcome IS NULL "
        "ORDER BY notice_date, id"
    ).fetchall()
    out = []
    for claim_id, notice_date, amount_cents in rows:
        f = flags(conn, claim_id, as_of)
        if f:
            out.append((claim_id, notice_date, amount_cents, f))
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("db_path")
    parser.add_argument("--as-of", default=date.today().isoformat(),
                        help="YYYY-MM-DD (default: today)")
    args = parser.parse_args(argv)
    if not os.path.exists(args.db_path):
        parser.error(f"no such database: {args.db_path}")
    conn = connect(args.db_path)
    rows = report(conn, date.fromisoformat(args.as_of))
    for claim_id, notice_date, amount_cents, f in rows:
        print(f"claim {claim_id} notice {notice_date} ${amount_cents / 100:.2f} "
              f"needs attention: {', '.join(f)}")
    if not rows:
        print("Nothing needs attention.")


if __name__ == "__main__":
    main()