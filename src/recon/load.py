import csv
from datetime import date


def _rows(path, required, date_cols, int_cols):
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        header = reader.fieldnames or []
        missing = [c for c in required if c not in header]
        if missing:
            raise ValueError(f"missing columns: {', '.join(missing)}")
        out = []
        for row in reader:
            rec = {k: row[k] for k in required}
            for c in date_cols:
                rec[c] = date.fromisoformat(rec[c])
            for c in int_cols:
                rec[c] = int(rec[c])
            out.append(rec)
        return out


def load_processor(path):
    return _rows(path, ["ref_id", "txn_date", "gross_cents", "fee_cents"],
                ["txn_date"], ["gross_cents", "fee_cents"])


def load_ledger(path):
    return _rows(path, ["ref_id", "post_date", "amount_cents"],
                ["post_date"], ["amount_cents"])


def load_bank(path):
    return _rows(path, ["deposit_date", "amount_cents"],
                ["deposit_date"], ["amount_cents"])