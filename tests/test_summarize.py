import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from outage_pager.summaries import read_logs, summarize


def row(outage_id, service, time, severity="ERROR", code="ERR_A"):
    return {
        "outage_id": outage_id,
        "service": service,
        "timestamp": f"2026-01-01T{time}",
        "severity": severity,
        "error_code": code,
    }


class SummarizeTest(unittest.TestCase):
    def test_ignores_warn_and_info(self):
        result = summarize(
            [
                row("OUT-01", "maps", "10:00:00", "WARN"),
                row("OUT-01", "maps", "10:01:00", "INFO"),
                row("OUT-01", "maps", "10:02:00", "ERROR"),
                row("OUT-01", "maps", "10:03:00", "FATAL"),
            ]
        )
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["error_count"], 2)
        self.assertEqual(result[0]["first_error_time"], "2026-01-01T10:02:00")

    def test_keeps_outages_separate(self):
        result = summarize(
            [
                row("OUT-02", "maps", "09:00:00"),
                row("OUT-01", "maps", "10:00:00"),
                row("OUT-01", "maps", "10:01:00"),
            ]
        )
        self.assertEqual(
            [(s["outage_id"], s["service"], s["error_count"]) for s in result],
            [("OUT-01", "maps", 2), ("OUT-02", "maps", 1)],
        )

    def test_orders_by_first_error_then_count(self):
        # Rows are deliberately out of time order.
        result = summarize(
            [
                row("OUT-01", "loud", "10:05:00"),
                row("OUT-01", "loud", "10:06:00"),
                row("OUT-01", "loud", "10:07:00"),
                row("OUT-01", "a-tied-low", "10:01:00"),
                row("OUT-01", "b-tied-high", "10:02:00"),
                row("OUT-01", "b-tied-high", "10:01:00"),
                row("OUT-01", "first", "10:00:00"),
            ]
        )
        self.assertEqual(
            [s["service"] for s in result],
            ["first", "b-tied-high", "a-tied-low", "loud"],
        )

    def test_real_log(self):
        rows = read_logs(ROOT / "data" / "uber_replayed_outage_error_logs.csv")
        result = [
            (s["service"], s["first_error_time"][11:], s["error_count"])
            for s in summarize(rows)
            if s["outage_id"] == "OUT-01"
        ]
        self.assertEqual(
            result,
            [
                ("eta-routing", "18:02:11", 28),
                ("dispatch-matching", "18:05:31", 46),
                ("rider-app-gateway", "18:05:36", 24),
                ("maps-geocode", "18:05:44", 11),
                ("payment-auth", "18:05:51", 11),
                ("rider-auth-session", "18:06:10", 11),
            ],
        )


if __name__ == "__main__":
    unittest.main()
