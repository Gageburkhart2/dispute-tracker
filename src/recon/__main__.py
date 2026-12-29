import argparse
import sys
from datetime import date

from .load import load_bank, load_ledger, load_processor
from .match import reconcile


def main():
    parser = argparse.ArgumentParser(description="Reconcile processor, ledger and bank CSVs.")
    parser.add_argument("folder", help="Folder containing processor.csv, ledger.csv, bank.csv")
    parser.add_argument("--as-of", type=date.fromisoformat, default=date.today(),
                        help="As-of date YYYY-MM-DD (default: today)")
    args = parser.parse_args()
    folder = args.folder

    try:
        processor = load_processor(f"{folder}/processor.csv")
        ledger = load_ledger(f"{folder}/ledger.csv")
        bank = load_bank(f"{folder}/bank.csv")
    except FileNotFoundError as e:
        sys.exit(f"Error: missing input file: {e.filename}")
    except NotADirectoryError as e:
        sys.exit(f"Error: '{folder}' is not a directory (or lacks read access).")

    breaks = reconcile(processor, ledger, bank, args.as_of)
    if not breaks:
        print("No breaks.")
        return
    for b in breaks:
        ref = b["ref_id"] or "-"
        print(f"{b['category']:<20} {ref:<6} {b['date']} "
              f"${b['amount_cents'] / 100:>8.2f} age {b['age_days']}d")


if __name__ == "__main__":
    main()