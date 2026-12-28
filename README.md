# Dispute Tracker

Tracks debit card error claims under Regulation E (12 CFR 1005.11): deadline
calculation, SQLite storage, attention flags, and a report of what needs action.
Uses made-up data only. A learning project, not legal or compliance advice.

## Usage

Create a sample database:

    python -m src.demo            # writes demo.db with 4 sample claims

Report claims needing attention as of a date (defaults to today):

    python -m src.report demo.db
    python -m src.report demo.db --as-of 2027-03-15

Each line shows the claim, its notice date, amount, the next due date
(`OVERDUE` when past), and the flags: `unconfirmed_upload`,
`no_customer_response`, `provisional_due`, `resolution_due`.

## Modules

- `src/deadlines.py` — Reg E deadlines: provisional credit (10 business days,
  20 for new accounts) and final resolution (45 days, 90 for new account,
  POS debit, or foreign transaction), plus follow-up deadlines.
- `src/db.py` — SQLite storage: `connect`, `create_claim`, `add_event`,
  `close_claim`.
- `src/flags.py` — `flags()` for one claim as of a date; events after that
  date are ignored.
- `src/report.py` — `report()` and the CLI above.
- `src/demo.py` — builds `demo.db`.

## Limitations

- Holidays are not built in. Pass every day the institution is closed.
- Does not handle written confirmation that is required but not received.
- No schema migration: changing a table definition requires a new database.

## Test

    python -m venv .venv
    .venv/bin/pip install pytest
    .venv/bin/python -m pytest tests
