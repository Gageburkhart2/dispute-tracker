from datetime import date

from src.deadlines import deadlines, followup_deadlines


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

def test_followup_all_keys():
    d = followup_deadlines(
        credit_date=date(2027, 3, 1),
        determined_date=date(2027, 3, 1),
        completed_date=date(2027, 3, 1),
    )
    assert d["credit_notice"] == date(2027, 3, 3)   # 2 business days
    assert d["correction"] == date(2027, 3, 2)      # 1 business day
    assert d["results_report"] == date(2027, 3, 4)  # 3 business days


def test_followup_omits_missing():
    assert followup_deadlines(credit_date=date(2027, 3, 1)) == {"credit_notice": date(2027, 3, 3)}
    assert followup_deadlines() == {}


def test_followup_specific_dates():
    d = followup_deadlines(
        credit_date=date(2027, 3, 15),        # Mon -> +2 business days
        determined_date=date(2027, 4, 1),     # Thu -> +1 business day
        completed_date=date(2027, 4, 1),      # Thu -> +3 business days
    )
    assert d["credit_notice"] == date(2027, 3, 17)
    assert d["correction"] == date(2027, 4, 2)
    assert d["results_report"] == date(2027, 4, 6)


def test_followup_empty():
    assert followup_deadlines() == {}


def test_foreign_and_text_holiday():
    d = deadlines(date(2027, 3, 1), foreign=True, holidays=["2027-03-02"])
    assert d["provisional_credit"] == date(2027, 3, 16)
    assert d["final_resolution"] == date(2027, 5, 30)
