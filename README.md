# Dispute Tracker

Calculates Regulation E (12 CFR 1005.11) deadlines for a debit card error claim. Uses made-up data only. A learning project, not legal or compliance advice.

## Limitations

- Holidays are not built in. Pass every day the institution is closed.
- Does not handle written confirmation that is required but not received.
- Covers provisional credit and final resolution dates only.

## Test

    python -m venv .venv
    .venv/bin/pip install pytest
    .venv/bin/python -m pytest tests
