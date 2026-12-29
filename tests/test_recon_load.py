from datetime import date

import pytest

from src.recon.load import load_bank, load_ledger, load_processor


def write(tmp_path, name, text):
    p = tmp_path / name
    p.write_text(text)
    return str(p)


def test_load_processor(tmp_path):
    path = write(
        tmp_path,
        "proc.csv",
        "ref_id,txn_date,gross_cents,fee_cents\nA1,2027-03-01,1000,25\nA2,2027-03-02,500,10\n",
    )
    rows = load_processor(path)
    assert rows == [
        {"ref_id": "A1", "txn_date": date(2027, 3, 1), "gross_cents": 1000, "fee_cents": 25},
        {"ref_id": "A2", "txn_date": date(2027, 3, 2), "gross_cents": 500, "fee_cents": 10},
    ]


def test_load_ledger(tmp_path):
    path = write(
        tmp_path, "ledger.csv", "ref_id,post_date,amount_cents\nA1,2027-03-05,975\n"
    )
    assert load_ledger(path) == [
        {"ref_id": "A1", "post_date": date(2027, 3, 5), "amount_cents": 975}
    ]


def test_load_bank(tmp_path):
    path = write(
        tmp_path, "bank.csv", "deposit_date,amount_cents\n2027-03-06,975\n"
    )
    assert load_bank(path) == [{"deposit_date": date(2027, 3, 6), "amount_cents": 975}]


def test_empty_file(tmp_path):
    path = write(tmp_path, "empty.csv", "ref_id,txn_date,gross_cents,fee_cents\n")
    assert load_processor(path) == []


def test_missing_column_raises(tmp_path):
    path = write(tmp_path, "bad.csv", "ref_id,txn_date,gross_cents\nA1,2027-03-01,1000\n")
    with pytest.raises(ValueError, match="fee_cents"):
        load_processor(path)


def test_missing_column_ledger(tmp_path):
    path = write(tmp_path, "bad.csv", "ref_id,amount_cents\nA1,100\n")
    with pytest.raises(ValueError, match="post_date"):
        load_ledger(path)


def test_missing_column_bank(tmp_path):
    path = write(tmp_path, "bad.csv", "deposit_date\n2027-03-01\n")
    with pytest.raises(ValueError, match="amount_cents"):
        load_bank(path)