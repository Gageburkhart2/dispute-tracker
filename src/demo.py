"""Populate demo.db with sample claims."""
import os
from datetime import date

from .db import add_event, close_claim, connect, create_claim

DB_PATH = "demo.db"


def main():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    conn = connect(DB_PATH)

    # Unconfirmed upload: flagged once past +1 business day.
    cid = create_claim(conn, date(2027, 3, 2), 4999)
    add_event(conn, cid, date(2027, 3, 2), "doc_uploaded", "Customer mailed a receipt")

    # Unanswered customer contact: flagged once past +5 business days.
    cid = create_claim(conn, date(2027, 3, 1), 12000)
    add_event(conn, cid, date(2027, 3, 1), "customer_contacted", "Asked for transaction details")

    # New-account claim (90-day resolution window).
    cid = create_claim(conn, date(2027, 2, 15), 85000, new_account=True)
    add_event(conn, cid, date(2027, 2, 16), "doc_uploaded", "ATM fee screenshot")
    add_event(conn, cid, date(2027, 2, 18), "processor_confirmed", "Confirmed by processor")

    # Closed claim.
    cid = create_claim(conn, date(2027, 1, 10), 30000, pos_debit=True)
    add_event(conn, cid, date(2027, 1, 12), "doc_uploaded", "Store receipt")
    add_event(conn, cid, date(2027, 1, 14), "merchant_response", "Merchant issued refund")
    close_claim(conn, cid, "credit", "Merchant confirmed duplicate charge")

    conn.close()
    print(f"Wrote {DB_PATH} with 4 claims.")


if __name__ == "__main__":
    main()