"""Build error summaries for each outage. The rules are in README.md."""

import argparse
import csv


def read_logs(path):
    """Return the log rows as a list of dictionaries."""
    with open(path, newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("logs", help="path to the outage error log CSV")
    args = parser.parse_args()

    rows = read_logs(args.logs)
    print(f"Read {len(rows)} log rows.")
    # Next step: build the summaries.


if __name__ == "__main__":
    main()
