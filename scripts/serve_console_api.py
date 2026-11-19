from __future__ import annotations

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from skill_selection.console.artifacts import list_runs, resolve_run, run_detail  # noqa: E402


class Handler(BaseHTTPRequestHandler):
    runs_root = ROOT / "artifacts/console"

    def _send(self, status: int, value: object) -> None:
        body = json.dumps(value, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path == "/api/runs":
            self._send(200, {"runs": list_runs(self.runs_root)})
            return
        prefix = "/api/runs/"
        if path.startswith(prefix) and "/" not in path[len(prefix):]:
            try:
                run = resolve_run(self.runs_root, unquote(path[len(prefix):]))
                self._send(200, run_detail(run))
            except FileNotFoundError:
                self._send(404, {"error": "Run không tồn tại"})
            except ValueError:
                self._send(400, {"error": "Run ID không hợp lệ"})
            except (OSError, json.JSONDecodeError) as error:
                self._send(500, {"error": f"Không đọc được artifact: {error}"})
            return
        self._send(404, {"error": "Not found"})

    def log_message(self, format: str, *args: object) -> None:
        sys.stderr.write("console-api: " + format % args + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Read-only API for artifacts/console")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Console artifact API: http://{args.host}:{args.port}/api/runs")
    server.serve_forever()


if __name__ == "__main__":
    main()
