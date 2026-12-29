import io
import sys
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from outage_pager import NoErrorsFound, build_page, format_page, load_team_map, read_logs
from outage_pager import __main__ as cli
from outage_pager.cause import ModelError, build_facts

LOG = ROOT / "data" / "uber_replayed_outage_error_logs.csv"
TEAMS = load_team_map(ROOT / "team_map.json")


def says(service):
    return lambda facts: {"top_suspect": service}


def unavailable(facts):
    raise ModelError("The model is busy.")


def row(outage_id, service, upstream=""):
    return {
        "outage_id": outage_id,
        "city": "Testville",
        "service": service,
        "timestamp": "2026-01-01T10:00:00",
        "severity": "ERROR",
        "error_code": "ERR_A",
        "upstream_service": upstream,
        "latency_ms": "100",
    }


class PageTest(unittest.TestCase):
    def setUp(self):
        self.rows = read_logs(LOG)

    def test_out_01_page(self):
        page = build_page(self.rows, "OUT-01", TEAMS, says("eta-routing"))
        expected = {
            "outage_id": "OUT-01",
            "city": "Chicago",
            "causing_service": "eta-routing",
            "owning_team": "Maps & ETA",
            "on_call_contact": "Tomas Lindqvist",
            "first_error_timestamp": "2026-08-17T18:02:11",
            "error_count": 28,
            "top_error_code": "ERR_ROUTE_COMPUTE_FAILED",
            "unmapped": False,
        }
        self.assertEqual({name: page[name] for name in expected}, expected)
        text = format_page(page)
        self.assertIn("eta-routing -> maps-geocode (17 of 28 errors)", text)
        self.assertIn("Agrees on eta-routing", text)
        self.assertRegex(text, r"seconds: +\d+\.\d\d")

    def test_rule_wins_and_disagreement_is_shown(self):
        page = build_page(self.rows, "OUT-01", TEAMS, says("maps-geocode"))
        self.assertEqual(page["owning_team"], "Maps & ETA")
        self.assertIn("DISAGREES, suspects maps-geocode", format_page(page))

    def test_page_still_goes_out_without_the_model(self):
        page = build_page(self.rows, "OUT-01", TEAMS, unavailable)
        self.assertEqual(page["causing_service"], "eta-routing")
        self.assertIn("No answer. The model is busy.", format_page(page))

    def test_unknown_service_uses_fallback(self):
        page = build_page([row("OUT-02", "new-service")], "OUT-02", TEAMS, unavailable)
        self.assertEqual(page["owning_team"], "Platform Reliability")
        self.assertTrue(page["on_call_contact"])
        self.assertIn("UNMAPPED SERVICE: new-service", format_page(page))
        self.assertRegex(format_page(page), r"upstream_link: +none")

    def test_slow_model_does_not_hold_up_the_page(self):
        def slow(facts):
            time.sleep(5)

        page = build_page(self.rows, "OUT-01", TEAMS, slow, limit=0.1)
        self.assertEqual(page["causing_service"], "eta-routing")
        self.assertIn("No reply within", page["model_check"])
        self.assertLess(page["seconds"], 2)

    def test_unexpected_model_problem_does_not_stop_the_page(self):
        page = build_page(self.rows, "OUT-01", TEAMS, lambda facts: 1 / 0)
        self.assertIn("ZeroDivisionError", page["model_check"])

    def test_outage_without_logs_is_not_paged(self):
        with self.assertRaises(NoErrorsFound):
            build_page(self.rows, "OUT-02", TEAMS, unavailable)


class PracticeLogTest(unittest.TestCase):
    def test_each_outage_pages_the_first_to_fail_not_the_loudest(self):
        rows = read_logs(ROOT / "data" / "practice_six_outages.csv")
        expected = {
            "OUT-01": ("eta-routing", "dispatch-matching"),
            "OUT-02": ("payment-auth", "dispatch-matching"),
            "OUT-03": ("rider-auth-session", "rider-app-gateway"),
            "OUT-04": ("maps-geocode", "eta-routing"),
            "OUT-05": ("dispatch-matching", "rider-app-gateway"),
            "OUT-06": ("surge-pricing", "dispatch-matching"),
        }
        for outage_id, (cause, loudest) in expected.items():
            with self.subTest(outage_id):
                facts, _ = build_facts(rows, outage_id)
                most = max(facts["services"], key=lambda s: s["error_count"])
                self.assertEqual(most["service"], loudest)
                page = build_page(rows, outage_id, TEAMS, unavailable)
                self.assertEqual(page["causing_service"], cause)
                owner = TEAMS.get(cause, TEAMS["fallback"])
                self.assertEqual(page["owning_team"], owner["team"])


class CommandTest(unittest.TestCase):
    def run_cli(self, rows, *outages):
        out, err = io.StringIO(), io.StringIO()
        build = lambda *args: build_page(*args, ask=unavailable)
        with patch.object(sys, "argv", ["outage_pager", "logs.csv", *outages]), patch.object(
            cli, "read_logs", return_value=rows
        ), patch.object(cli, "build_page", build), redirect_stdout(out), redirect_stderr(err):
            code = cli.main()
        return code, out.getvalue(), err.getvalue()

    def test_one_page_for_each_of_the_six_outages(self):
        rows = [row(f"OUT-0{n}", "maps-geocode") for n in range(1, 7)]
        code, out, _ = self.run_cli(rows)
        self.assertEqual(code, 0)
        self.assertEqual(out.count("OUTAGE PAGE"), 6)
        for n in range(1, 7):
            self.assertEqual(out.count(f"OUTAGE PAGE: OUT-0{n} "), 1)

    def test_missing_outages_are_reported(self):
        code, out, err = self.run_cli([row("OUT-01", "maps-geocode")])
        self.assertEqual((code, out.count("OUTAGE PAGE"), err.count("NOT PAGED")), (1, 1, 5))


if __name__ == "__main__":
    unittest.main()
