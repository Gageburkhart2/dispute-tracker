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

    # unconfirmed_upload: each processor_confirmed clears at most one upload --
    # the oldest uncleared one dated on or before it.
    uploads = [date.fromisoformat(d) for t, d in events if t == "doc_uploaded"]
    for t, d in events:
        if t != "processor_confirmed":
            continue
        confirmed_day = date.fromisoformat(d)
        for i, uploaded in enumerate(uploads):
            if uploaded <= confirmed_day:
                uploads.pop(i)
                break
    if any(as_of > _add_business_days(u, 1, holidays) for u in uploads):
        out.append("unconfirmed_upload")

    for t, d in events:
        if t != "customer_contacted":
            continue
        day = date.fromisoformat(d)
        responded = any(ct == "customer_responded" and cd >= d for ct, cd in events)
        if not responded and as_of > _add_business_days(day, 5, holidays):
            out.append("no_customer_response")
            break

    dl = deadlines(notice_date, new_account=bool(new_account),
                   pos_debit=bool(pos_debit), foreign=bool(foreign_txn),
                   holidays=holidays)
    ledger_credit = conn.execute(
        "SELECT 1 FROM ledger WHERE claim_id = ? AND entry_type = 'provisional_credit' "
        "AND entry_date <= ? LIMIT 1",
        (claim_id, as_of_iso),
    ).fetchone()
    if ("provisional_credit" not in types and ledger_credit is None
            and as_of >= dl["provisional_credit"] - timedelta(days=3)):
        out.append("provisional_due")
    if as_of >= dl["final_resolution"] - timedelta(days=7):
        out.append("resolution_due")
    return out