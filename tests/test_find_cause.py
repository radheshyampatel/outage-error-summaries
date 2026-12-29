import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from outage_pager.config import KEY_NAME, MODEL_NAME, read_model
from outage_pager.cause import (
    ModelError,
    ask_model,
    build_facts,
    build_request,
    format_report,
)


def row(service, time, severity="ERROR", upstream="", latency="100", outage="OUT-09"):
    return {
        "outage_id": outage,
        "service": service,
        "timestamp": f"2026-01-01T{time}",
        "severity": severity,
        "error_code": "ERR_A",
        "upstream_service": upstream,
        "latency_ms": latency,
    }


ROWS = [
    row("maps", "09:50:00", "WARN", latency="900"),
    row("maps", "09:51:00", "WARN", latency="2000"),
    row("maps", "09:52:00", "INFO", latency="9999"),
    row("payments", "09:53:00", "WARN"),
    row("routing", "10:00:00"),
    row("routing", "10:01:00", "FATAL", upstream="maps"),
    row("maps", "10:01:30", "WARN", latency="8000"),
    row("dispatch", "10:02:00", upstream="routing"),
    row("dispatch", "10:03:00", upstream="routing"),
    row("dispatch", "10:04:00", upstream="routing"),
    row("maps", "10:05:00"),
    row("payments", "10:06:00"),
    row("other", "08:00:00", outage="OUT-10"),
]


def fake_send(**changes):
    answer = {
        "top_suspect": "routing",
        "evidence": ["Failed first"],
        "second_suspect": None,
        "doubts": [],
        "next_check": "Check routing",
        **changes,
    }
    reply = {"choices": [{"message": {"content": json.dumps(answer)}}]}
    return lambda body, key: reply


class FactsTest(unittest.TestCase):
    def setUp(self):
        self.facts, self.suspect = build_facts(ROWS, "OUT-09")

    def test_suspect_failed_first_and_is_not_the_loudest(self):
        self.assertEqual(self.suspect, "routing")

    def test_counts_upstreams(self):
        routing = self.facts["services"][0]
        self.assertEqual(routing["error_count"], 2)
        self.assertEqual(routing["errors_by_upstream"], {"maps": 1})
        self.assertEqual(routing["errors_without_upstream"], 1)

    def test_early_warnings_are_linked_warn_rows_only(self):
        self.assertEqual(
            self.facts["early_warnings"],
            [
                {
                    "service": "maps",
                    "warning_count": 2,
                    "first_time": "2026-01-01T09:50:00",
                    "last_time": "2026-01-01T09:51:00",
                    "highest_latency_ms": 2000,
                }
            ],
        )

    def test_unknown_outage(self):
        with self.assertRaises(ValueError):
            build_facts(ROWS, "OUT-99")

    def test_request_does_not_reveal_the_rule(self):
        body = build_request(self.facts, "fake-model")
        text = body["messages"][1]["content"]
        self.assertNotIn("rule", text.lower())
        self.assertNotIn("suspect", text.lower())
        names = [s["service"] for s in json.loads(text)["services"]]
        self.assertEqual(names, sorted(names))


class ModelTest(unittest.TestCase):
    def setUp(self):
        self.facts, self.suspect = build_facts(ROWS, "OUT-09")
        env = patch.dict(os.environ, {KEY_NAME: "fake-key", MODEL_NAME: "fake-model"})
        env.start()
        self.addCleanup(env.stop)

    def test_agreement(self):
        answer = ask_model(self.facts, fake_send())
        self.assertIn("AGREE on routing", format_report(self.facts, self.suspect, answer))

    def test_disagreement_is_shown(self):
        answer = ask_model(self.facts, fake_send(top_suspect="maps"))
        report = format_report(self.facts, self.suspect, answer)
        self.assertIn("DISAGREEMENT", report)
        self.assertNotIn("AGREE on", report)

    def test_rejects_unknown_service(self):
        for field in ("top_suspect", "second_suspect"):
            with self.subTest(field), self.assertRaises(ModelError):
                ask_model(self.facts, fake_send(**{field: "invented"}))

    def test_rejects_bad_format(self):
        bad = {"choices": [{"message": {"content": "not json"}}]}
        with self.assertRaises(ModelError):
            ask_model(self.facts, lambda body, key: bad)
        with self.assertRaises(ModelError):
            ask_model(self.facts, fake_send(evidence="not a list"))

    def test_key_and_model_come_from_the_environment(self):
        sent = {}

        def send(body, key):
            sent.update(model=body["model"], key=key)
            return fake_send()(body, key)

        ask_model(self.facts, send)
        self.assertEqual(sent, {"model": "fake-model", "key": "fake-key"})

    def test_model_falls_back_to_the_settings_file(self):
        self.assertEqual(read_model(), "fake-model")
        with patch.dict(os.environ, {MODEL_NAME: ""}):
            self.assertIn("/", read_model())

    def test_missing_key_still_gives_facts(self):
        with patch.dict(os.environ, {KEY_NAME: ""}):
            with self.assertRaises(ModelError) as caught:
                ask_model(self.facts, fake_send())
        report = format_report(self.facts, self.suspect, problem=str(caught.exception))
        self.assertIn("routing: first error", report)
        self.assertIn("is not set", report)


if __name__ == "__main__":
    unittest.main()
