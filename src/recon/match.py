from datetime import timedelta


def reconcile(processor, ledger, bank, as_of):
    breaks = []

    def brk(category, ref_id, d, amount):
        return {
            "category": category,
            "ref_id": ref_id,
            "date": d,
            "amount_cents": amount,
            "age_days": (as_of - d).days,
        }

    # 1. duplicates: keep first occurrence per ref_id
    proc_first = []
    proc_refs = set()
    for row in processor:
        if row["ref_id"] in proc_refs:
            breaks.append(brk("duplicate", row["ref_id"], row["txn_date"], row["gross_cents"]))
        else:
            proc_refs.add(row["ref_id"])
            proc_first.append(row)

    ledger_first = {}
    for row in ledger:
        if row["ref_id"] in ledger_first:
            breaks.append(brk("duplicate", row["ref_id"], row["post_date"], row["amount_cents"]))
        else:
            ledger_first[row["ref_id"]] = row

    # 2. one-sided refs
    for row in proc_first:
        if row["ref_id"] not in ledger_first:
            breaks.append(brk("missing_in_ledger", row["ref_id"], row["txn_date"], row["gross_cents"]))
    for ref, row in ledger_first.items():
        if ref not in proc_refs:
            breaks.append(brk("missing_in_processor", ref, row["post_date"], row["amount_cents"]))

    # 3. amount mismatches (ledger vs gross), dated at posting
    for ref, row in ledger_first.items():
        p = next((r for r in proc_first if r["ref_id"] == ref), None)
        if p and row["amount_cents"] != p["gross_cents"]:
            breaks.append(brk("amount_mismatch", ref, row["post_date"], row["amount_cents"] - p["gross_cents"]))

    # 4. bank deposits matched per processor txn_date (net of all rows that day)
    dates = sorted({r["txn_date"] for r in proc_first})
    used = set()
    for d in dates:
        net = sum(r["gross_cents"] - r["fee_cents"] for r in proc_first if r["txn_date"] == d)
        window_end = d + timedelta(days=2)
        match = None
        for i, b in enumerate(bank):
            if i not in used and b["amount_cents"] == net and d <= b["deposit_date"] <= window_end:
                match = i
                break
        if match is None:
            category = "timing" if as_of <= window_end else "bank_mismatch"
            breaks.append(brk(category, None, d, net))
        else:
            used.add(match)

    # 5. leftover deposits
    for i, b in enumerate(bank):
        if i not in used:
            breaks.append(brk("bank_mismatch", None, b["deposit_date"], b["amount_cents"]))

    breaks.sort(key=lambda b: b["age_days"], reverse=True)
    return breaks