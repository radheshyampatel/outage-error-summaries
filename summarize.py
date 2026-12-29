"""Build error summaries for each outage. The rules are in README.md."""

import argparse
import csv
from collections import Counter, defaultdict

COUNTED_SEVERITIES = {"ERROR", "FATAL"}
COLUMNS = ["outage_id", "service", "first_error_time", "error_count", "top_error_code"]


def read_logs(path):
    """Return the log rows as a list of dictionaries."""
    with open(path, newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def summarize(rows):
    """Return one summary row per outage and service, in display order."""
    # Filter first, so WARN and INFO rows never affect a count or a time.
    errors = [row for row in rows if row["severity"] in COUNTED_SEVERITIES]
    # Timestamps look like 2026-08-17T18:02:11, so text order is time order.
    errors.sort(key=lambda row: row["timestamp"])

    groups = defaultdict(list)
    for row in errors:
        groups[row["outage_id"], row["service"]].append(row)

    summaries = []
    for (outage_id, service), group in groups.items():
        codes = Counter(row["error_code"] for row in group)
        summaries.append(
            {
                "outage_id": outage_id,
                "service": service,
                "first_error_time": group[0]["timestamp"],
                "error_count": len(group),
                # If codes tie, this is the one that appeared first.
                "top_error_code": codes.most_common(1)[0][0],
            }
        )

    # Earliest first within each outage. Ties go to the higher count.
    summaries.sort(
        key=lambda s: (
            s["outage_id"],
            s["first_error_time"],
            -s["error_count"],
            s["service"],
        )
    )
    return summaries


def print_table(summaries):
    """Print the summaries as aligned columns."""
    table = [COLUMNS] + [[str(s[column]) for column in COLUMNS] for s in summaries]
    widths = [max(len(line[i]) for line in table) for i in range(len(COLUMNS))]
    for line in table:
        print("  ".join(cell.ljust(width) for cell, width in zip(line, widths)).rstrip())


def write_csv(summaries, path):
    """Save the summaries as a CSV file."""
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(summaries)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("logs", help="path to the outage error log CSV")
    parser.add_argument("--output", help="also save the summary to this CSV file")
    args = parser.parse_args()

    summaries = summarize(read_logs(args.logs))
    print_table(summaries)
    if args.output:
        write_csv(summaries, args.output)


if __name__ == "__main__":
    main()
