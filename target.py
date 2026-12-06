"""
target.py - small server for SIS 4 load testing (based on the week 12 practice target).

CHANGE vs. the original practice server:
  * Added GET /search - a deliberately slow endpoint (200 ms of work instead of 50 ms).
  * /search shares the SAME worker pool as the fast endpoints, exactly like a slow
    query sharing a database connection pool with fast ones in a real system.
  * WORKERS and timings can be overridden with environment variables, so the
    run conditions are explicit and repeatable.

Run it:   python target.py
Listens on http://127.0.0.1:8000  (localhost only - never expose it)
"""
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

WORKERS = int(os.getenv("WORKERS", "5"))                    # requests processed at once
FAST_SECONDS = float(os.getenv("FAST_SECONDS", "0.05"))     # /items, /items/<id>
SLOW_SECONDS = float(os.getenv("SLOW_SECONDS", "0.20"))     # /search

gate = threading.Semaphore(WORKERS)


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path == "/items" or path.startswith("/items/"):
            work = FAST_SECONDS
        elif path == "/search":
            work = SLOW_SECONDS
        else:
            self._reply(404, {"ok": False, "error": "not found"})
            return

        with gate:                      # only WORKERS requests get through here at a time
            time.sleep(work)
            self._reply(200, {"ok": True, "path": self.path})

    def _reply(self, status, payload):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass                            # quiet, so you can watch Locust instead


if __name__ == "__main__":
    print("listening on http://127.0.0.1:8000")
    print(f"WORKERS={WORKERS}  FAST_SECONDS={FAST_SECONDS}  SLOW_SECONDS={SLOW_SECONDS}")
    print(f"capacity if only fast requests: {WORKERS / FAST_SECONDS:.0f} req/s")
    print(f"capacity if only /search:       {WORKERS / SLOW_SECONDS:.0f} req/s")
    ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
