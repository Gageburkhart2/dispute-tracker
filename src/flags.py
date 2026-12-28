"""Flags for claims that need action as of a given date."""
from datetime import date, timedelta

from .deadlines import _add_business_days, deadlines


def flags(conn, claim_id, as_of, holidays=()):
    """Return flags for claim_id as of date `as_of`, ignoring later events."""
    claim = conn.execute(
        "SELECT notice_date, new_account, pos_debit, foreign_txn, outcome "
        "FROM claims WHERE id = ?",
        (claim_id,),
    ).fetchone()
    if claim is None or claim[4] is not None:
        return []
    notice_date, new_account, pos_debit, foreign_txn, _ = claim
    notice_date = date.fromisoformat(notice_date)
    as_of_iso = as_of.isoformat()
    events = conn.execute(
        "SELECT event_type, event_date FROM events "
        "WHERE claim_id = ? AND event_date <= ? ORDER BY event_date",
        (claim_id, as_of_iso),
    ).fetchall()

    out = []
    types = [t for t, _ in events]

    for trigger, confirm, name, slack in (
        ("doc_uploaded", "processor_confirmed", "unconfirmed_upload", 1),
        ("customer_contacted", "customer_responded", "no_customer_response", 5),
    ):
        for t, d in events:
            if t != trigger:
                continue
            day = date.fromisoformat(d)
            confirmed = any(ct == confirm and cd >= d for ct, cd in events)
            if not confirmed and as_of > _add_business_days(day, slack, holidays):
                out.append(name)
                break

    dl = deadlines(notice_date, new_account=bool(new_account),
                   pos_debit=bool(pos_debit), foreign=bool(foreign_txn),
                   holidays=holidays)
    if "provisional_credit" not in types and as_of >= dl["provisional_credit"] - timedelta(days=3):
        out.append("provisional_due")
    if as_of >= dl["final_resolution"] - timedelta(days=7):
        out.append("resolution_due")
    return out