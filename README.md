# Dispute Tracker

Tracks debit card error claims under Regulation E (12 CFR 1005.11): deadline
calculation, SQLite storage, attention flags, and a report of what needs action.
Uses made-up data only. A learning project, not legal or compliance advice.

## Usage

Create a sample database:

    python -m src.demo            # writes demo.db with 5 sample claims

Report claims needing attention as of a date (defaults to today):

    python -m src.report demo.db
    python -m src.report demo.db --as-of 2027-03-15

Each line shows the claim, its notice date, amount, the next due date
(`OVERDUE` when past), and the flags: `unconfirmed_upload`,
`no_customer_response`, `provisional_due`, `resolution_due`.

## Suspense report

Claims resolved on paper but never fully cleared in the books leave an open
balance sitting in the general ledger; left there, it skews the suspense
account and hides real reconciling work behind old disputes.

    python -m src.suspense demo.db --as-of 2027-03-20

| Category | Meaning |
|---|---|
| `leftover_fee_interest` | Claim closed, only fee or interest credit left |
| `closed_not_cleared` | Claim closed, credit still open |
| `processing_problem` | Open claim with an unconfirmed upload |
| `waiting` | Open claim with no problem detected |

Ages are counted from the first credit: 0-29, 30-44, 45-59 and 60+ days.

## Settlement reconciliation (src/recon)

Checks a processor settlement file against an internal ledger and a bank
statement, and lists what does not tie out, oldest first.

    python -m src.recon.demo
    python -m src.recon recon_demo --as-of 2027-03-12

![Reconciliation breaks](docs/recon.png)

| Break | Meaning |
|---|---|
| `duplicate` | Reference ID appears twice in one file |
| `missing_in_ledger` | In the processor file only |
| `missing_in_processor` | In the ledger only |
| `amount_mismatch` | Ledger differs from processor gross |
| `timing` | No deposit yet, still within 2 days |
| `bank_mismatch` | No deposit after 2 days, or an unexplained deposit |

Limitations: made-up data. Deposits are matched on the day's net total within
2 calendar days, so two days with equal totals can be paired wrongly.

## Modules

- `src/deadlines.py` — Reg E deadlines: provisional credit (10 business days,
  20 for new accounts) and final resolution (45 days, 90 for new account,
  POS debit, or foreign transaction), plus follow-up deadlines.
- `src/db.py` — SQLite storage: `connect`, `create_claim`, `add_event`,
  `close_claim`, `add_entry`.
- `src/flags.py` — `flags()` for one claim as of a date; events after that
  date are ignored.
- `src/report.py` — `report()` and the CLI above.
- `src/suspense.py` — report of balances left uncleared on the ledger.
- `src/demo.py` — builds `demo.db`.

## Limitations

- Holidays are not built in. Pass every day the institution is closed.
- Does not handle written confirmation that is required but not received.
- No schema migration: changing a table definition requires a new database.

## Test

    python -m venv .venv
    .venv/bin/pip install pytest
    .venv/bin/python -m pytest tests
