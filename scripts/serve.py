"""Stdlib HTTP server for the web app: static files from web/ + the JSON API.

    python scripts/serve.py [--host 127.0.0.1] [--port 8000] [--open]

Contract: docs/web_api.md. No Flask/FastAPI, no new dependencies.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import traceback
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
sys.path.insert(0, str(ROOT / "src"))

from rebalance import service  # noqa: E402

MAX_BODY = 2 * 1024 * 1024  # 2 MB
JSON_ERROR_FIELDS = {"extra_events": 422}
CACHEABLE_MAX_AGE = 3600  # /vendor/ and .glb: rarely change
DEV_MODE = False  # --dev: no-store for static files too


class Handler(SimpleHTTPRequestHandler):
    server_version = "scooter-web/1.0"
    extensions_map = {
        **SimpleHTTPRequestHandler.extensions_map,
        ".js": "text/javascript",
        ".mjs": "text/javascript",
        ".json": "application/json",
        ".css": "text/css",
        ".png": "image/png",
        ".mp4": "video/mp4",
        ".gif": "image/gif",
        ".svg": "image/svg+xml",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(WEB), **kwargs)

    # ------------------------------------------------------------- plumbing

    def log_message(self, fmt, *args):
        sys.stderr.write(f"[serve] {self.command} {self.path} {fmt % args}\n")

    def _log(self, status: int, started: float) -> None:
        elapsed = (time.perf_counter() - started) * 1000
        sys.stderr.write(f"[serve] {self.command} {self.path} {status} {elapsed:.1f}ms\n")

    def _cache_policy(self) -> str:
        path = urlparse(self.path).path
        if path.startswith("/api/"):
            return "no-store"
        if path.startswith("/vendor/") or path.lower().endswith(".glb"):
            return f"public, max-age={CACHEABLE_MAX_AGE}"
        return "no-store" if DEV_MODE else "no-cache"

    def end_headers(self) -> None:
        self.send_header("Cache-Control", self._cache_policy())
        super().end_headers()

    def _send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _fail(self, status: int, message: str, field: str | None = None) -> None:
        self._send_json(status, {"error": message, "field": field})

    @staticmethod
    def _error_status(exc: service.ServiceError) -> int:
        return JSON_ERROR_FIELDS.get(exc.field or "", 400)

    # ---------------------------------------------------------------- routes

    def do_GET(self) -> None:  # noqa: N802 - http.server API
        path = urlparse(self.path).path
        if path == "/":
            self.send_response(302)
            self.send_header("Location", "/app/")
            self.end_headers()
            return
        if not path.startswith("/api/"):
            super().do_GET()
            return

        started = time.perf_counter()
        try:
            if path == "/api/health":
                payload = {"ok": True, "version": "1"}
            elif path == "/api/benchmarks":
                payload = {"benchmarks": service.list_benchmarks()}
            elif path.startswith("/api/benchmarks/"):
                bench_id = unquote(path.rsplit("/", 1)[-1])
                payload = service.load_benchmark_dict(bench_id)
            else:
                return self._fail(404, "not found", None)
        except service.ServiceError as exc:
            status = self._error_status(exc)
            self._fail(status, str(exc), exc.field)
            self._log(status, started)
            return
        except Exception as exc:  # noqa: BLE001 - the API must stay up
            traceback.print_exc()
            self._fail(500, f"internal error: {exc}", None)
            self._log(500, started)
            return

        self._send_json(200, payload)
        self._log(200, started)

    def do_POST(self) -> None:  # noqa: N802 - http.server API
        path = urlparse(self.path).path
        started = time.perf_counter()
        if not path.startswith("/api/"):
            return self._fail(404, "not found", None)

        try:
            length = int(self.headers.get("Content-Length") or 0)
            if length > MAX_BODY:
                self._fail(413, "request body is too large (2 MB limit)", "body")
                self._log(413, started)
                return
            raw = self.rfile.read(length) if length else b""
            try:
                body = json.loads(raw or b"{}")
            except json.JSONDecodeError as exc:
                raise service.ServiceError(f"invalid JSON: {exc.msg}", "body") from exc
            if not isinstance(body, dict):
                raise service.ServiceError("body must be a JSON object", "body")

            if path == "/api/generate":
                payload = service.generate(body)
            elif path == "/api/solve":
                payload = service.solve(body["scenario"], body["algo"],
                                        body.get("seed", 0), body.get("budget", "fast"))
            elif path == "/api/simulate":
                payload = service.simulate(
                    body["scenario"], body["plan"], body.get("extra_events"),
                    bool(body.get("reoptimize", False)), body.get("dt", 0.5))
            elif path == "/api/compare":
                payload = service.compare(body["scenario"], body["algos"],
                                          body.get("seed", 0), body.get("budget", "fast"))
            else:
                return self._fail(404, "not found", None)
        except service.ServiceError as exc:
            status = self._error_status(exc)
            self._fail(status, str(exc), exc.field)
            self._log(status, started)
            return
        except KeyError as exc:
            self._fail(400, f"missing field: {exc}", str(exc).strip("'"))
            self._log(400, started)
            return
        except Exception as exc:  # noqa: BLE001 - the API must stay up
            traceback.print_exc()
            self._fail(500, f"internal error: {exc}", None)
            self._log(500, started)
            return

        self._send_json(200, payload)
        self._log(200, started)


def build_server(host: str = "127.0.0.1", port: int = 8000) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer((host, port), Handler)
    server.daemon_threads = True
    return server


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--open", action="store_true", help="open the app in a browser")
    parser.add_argument("--dev", action="store_true",
                        help="send Cache-Control: no-store for static files")
    args = parser.parse_args()
    global DEV_MODE
    DEV_MODE = args.dev

    server = build_server(args.host, args.port)
    url = f"http://{args.host}:{args.port}/app/"
    print(f"serving {WEB} at {url}")
    if args.open:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nstopping")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
