"""Regulation E dispute deadlines (12 CFR 1005.11)."""
from datetime import date, timedelta


def deadlines(notice_date, new_account=False, pos_debit=False, foreign=False, holidays=()):
    """Return provisional_credit and final_resolution dates for a dispute.

    provisional_credit: 10 business days after notice_date (20 if new_account).
    final_resolution: notice_date + 45 calendar days (90 if new_account, pos_debit or foreign).
    """
    business_days = 20 if new_account else 10
    provisional = _add_business_days(notice_date, business_days, holidays)
    calendar_days = 90 if (new_account or pos_debit or foreign) else 45
    return {
        "provisional_credit": provisional,
        "final_resolution": notice_date + timedelta(days=calendar_days),
    }


def followup_deadlines(credit_date=None, determined_date=None, completed_date=None, holidays=()):
    """Return follow-up deadlines; a key appears only if its input date was given.

    credit_notice: 2 business days after credit_date.
    correction: 1 business day after determined_date (only when an error was found).
    results_report: 3 business days after completed_date.
    """
    out = {}
    if credit_date is not None:
        out["credit_notice"] = _add_business_days(credit_date, 2, holidays)
    if determined_date is not None:
        out["correction"] = _add_business_days(determined_date, 1, holidays)
    if completed_date is not None:
        out["results_report"] = _add_business_days(completed_date, 3, holidays)
    return out


def _add_business_days(start, n, holidays):
    hol = {date.fromisoformat(h) if isinstance(h, str) else h for h in holidays}
    day = start
    remaining = n
    while remaining > 0:
        day += timedelta(days=1)
        if day.weekday() < 5 and day not in hol:
            remaining -= 1
    return day