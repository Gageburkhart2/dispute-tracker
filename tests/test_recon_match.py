from datetime import date

from src.recon.demo import write_demo
from src.recon.load import load_bank, load_ledger, load_processor
from src.recon.match import reconcile


def proc(ref, d, gross=1000, fee=0):
    return {"ref_id": ref, "txn_date": d, "gross_cents": gross, "fee_cents": fee}


def led(ref, d, amount):
    return {"ref_id": ref, "post_date": d, "amount_cents": amount}


def bank(d, amount):
    return {"deposit_date": d, "amount_cents": amount}


def categories(result):
    return [b["category"] for b in result]


def test_all_matches():
    result = reconcile(
        [proc("A1", date(2027, 3, 1))],
        [led("A1", date(2027, 3, 2), 1000)],
        [bank(date(2027, 3, 3), 1000)],
        as_of=date(2027, 3, 10),
    )
    assert result == []


def test_same_day_txns_aggregate_match():
    # two txns on one date net to a single deposit match
    d = date(2027, 3, 1)
    result = reconcile(
        [proc("A1", d, gross=100), proc("A2", d, gross=200)],
        [led("A1", date(2027, 3, 2), 100), led("A2", date(2027, 3, 2), 200)],
        [bank(date(2027, 3, 2), 300)],
        as_of=date(2027, 3, 10),
    )
    assert result == []


def test_same_day_txns_no_deposit_one_break():
    d = date(2027, 3, 1)
    result = reconcile(
        [proc("A1", d, gross=100), proc("A2", d, gross=200)],
        [led("A1", date(2027, 3, 2), 100), led("A2", date(2027, 3, 2), 200)],
        [],
        as_of=date(2027, 3, 10),
    )
    assert len(result) == 1
    assert result[0]["category"] == "bank_mismatch"
    assert result[0]["ref_id"] is None
    assert result[0]["date"] == d
    assert result[0]["amount_cents"] == 300


def test_processor_duplicate():
    result = reconcile(
        [proc("A1", date(2027, 3, 1)), proc("A1", date(2027, 3, 4))],
        [led("A1", date(2027, 3, 2), 1000)],
        [bank(date(2027, 3, 3), 1000)],
        as_of=date(2027, 3, 10),
    )
    assert categories(result) == ["duplicate"]
    assert result[0]["ref_id"] == "A1"
    assert result[0]["date"] == date(2027, 3, 4)
    assert result[0]["age_days"] == 6


def test_ledger_duplicate():
    result = reconcile(
        [proc("A1", date(2027, 3, 1))],
        [led("A1", date(2027, 3, 2), 1000), led("A1", date(2027, 3, 3), 1000)],
        [bank(date(2027, 3, 3), 1000)],
        as_of=date(2027, 3, 10),
    )
    assert categories(result) == ["duplicate"]
    assert result[0]["date"] == date(2027, 3, 3)


def test_missing_in_ledger():
    result = reconcile(
        [proc("A1", date(2027, 3, 1))],
        [],
        [bank(date(2027, 3, 3), 1000)],
        as_of=date(2027, 3, 10),
    )
    assert categories(result) == ["missing_in_ledger"]
    assert result[0]["ref_id"] == "A1"
    assert result[0]["amount_cents"] == 1000


def test_missing_in_processor():
    result = reconcile(
        [],
        [led("B2", date(2027, 3, 2), 500)],
        [],
        as_of=date(2027, 3, 10),
    )
    assert categories(result) == ["missing_in_processor"]
    assert result[0]["ref_id"] == "B2"


def test_amount_mismatch():
    # ledger posts 1200, processor gross is 1000 -> break of +200
    result = reconcile(
        [proc("A1", date(2027, 3, 1))],
        [led("A1", date(2027, 3, 2), 1200)],
        [bank(date(2027, 3, 3), 1000)],
        as_of=date(2027, 3, 10),
    )
    assert categories(result) == ["amount_mismatch"]
    assert result[0]["amount_cents"] == 200
    assert result[0]["date"] == date(2027, 3, 2)


def test_timing():
    # no deposit yet and as_of is still inside the window
    result = reconcile(
        [proc("A1", date(2027, 3, 1))],
        [led("A1", date(2027, 3, 2), 1000)],
        [],
        as_of=date(2027, 3, 2),
    )
    assert categories(result) == ["timing"]
    assert result[0]["ref_id"] is None  # date-level break
    assert result[0]["amount_cents"] == 1000


def test_bank_mismatch():
    # window has closed with no deposit -> bank_mismatch for the txn,
    # plus an extra deposit nobody consumed
    result = reconcile(
        [proc("A1", date(2027, 3, 1))],
        [led("A1", date(2027, 3, 2), 1000)],
        [bank(date(2027, 3, 2), 750)],
        as_of=date(2027, 3, 6),
    )
    assert categories(result) == ["bank_mismatch", "bank_mismatch"]
    assert result[0]["ref_id"] is None  # date break dated 2027-03-01, older
    assert result[0]["date"] == date(2027, 3, 1)
    assert result[1]["ref_id"] is None  # unused deposit
    assert result[1]["date"] == date(2027, 3, 2)


def test_sorted_by_age_largest_first():
    result = reconcile(
        [proc("A1", date(2027, 3, 1)), proc("A2", date(2027, 3, 8))],
        [],
        [],
        as_of=date(2027, 3, 11),
    )
    bank_breaks = [b for b in result if b["category"] == "bank_mismatch"]
    assert [b["age_days"] for b in bank_breaks] == [10, 3]

def test_demo_data_covers_every_category(tmp_path):
    folder = write_demo(str(tmp_path / "recon_demo"))
    result = reconcile(
        load_processor(f"{folder}/processor.csv"),
        load_ledger(f"{folder}/ledger.csv"),
        load_bank(f"{folder}/bank.csv"),
        as_of=date(2027, 3, 12),
    )
    seen = {b["category"] for b in result}
    assert {
        "duplicate",
        "missing_in_ledger",
        "missing_in_processor",
        "amount_mismatch",
        "bank_mismatch",
        "timing",
    } <= seen
