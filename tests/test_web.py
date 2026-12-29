import http.client
import io
import json
import sys
import threading
import unittest
from contextlib import redirect_stderr
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from outage_pager import build_page, web
from outage_pager.cause import ModelError


def unavailable(facts):
    raise ModelError("The model is busy.")


def build_without_model(rows, outage_id, team_map):
    return build_page(rows, outage_id, team_map, ask=unavailable)


class WebTest(unittest.TestCase):
    def setUp(self):
        for target in (
            patch.object(web, "build_page", build_without_model),
            patch.object(web.Handler, "log_message", lambda *args: None),
        ):
            target.start()
            self.addCleanup(target.stop)
        self.server = ThreadingHTTPServer((web.HOST, 0), web.Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def request(self, method, path, body=None, content_type="application/json"):
        connection = http.client.HTTPConnection(web.HOST, self.server.server_port, timeout=10)
        self.addCleanup(connection.close)
        connection.request(method, path, body, {"Content-Type": content_type})
        response = connection.getresponse()
        return response.status, response.read().decode("utf-8")

    def run_outage(self, outage_id):
        status, text = self.request("POST", "/run", json.dumps({"outage_id": outage_id}))
        return status, json.loads(text)

    def test_home_page(self):
        status, text = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn("Outage pager", text)

    def test_out_01(self):
        status, page = self.run_outage("OUT-01")
        self.assertEqual(status, 200)
        self.assertEqual(page["causing_service"], "eta-routing")
        self.assertEqual(page["on_call_contact"], "Tomas Lindqvist")
        self.assertEqual(page["error_count"], 28)

    def test_outage_without_rows(self):
        status, reply = self.run_outage("OUT-04")
        self.assertEqual(status, 404)
        self.assertIn("OUT-04 was not paged", reply["error"])

    def test_bad_requests(self):
        self.assertEqual(self.run_outage("OUT-99")[0], 400)
        self.assertEqual(self.request("POST", "/run", "not json")[0], 400)
        self.assertEqual(self.request("POST", "/run", "{}", "text/plain")[0], 404)

    def test_crash_shows_no_stack_trace(self):
        def crash(*args):
            raise RuntimeError("secret detail")

        with patch.object(web, "build_page", crash), redirect_stderr(io.StringIO()):
            status, reply = self.run_outage("OUT-01")
        self.assertEqual(status, 500)
        self.assertNotIn("secret detail", reply["error"])


if __name__ == "__main__":
    unittest.main()
