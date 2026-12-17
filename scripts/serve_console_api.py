from __future__ import annotations

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from skill_selection.console.artifacts import list_runs, resolve_run, run_detail  # noqa: E402
from skill_selection.console.launch import prepare_run, validate_request  # noqa: E402
from skill_selection.console.swebench import read_manifest, update_manifest  # noqa: E402
from skill_selection.console.pilot_experiments import (  # noqa: E402
    PILOT_ID, artifact_content, experiment_detail, list_experiments,
)
from skill_selection.console.trajectory_transfer import (  # noqa: E402
    list_transfer_runs, transfer_run_detail,
)


class Handler(BaseHTTPRequestHandler):
    runs_root = ROOT / "artifacts/console"
    tasks_path = ROOT / "config/console/tasks.yaml"
    mini_root = Path(os.environ.get("MINI_SWE_AGENT_ROOT", r"D:\2026.1\GR\tuan 9\mini-swe-agent"))

    def _send(self, status: int, value: object) -> None:
        body = json.dumps(value, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_payload(self, required: bool = True) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        if length == 0 and not required:
            return {}
        if length <= 0 or length > 65536:
            raise ValueError("Request body không hợp lệ")
        payload = json.loads(self.rfile.read(length).decode("utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("Request body phải là object")
        return payload

    def _spawn_worker(self, run: Path, stage: str) -> str:
        manifest = read_manifest(run)
        expected = {"agent": {"CONFIGURED", "CREATED"}, "evaluator": {"AGENT_SUBMITTED"}}[stage]
        if manifest.get("state") not in expected:
            raise ValueError(f"Không thể chạy {stage} từ state {manifest.get('state')}")
        if (run / f".{stage}.lock").exists():
            raise ValueError(f"{stage} đã được launch cho run này")

        queued_state = "AGENT_QUEUED" if stage == "agent" else "EVALUATOR_QUEUED"
        command = [sys.executable, "-m", "skill_selection.console.worker", stage, "--run", str(run)]
        env = {**os.environ, "PYTHONPATH": str(ROOT / "src") + os.pathsep + os.environ.get("PYTHONPATH", "")}
        # XDG_CACHE_HOME may point at an unrelated or removed application cache.
        # Prefer the user's existing Hugging Face cache unless HF_HOME was
        # explicitly configured by the caller.
        default_hf_home = Path.home() / ".cache" / "huggingface"
        if not env.get("HF_HOME") and default_hf_home.is_dir():
            env["HF_HOME"] = str(default_hf_home)
        update_manifest(run, state=queued_state, runtime_hf_home=env.get("HF_HOME"))
        flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        try:
            with (run / "worker.log").open("a", encoding="utf-8") as output:
                subprocess.Popen(
                    command, cwd=ROOT, env=env, stdout=output, stderr=subprocess.STDOUT,
                    creationflags=flags, start_new_session=os.name != "nt",
                )
        except OSError as error:
            failed = "AGENT_FAILED" if stage == "agent" else "EVALUATOR_ERROR"
            update_manifest(run, state=failed, error=f"launch failed: {error}")
            raise
        return queued_state

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path == "/api/health":
            self._send(200, {
                "service": "benchmark-console-api",
                "version": 3,
                "capabilities": ["read-runs", "prepare-run", "launch-agent", "launch-evaluator", "read-trajectory-transfer"],
            })
            return
        if path == "/api/runs":
            self._send(200, {"runs": list_runs(self.runs_root)})
            return
        if path == "/api/experiments":
            try:
                self._send(200, {"experiments": list_experiments()})
            except (OSError, ValueError, json.JSONDecodeError) as error:
                self._send(500, {"error": f"Cannot read experiment artifacts: {error}"})
            return
        if path == "/api/trajectory-transfer":
            try:
                self._send(200, list_transfer_runs())
            except (OSError, ValueError, json.JSONDecodeError) as error:
                self._send(500, {"error": f"Cannot read trajectory-transfer artifacts: {error}"})
            return
        transfer_prefix = "/api/trajectory-transfer/"
        if path.startswith(transfer_prefix) and "/" not in path[len(transfer_prefix):]:
            try:
                self._send(200, transfer_run_detail(unquote(path[len(transfer_prefix):])))
            except FileNotFoundError:
                self._send(404, {"error": "Parsed trajectory unavailable"})
            except (OSError, ValueError, json.JSONDecodeError) as error:
                self._send(500, {"error": f"Cannot read parsed trajectory: {error}"})
            return
        if path == f"/api/experiments/{PILOT_ID}":
            try:
                self._send(200, experiment_detail(PILOT_ID))
            except FileNotFoundError:
                self._send(404, {"error": "Pilot artifacts unavailable"})
            except (OSError, ValueError, json.JSONDecodeError) as error:
                self._send(500, {"error": f"Cannot read pilot detail: {error}"})
            return
        artifact_prefix = f"/api/experiments/{PILOT_ID}/artifacts/"
        if path.startswith(artifact_prefix):
            try:
                name, body, content_type = artifact_content(path[len(artifact_prefix):])
                self.send_response(200)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Disposition", f'attachment; filename="{name}"')
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            except FileNotFoundError:
                self._send(404, {"error": "Artifact unavailable"})
            except (OSError, ValueError, json.JSONDecodeError) as error:
                self._send(500, {"error": f"Cannot read artifact: {error}"})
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

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        try:
            action = re.fullmatch(r"/api/runs/([^/]+)/(launch|evaluate)", path)
            if action:
                run = resolve_run(self.runs_root, unquote(action.group(1)))
                stage = "agent" if action.group(2) == "launch" else "evaluator"
                payload = self._read_payload(required=stage == "agent")
                if stage == "agent":
                    manifest = read_manifest(run)
                    confirmed = payload.get("confirmedCostLimit")
                    if not isinstance(confirmed, (int, float)) or confirmed != manifest.get("cost_limit"):
                        raise ValueError("Ngân sách xác nhận không khớp cost limit trong manifest")
                state = self._spawn_worker(run, stage)
                self._send(202, {"runId": run.name, "state": state})
                return

            if path not in {"/api/run-configs/validate", "/api/run-configs"}:
                self._send(404, {"error": "Not found"})
                return
            payload = self._read_payload()
            if path.endswith("/validate"):
                result = validate_request(payload, self.tasks_path, self.mini_root)
                self._send(200 if result["valid"] else 422, result)
            else:
                self._send(201, prepare_run(ROOT, payload, self.tasks_path, self.mini_root))
        except FileNotFoundError:
            self._send(404, {"error": "Run không tồn tại"})
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as error:
            self._send(422, {"error": str(error)})
        except OSError as error:
            self._send(500, {"error": f"Không thực hiện được thao tác: {error}"})

    def log_message(self, format: str, *args: object) -> None:
        sys.stderr.write("console-api: " + format % args + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Console API for artifact reads and run execution")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Console API: http://{args.host}:{args.port}/api/runs")
    server.serve_forever()


if __name__ == "__main__":
    main()
