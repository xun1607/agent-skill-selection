from __future__ import annotations

from datetime import datetime
import json
from pathlib import Path
import re
from typing import Any

from .swebench import RUN_ID, parse_trajectory, read_manifest, trajectory_steps


def _read_json(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, json.JSONDecodeError):
        return None
    return value if isinstance(value, dict) else None


def _report_path(run: Path, manifest: dict[str, Any]) -> Path | None:
    configured = manifest.get("report")
    candidates = [run / "console.eval.json"]
    if configured:
        candidate = Path(str(configured))
        if not candidate.is_absolute():
            candidate = run / candidate
        try:
            candidate.resolve().relative_to(run.resolve())
        except (OSError, ValueError):
            pass
        else:
            candidates.insert(0, candidate)
    return next((path for path in candidates if path.is_file()), None)


def _report(run: Path, manifest: dict[str, Any]) -> dict[str, Any] | None:
    path = _report_path(run, manifest)
    return _read_json(path) if path else None


SECRET_PATTERNS = (
    re.compile(r"\bsk-[A-Za-z0-9_-]{12,}\b"),
    re.compile(r"(?i)\b(bearer\s+)[A-Za-z0-9._~+/-]{12,}"),
    re.compile(r"(?i)\b(api[_-]?key|token|secret|password)(\s*[:=]\s*)[^\s,;]+"),
)


def _redact(value: str) -> str:
    result = value
    for pattern in SECRET_PATTERNS:
        if pattern.groups == 0:
            result = pattern.sub("[REDACTED]", result)
        elif pattern.groups == 1:
            result = pattern.sub(r"\1[REDACTED]", result)
        else:
            result = pattern.sub(r"\1\2[REDACTED]", result)
    return result


def _sanitize(value: Any) -> Any:
    if isinstance(value, str):
        return _redact(value)
    if isinstance(value, list):
        return [_sanitize(item) for item in value]
    if isinstance(value, dict):
        return {key: _sanitize(item) for key, item in value.items()}
    return value


def _outcome(manifest: dict[str, Any], report: dict[str, Any] | None) -> str | None:
    if report is None:
        return None
    instance = str(manifest.get("task", {}).get("instance_id") or "")
    if instance and instance in report.get("resolved_ids", []):
        return "resolved"
    if instance and instance in report.get("unresolved_ids", []):
        return "unresolved"
    return None


def _elapsed_seconds(manifest: dict[str, Any]) -> float | None:
    try:
        start = datetime.fromisoformat(str(manifest["created_at"]).replace("Z", "+00:00"))
        end = datetime.fromisoformat(str(manifest["updated_at"]).replace("Z", "+00:00"))
        return max(0.0, (end - start).total_seconds())
    except (KeyError, TypeError, ValueError):
        return None


def _condition(manifest: dict[str, Any]) -> str | None:
    if "skill_config" not in manifest:
        return None
    skill = manifest.get("skill_config")
    return Path(str(skill)).name if skill else "No skill overlay"


def _agent(manifest: dict[str, Any]) -> str | None:
    if manifest.get("agent"):
        return str(manifest["agent"])
    runner = manifest.get("runner")
    if isinstance(runner, dict) and runner.get("name"):
        return str(runner["name"])
    command = manifest.get("agent_command")
    if isinstance(command, list) and command:
        executable = Path(str(command[0])).stem.lower()
        if executable == "mini-extra" or "swebench-single" in command:
            return "mini-SWE-agent"
    return None


def _number(value: Any) -> int | float | None:
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def _usage(stats: dict[str, Any]) -> dict[str, int | float | None]:
    input_tokens = _number(stats.get("input_tokens"))
    output_tokens = _number(stats.get("output_tokens"))
    total_tokens = _number(stats.get("total_tokens"))
    if total_tokens is None and input_tokens is not None and output_tokens is not None:
        total_tokens = input_tokens + output_tokens
    return {
        "modelRequests": _number(stats.get("api_calls")),
        "inputTokens": input_tokens,
        "outputTokens": output_tokens,
        "totalTokens": total_tokens,
    }


def run_summary(run: Path) -> dict[str, Any]:
    manifest = read_manifest(run)
    report_exists = _report_path(run, manifest) is not None
    task = manifest.get("task") if isinstance(manifest.get("task"), dict) else {}
    trajectory_summary = manifest.get("trajectory_summary") if isinstance(manifest.get("trajectory_summary"), dict) else {}
    return {
        "id": run.name,
        "createdAt": manifest.get("created_at"),
        "updatedAt": manifest.get("updated_at"),
        "state": manifest.get("state"),
        "outcome": str(manifest.get("state", "")).lower() if report_exists and manifest.get("state") in {"RESOLVED", "UNRESOLVED"} else None,
        "taskId": task.get("id"),
        "instanceId": task.get("instance_id"),
        "taskDescription": task.get("description"),
        "benchmark": "SWE-bench",
        "benchmarkVariant": task.get("subset"),
        "split": task.get("split"),
        "revision": task.get("revision") or task.get("base_commit"),
        "agent": _agent(manifest),
        "model": manifest.get("model"),
        "condition": _condition(manifest),
        "costLimit": manifest.get("cost_limit"),
        "requestedTimeLimitSeconds": manifest.get("requested_time_limit_seconds"),
        "timeLimitEnforced": False,
        "cost": trajectory_summary.get("cost"),
        **_usage(trajectory_summary),
        "elapsedSeconds": _elapsed_seconds(manifest),
        "hasTrajectory": (run / "trajectory.json").is_file(),
        "hasPatch": bool(trajectory_summary.get("patch")),
        "hasGraderReport": report_exists,
    }


def run_detail(run: Path) -> dict[str, Any]:
    manifest = read_manifest(run)
    summary = run_summary(run)
    trajectory = run / "trajectory.json"
    try:
        parsed = parse_trajectory(trajectory) if trajectory.is_file() else {}
        steps = trajectory_steps(trajectory) if trajectory.is_file() else []
    except (OSError, ValueError, json.JSONDecodeError):
        parsed, steps = {}, []
    report = _report(run, manifest)
    trajectory_value = _read_json(trajectory) if trajectory.is_file() else None
    model_stats = ((trajectory_value or {}).get("info") or {}).get("model_stats") or {}
    activity = []
    for step in steps:
        content = str(step.get("content") or "")
        commands = step.get("commands") or []
        role = str(step.get("role") or "")
        if not commands and role not in {"tool", "exit"}:
            continue
        visible_content = content if role in {"tool", "exit"} else ""
        activity.append({
            "step": step.get("step"),
            "role": role,
            "commands": [_redact(str(command)) for command in commands],
            "returncode": step.get("returncode"),
            "content": _redact(visible_content[-8000:]),
        })
    return {
        **summary,
        "outcome": _outcome(manifest, report),
        "cost": parsed.get("cost") if "cost" in parsed else summary.get("cost"),
        **_usage(model_stats if isinstance(model_stats, dict) else {}),
        "activity": activity,
        "patch": _redact(str(parsed.get("patch"))) if parsed.get("patch") else None,
        "trajectorySummary": {key: parsed.get(key) for key in ("exit_status", "api_calls", "cost", "commands", "failed_commands", "test_commands", "messages")},
        "graderReport": _sanitize(report),
        "error": _redact(str(manifest.get("error"))) if manifest.get("error") else None,
    }


def list_runs(root: Path) -> list[dict[str, Any]]:
    if not root.is_dir():
        return []
    runs = []
    for manifest in root.glob("*/manifest.json"):
        try:
            runs.append(run_summary(manifest.parent))
        except (OSError, ValueError, json.JSONDecodeError, KeyError):
            continue
    return sorted(runs, key=lambda item: str(item.get("createdAt") or ""), reverse=True)


def resolve_run(root: Path, run_id: str) -> Path:
    if not RUN_ID.fullmatch(run_id):
        raise ValueError("invalid run id")
    run = (root / run_id).resolve()
    run.relative_to(root.resolve())
    if not (run / "manifest.json").is_file():
        raise FileNotFoundError(run_id)
    return run
