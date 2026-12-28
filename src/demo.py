"""Populate demo.db with sample claims."""
import os
from datetime import date

from .db import add_entry, add_event, close_claim, connect, create_claim

DB_PATH = "demo.db"


def main():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    conn = connect(DB_PATH)

    # Unconfirmed upload: flagged once past +1 business day (processing_problem).
    cid = create_claim(conn, date(2027, 3, 2), 4999)
    add_event(conn, cid, date(2027, 3, 2), "doc_uploaded", "Customer mailed a receipt")
    add_entry(conn, cid, date(2027, 3, 3), "provisional_credit", 4999)

    # Unanswered customer contact: flagged once past +5 business days (waiting).
    cid = create_claim(conn, date(2027, 3, 1), 12000)
    add_event(conn, cid, date(2027, 3, 1), "customer_contacted", "Asked for transaction details")
    add_entry(conn, cid, date(2027, 3, 5), "provisional_credit", 12000)

    # New-account claim (90-day resolution window); no ledger entries yet.
    cid = create_claim(conn, date(2027, 2, 15), 85000, new_account=True)
    add_event(conn, cid, date(2027, 2, 16), "doc_uploaded", "ATM fee screenshot")
    add_event(conn, cid, date(2027, 2, 18), "processor_confirmed", "Confirmed by processor")

    # Closed claim, credited but never cleared (closed_not_cleared).
    cid = create_claim(conn, date(2027, 1, 10), 30000, pos_debit=True)
    add_event(conn, cid, date(2027, 1, 12), "doc_uploaded", "Store receipt")
    add_event(conn, cid, date(2027, 1, 14), "merchant_response", "Merchant issued refund")
    add_entry(conn, cid, date(2027, 1, 20), "provisional_credit", 30000)
    close_claim(conn, cid, "credit", "Merchant confirmed duplicate charge",
                closed_date=date(2027, 1, 25))

    # Closed claim with residual fee/interest credit (leftover_fee_interest).
    cid = create_claim(conn, date(2027, 1, 20), 5000)
    add_entry(conn, cid, date(2027, 2, 1), "fee_credit", 1200)
    add_entry(conn, cid, date(2027, 2, 1), "interest_credit", 850)
    close_claim(conn, cid, "credit", "Fee and interest credited",
                closed_date=date(2027, 2, 15))

    conn.close()
    print(f"Wrote {DB_PATH} with 5 claims.")


if __name__ == "__main__":
    main()