from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Any

from .swebench import agent_command, create_run, evaluator_command, load_tasks, update_manifest

MODEL_NAME = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.@:-]+$")
SUPPORTED_MODELS = {"openai/gpt-5.4-mini"}


def _mini_version(mini_root: Path) -> str | None:
    source = mini_root / "src/minisweagent/__init__.py"
    if not source.is_file():
        return None
    match = re.search(r'^__version__\s*=\s*["\']([^"\']+)', source.read_text(encoding="utf-8"), re.MULTILINE)
    return match.group(1) if match else None


def _mini_commit(mini_root: Path) -> str | None:
    git = mini_root / ".git"
    try:
        head = (git / "HEAD").read_text(encoding="utf-8").strip()
        if head.startswith("ref: "):
            return (git / head[5:]).read_text(encoding="utf-8").strip()
        return head or None
    except OSError:
        return None


def validate_request(payload: dict[str, Any], tasks_path: Path, mini_root: Path) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    tasks = load_tasks(tasks_path)
    task = next((row for row in tasks if row["instance_id"] == payload.get("taskId")), None)
    if task is None:
        errors.append("Task không có trong config/console/tasks.yaml.")

    expected_benchmark = f"swebench-{task['subset']}" if task else None
    if task and payload.get("benchmarkId") != expected_benchmark:
        errors.append("Benchmark variant/split không khớp metadata task.")
    if payload.get("agent") != "mini_swe_agent":
        errors.append("Adapter hiện chỉ hỗ trợ mini-SWE-agent.")
    model = str(payload.get("model") or "")
    if not MODEL_NAME.fullmatch(model):
        errors.append("Model phải có provider prefix, ví dụ openai/gpt-5.4-mini.")
    elif model not in SUPPORTED_MODELS:
        errors.append("Luồng chạy thật hiện chỉ được kiểm chứng với openai/gpt-5.4-mini; không được dùng model mock.")
    conditions = [name for name, selected in (("no-skill", payload.get("noSkill")), ("fixed-skill", payload.get("fixedSkill"))) if selected]
    if len(conditions) != 1:
        errors.append("Bản adapter này yêu cầu đúng một điều kiện skill.")
    elif conditions[0] != "no-skill":
        errors.append("Fixed skill chưa được nối với --skill-id/--skill-path/--skill-evidence.")
    if payload.get("repetitions") != 1:
        errors.append("Bản adapter này yêu cầu repetitions = 1.")
    cost_limit = payload.get("costLimit")
    if not isinstance(cost_limit, (int, float)) or isinstance(cost_limit, bool) or cost_limit <= 0:
        errors.append("API cost limit phải là số dương.")
    if not (mini_root / ".venv/Scripts/mini-extra.exe").is_file():
        errors.append("Không tìm thấy mini-extra.exe trong virtual environment của runner.")
    if not (mini_root / ".venv/Scripts/python.exe").is_file():
        errors.append("Không tìm thấy Python executable của runner.")

    warnings.append("Time limit được lưu làm requested metadata nhưng chưa được runner enforce.")
    warnings.append("Credential không được chép vào artifact; mini-SWE-agent tự nạp environment/global config khi launch.")
    warnings.append("Quyền truy cập model chỉ được xác nhận khi launch; secret không được ghi vào artifact.")
    return {
        "valid": not errors,
        "errors": errors,
        "warnings": warnings,
        "task": task,
        "condition": conditions[0] if len(conditions) == 1 else None,
        "runner": {
            "name": "mini-SWE-agent",
            "version": _mini_version(mini_root),
            "commit": _mini_commit(mini_root),
            "python": str((mini_root / ".venv/Scripts/python.exe").resolve()),
            "executable": str((mini_root / ".venv/Scripts/mini-extra.exe").resolve()),
            "workingDirectory": str(mini_root.resolve()),
        },
    }


def prepare_run(root: Path, payload: dict[str, Any], tasks_path: Path, mini_root: Path) -> dict[str, Any]:
    validation = validate_request(payload, tasks_path, mini_root)
    if not validation["valid"]:
        raise ValueError(" ".join(validation["errors"]))
    task = validation["task"]
    run = create_run(root, task, str(payload["model"]), mini_root, float(payload["costLimit"]))
    manifest = update_manifest(
        run,
        state="CONFIGURED",
        experiment_name=str(payload.get("name") or ""),
        condition="no-skill",
        repetition=1,
        requested_time_limit_seconds=payload.get("timeLimit"),
        runner=validation["runner"],
        preparation_warnings=validation["warnings"],
    )
    launch = agent_command(run, manifest)
    evaluator, _ = evaluator_command(run, manifest, run / "prediction.json")
    manifest = update_manifest(run, launch_command=launch, evaluator_command_template=evaluator)
    return {
        "runId": manifest["run_id"],
        "manifest": str((run / "manifest.json").resolve()),
        "workingDirectory": str(mini_root.resolve()),
        "launchCommand": launch,
        "evaluatorCommandTemplate": evaluator,
        "warnings": validation["warnings"],
    }


def safe_plan_json(value: dict[str, Any]) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2)
