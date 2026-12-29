"""Print one page per outage: python3 -m outage_pager path/to/logs.csv [OUT-01 ...]"""

import argparse
import sys
from pathlib import Path

from . import NoErrorsFound, build_page, format_page, load_team_map, read_logs

OUTAGES = [f"OUT-{number:02d}" for number in range(1, 7)]
TEAM_MAP = Path(__file__).resolve().parents[1] / "team_map.json"


def main():
    parser = argparse.ArgumentParser(prog="outage_pager", description=__doc__)
    parser.add_argument("logs", help="path to the outage error log CSV")
    parser.add_argument("outages", nargs="*", help="outages to page (default: OUT-01 to OUT-06)")
    parser.add_argument("--team-map", default=TEAM_MAP, help="path to the team map")
    args = parser.parse_args()

    team_map = load_team_map(args.team_map)
    rows = read_logs(args.logs)
    not_paged = 0
    # Drop repeats, so an outage never gets two pages.
    for outage_id in dict.fromkeys(args.outages or OUTAGES):
        try:
            page = build_page(rows, outage_id, team_map)
        except NoErrorsFound as error:
            not_paged += 1
            print(f"NOT PAGED: {error}", file=sys.stderr, flush=True)
            continue
        print(format_page(page) + "\n", flush=True)
    return 1 if not_paged else 0


if __name__ == "__main__":
    sys.exit(main())
