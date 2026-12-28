from datetime import date

from src.deadlines import deadlines


def test_default():
    d = deadlines(date(2027, 3, 1))
    assert d["provisional_credit"] == date(2027, 3, 15)
    assert d["final_resolution"] == date(2027, 4, 15)


def test_pos_debit():
    d = deadlines(date(2027, 3, 1), pos_debit=True)
    assert d["provisional_credit"] == date(2027, 3, 15)
    assert d["final_resolution"] == date(2027, 5, 30)


def test_new_account():
    d = deadlines(date(2027, 3, 1), new_account=True)
    assert d["provisional_credit"] == date(2027, 3, 29)
    assert d["final_resolution"] == date(2027, 5, 30)


def test_holiday_skipped():
    d = deadlines(date(2027, 3, 1), holidays=[date(2027, 3, 2)])
    assert d["provisional_credit"] == date(2027, 3, 16)

def test_foreign_and_text_holiday():
    d = deadlines(date(2027, 3, 1), foreign=True, holidays=["2027-03-02"])
    assert d["provisional_credit"] == date(2027, 3, 16)
    assert d["final_resolution"] == date(2027, 5, 30)
