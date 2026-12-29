"""Run the pager web page: python3 -m outage_pager.web"""

import argparse
import json
import sys
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import NoErrorsFound, build_page, load_team_map, read_logs
from .config import LOG, OUTAGES, TEAM_MAP

HOST = "127.0.0.1"
PAGE_FILE = Path(__file__).with_name("page.html")


def run_outage(outage_id):
    """Return (status, reply) for one Run click. Nothing is saved between runs."""
    if outage_id not in OUTAGES:
        return 400, {"error": "Choose an outage from OUT-01 to OUT-06."}
    try:
        return 200, build_page(read_logs(LOG), outage_id, load_team_map(TEAM_MAP))
    except NoErrorsFound:
        return 404, {"error": f"{outage_id} was not paged. The log has no errors for it."}
    except Exception:
        traceback.print_exc()  # Terminal only, never the browser.
        return 500, {"error": "The pager could not finish. Details are in the terminal."}


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, content_type, body):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def reply_json(self, status, data):
        self.reply(status, "application/json", json.dumps(data).encode("utf-8"))

    def do_GET(self):
        if self.path == "/":
            self.reply(200, "text/html; charset=utf-8", PAGE_FILE.read_bytes())
        else:
            self.reply_json(404, {"error": "Not found."})

    def do_POST(self):
        # Requiring JSON stops other websites from starting runs in the background.
        if self.path != "/run" or self.headers.get("Content-Type") != "application/json":
            self.reply_json(404, {"error": "Not found."})
            return
        try:
            length = min(int(self.headers.get("Content-Length", 0)), 1000)
            outage_id = json.loads(self.rfile.read(length))["outage_id"]
        except (ValueError, KeyError, TypeError):
            outage_id = None
        self.reply_json(*run_outage(outage_id))


def main():
    parser = argparse.ArgumentParser(prog="outage_pager.web", description=__doc__)
    parser.add_argument("--port", type=int, default=8000, help="default: 8000")
    args = parser.parse_args()
    try:
        server = ThreadingHTTPServer((HOST, args.port), Handler)
    except OSError as error:
        sys.exit(f"Could not use port {args.port} ({error.strerror}). Try --port 8001.")
    print(f"Outage pager is running at http://{HOST}:{server.server_port}", flush=True)
    print("Press Ctrl + C to stop.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
