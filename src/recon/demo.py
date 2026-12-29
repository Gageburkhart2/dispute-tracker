"""Write made-up March 2027 recon files into a folder.

One day ties out with two transactions (03-01 nets to one deposit);
the rest seed one break of each category at as_of 2027-03-12.
"""
from pathlib import Path

PROCESSOR_CSV = """\
ref_id,txn_date,gross_cents,fee_cents
A1,2027-03-01,1000,0
A2,2027-03-01,2000,0
B1,2027-03-01,400,0
A3,2027-03-05,5000,250
D1,2027-03-08,1500,0
E1,2027-03-09,800,0
A4,2027-03-10,700,0
A4,2027-03-10,700,0
F1,2027-03-11,1200,0
"""

LEDGER_CSV = """\
ref_id,post_date,amount_cents
A1,2027-03-02,1000
A2,2027-03-02,2000
C1,2027-03-04,600
A3,2027-03-06,5000
E1,2027-03-10,800
D1,2027-03-09,1800
A4,2027-03-11,700
F1,2027-03-12,1200
"""

BANK_CSV = """\
deposit_date,amount_cents
2027-03-03,3400
2027-03-07,4750
2027-03-09,1500
2027-03-11,700
"""


def write_demo(folder="recon_demo"):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "processor.csv").write_text(PROCESSOR_CSV)
    (folder / "ledger.csv").write_text(LEDGER_CSV)
    (folder / "bank.csv").write_text(BANK_CSV)
    return folder


def main():
    folder = write_demo()
    print(f"Wrote processor.csv, ledger.csv, bank.csv into {folder}/")


if __name__ == "__main__":
    main()