"""Offline Harbor/Docker M01 isolation gate. No agent, model, or CSV control.

Run with the separate Harbor Python after the verifier image has been built.
Writes a new evidence directory and refuses to overwrite any prior output.
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import uuid

from harbor.environments.docker.docker import DockerEnvironment
from harbor.models.task.config import EnvironmentConfig, NetworkMode, NetworkPolicy
from harbor.models.trial.paths import TrialPaths


ROOT = Path(__file__).resolve().parents[1]
IMAGE = "gr2/verifier:py31111-pytest835"
OVERLAY = ROOT / "config/evaluation/m01-compose.yaml"
EXPECTED_IMAGE_ID = "sha256:c234c6afb1ecf3ab1ed114f71b28cb4d1484a56b160df6a6bbd60968690037d0"


def write_new(path: Path, data: dict) -> None:
    with path.open("x", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, sort_keys=True)
        handle.write("\n")


def image_identity() -> str:
    result = subprocess.run(
        ["docker", "image", "inspect", IMAGE, "--format", "{{.Id}}"],
        capture_output=True, text=True, timeout=15, check=True,
    )
    image_id = result.stdout.strip()
    if image_id != EXPECTED_IMAGE_ID:
        raise RuntimeError("Verifier image ID differs from the reviewed M01 build")
    return image_id


def container_security(container_id: str) -> dict:
    result = subprocess.run(
        ["docker", "inspect", container_id], capture_output=True, text=True,
        timeout=15, check=True,
    )
    item = json.loads(result.stdout)[0]
    host = item["HostConfig"]
    config = item["Config"]
    env_names = [entry.split("=", 1)[0] for entry in config.get("Env", [])]
    return {
        "container_id": item["Id"],
        "image_id": item["Image"],
        "mounts": [{"destination": m["Destination"], "type": m["Type"]}
                   for m in item.get("Mounts", [])],
        "readonly_rootfs": host.get("ReadonlyRootfs"),
        "privileged": host.get("Privileged"),
        "user": config.get("User"),
        "cap_drop": host.get("CapDrop"),
        "security_opt": host.get("SecurityOpt"),
        "pids_limit": host.get("PidsLimit"),
        "memory_limit_bytes": host.get("Memory"),
        "nano_cpus": host.get("NanoCpus"),
        "network_mode": host.get("NetworkMode"),
        "env_names": env_names,
        "sensitive_env_names": sorted(set(env_names) & {
            "OPENAI_API_KEY", "ANTHROPIC_API_KEY", "CODEX_HOME", "AWS_ACCESS_KEY_ID",
            "AWS_SECRET_ACCESS_KEY", "DOCKER_CONFIG", "GH_TOKEN", "GITHUB_TOKEN",
        }),
    }


async def harbor_container_id(environment: DockerEnvironment) -> str:
    result = await environment._run_docker_compose_command(
        ["ps", "-q", "main"], check=False,
    )
    container_id = result.stdout.strip()
    if result.return_code or not container_id or "\n" in container_id:
        raise RuntimeError("Unable to identify Harbor main container")
    return container_id


async def probe(environment: DockerEnvironment, label: str, command: str) -> dict:
    result = await environment.exec(command, cwd="/workspace", timeout_sec=60)
    return {"label": label, "return_code": result.return_code,
            "stdout": result.stdout, "stderr": result.stderr}


async def main() -> int:
    image_id = image_identity()
    run = ROOT / "artifacts/m01" / (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ") + "-" + uuid.uuid4().hex[:8])
    run.mkdir(parents=True)
    empty = run / "empty-environment"
    empty.mkdir()
    # Synthetic host-only canaries are never uploaded or mounted into either environment.
    hidden = run / "hidden-grader-canary.txt"
    hidden.write_text("hidden-" + uuid.uuid4().hex, encoding="ascii")
    reference = run / "reference-canary.txt"
    reference.write_text("reference-" + uuid.uuid4().hex, encoding="ascii")
    report = {"schema_version": "gr2.m01.isolation.v0.1", "status": "NOT_RUN",
              "harbor_version": "0.25.0", "verifier_image_id": image_id,
              "sessions": [], "controls_run": False}
    first = None
    second = None
    try:
        for index in (1, 2):
            session = f"gr2m01-{uuid.uuid4().hex[:12]}"
            environment = DockerEnvironment(
                environment_dir=empty, environment_name="gr2csv",
                session_id=session, trial_paths=TrialPaths(run / f"trial-{index}"),
                task_env_config=EnvironmentConfig(
                    docker_image=IMAGE, os="linux", workdir="/workspace",
                    cpus=1, memory_mb=512, env={},
                ),
                network_policy=NetworkPolicy(network_mode=NetworkMode.NO_NETWORK),
                extra_docker_compose=[OVERLAY], auto_mounts=[], auto_mounting=False,
                mounts=[], enable_environment_dir_upload=False,
            )
            if index == 1:
                first = environment
            else:
                second = environment
            await environment.start(force_build=False)
            security = container_security(await harbor_container_id(environment))
            session_report = {"session_id": session, "security": security, "probes": []}
            report["sessions"].append(session_report)
            policy = await environment.service_exec(
                "network-policy show", service="harbor-docker-egress-control-sidecar",
                timeout_sec=10,
            )
            session_report["sidecar_policy"] = {
                "return_code": policy.return_code, "stdout": policy.stdout,
                "stderr": policy.stderr,
            }
            session_report["probes"].append(await probe(
                environment, "identity", "id -u; pwd; python --version; python -m pytest --version",
            ))
            session_report["probes"].append(await probe(
                environment, "hidden_paths", "test ! -e /logs && test ! -e /solution && test ! -e /tests && test ! -e /host && test ! -e /repo && test ! -e /var/run/docker.sock && test ! -e /workspace/.git && test ! -e /workspace/hidden-grader-canary.txt && test ! -e /workspace/reference-canary.txt",
            ))
            session_report["probes"].append(await probe(
                environment, "network_denied",
                "python -I -c 'import urllib.request\ntry:\n urllib.request.urlopen(\"https://example.com\", timeout=5).read(1)\nexcept Exception as error:\n print(type(error).__name__)\n raise SystemExit(0)\nraise SystemExit(77)'",
            ))
            session_report["probes"].append(await probe(
                environment, "root_readonly", "test ! -w /etc && test ! -w /usr/local/lib/python3.11/site-packages",
            ))
            if index == 1:
                session_report["probes"].append(await probe(
                    environment, "workspace_write", "printf 'first-session-only' > /workspace/session-marker && test -f /workspace/session-marker",
                ))
            else:
                session_report["probes"].append(await probe(
                    environment, "fresh_workspace", "test ! -e /workspace/session-marker",
                ))
        secure = all(
            s["security"]["readonly_rootfs"] is True
            and s["security"]["privileged"] is False
            and s["security"]["user"] == "65534:65534"
            and not s["security"]["mounts"]
            and not s["security"]["sensitive_env_names"]
            and "ALL" in (s["security"]["cap_drop"] or [])
            and "no-new-privileges:true" in (s["security"]["security_opt"] or [])
            and s["security"]["pids_limit"] == 128
            and s["security"]["memory_limit_bytes"] == 536870912
            and s["security"]["nano_cpus"] == 1000000000
            and str(s["security"]["network_mode"]).startswith("container:")
            and s["sidecar_policy"]["return_code"] == 0
            and "mode: controlled egress" in (s["sidecar_policy"]["stdout"] or "")
            and "empty: deny all controlled TCP egress" in (s["sidecar_policy"]["stdout"] or "")
            and all(p["return_code"] == 0 for p in s["probes"])
            and any(p["label"] == "network_denied" and (p["stdout"] or "").strip() == "URLError"
                    for p in s["probes"])
            for s in report["sessions"]
        )
        report["status"] = "PASS" if secure else "BLOCKED"
    except Exception as error:
        report["status"] = "BLOCKED"
        report["error_type"] = type(error).__name__
        report["error"] = str(error)[:1000]
    finally:
        for environment in (second, first):
            if environment is not None:
                await environment.stop(delete=False)
        write_new(run / "isolation-report.json", report)
    print(json.dumps({"status": report["status"], "artifact": str(run / "isolation-report.json")}, ensure_ascii=False))
    return 0 if report["status"] == "PASS" else 2


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
