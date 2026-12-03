"""Read-only adapter for the retained pilot pair.

Raw experiment files are never modified. Manual annotations live under src/pilot.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Any
import zipfile

from .artifacts import _sanitize

PILOT_ID = "pair_001_retry1"
ROOT = Path(__file__).resolve().parents[3]
PILOT = ROOT / "artifacts" / "pilot" / PILOT_ID
ANNOTATIONS = ROOT / "src" / "pilot" / "annotations"


def _json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected JSON object: {path.name}")
    return value


def _prediction_patch(arm: str) -> str:
    value = json.loads((PILOT / f"{arm}.prediction.json").read_text(encoding="utf-8"))
    row = value[0] if isinstance(value, list) and value else value
    return str(row.get("model_patch") or "") if isinstance(row, dict) else ""


def _report(arm: str) -> dict[str, Any] | None:
    run_id = f"pilot_pair001_retry1_{arm}"
    path = (PILOT / "logs" / "run_evaluation" / run_id /
            f"openai__gpt-5.4-mini_{arm}" / "pytest-dev__pytest-7236" / "report.json")
    if not path.is_file():
        return None
    return _json(path).get("pytest-dev__pytest-7236")


def _message(message: dict[str, Any], index: int) -> dict[str, Any]:
    extra = message.get("extra") or {}
    actions = extra.get("actions") or []
    calls = message.get("tool_calls") or []
    commands = [str(action.get("command") or "") for action in actions if isinstance(action, dict)]
    if not commands:
        commands = [str((call.get("function") or {}).get("arguments") or "")
                    for call in calls if isinstance(call, dict)]
    return _sanitize({
        "index": index,
        "role": message.get("role"),
        "content": message.get("content") or "",
        "commands": commands,
        "returncode": extra.get("returncode"),
        "timestamp": extra.get("timestamp"),
    })


def _arm(arm: str, stats: dict[str, Any], include_messages: bool) -> dict[str, Any]:
    trajectory = _json(PILOT / f"{arm}.traj.json")
    evidence = _json(PILOT / f"{arm}.traj.skill_evidence.json")
    report = _report(arm)
    config = trajectory["info"]["config"]
    result = {
        "id": arm,
        "label": "Control · No Skill" if arm == "control" else "Treatment · systematic-debugging",
        "metrics": stats,
        "evaluator": report,
        "skillEvidence": {key: evidence.get(key) for key in
                          ("provided", "exposed_in_initial_system_message", "accessed", "behavior_status", "package_sha256")},
        "config": _sanitize(config),
        "messageCount": len(trajectory["messages"]),
        "startedAt": (PILOT / f"{arm}.started_utc.txt").read_text(encoding="utf-8").strip(),
        "patch": _sanitize(_prediction_patch(arm)),
    }
    if include_messages:
        result["messages"] = [_message(message, index) for index, message in enumerate(trajectory["messages"])]
    return result


def _ready() -> bool:
    return all((PILOT / name).is_file() for name in
               ("analysis_summary.json", "control.traj.json", "treatment.traj.json"))


def list_experiments() -> list[dict[str, Any]]:
    if not _ready():
        return []
    summary = _json(PILOT / "analysis_summary.json")
    arms = summary["arms"]
    plan = (ROOT / "src/pilot/paired_run_plan.md").read_text(encoding="utf-8")
    snapshot_match = re.search(r"pinned SWE-bench Verified snapshot `([0-9a-f]{40})`", plan)
    return [{
        "id": PILOT_ID,
        "name": "Pilot pair 001 · Systematic Debugging",
        "objective": "Quan sát ảnh hưởng của skill lên quy trình debugging của coding agent.",
        "metadataSource": "Research UI label/objective curated from the updated research scope; run metrics come from retained artifacts.",
        "benchmark": "SWE-bench Verified",
        "datasetRevision": snapshot_match.group(1) if snapshot_match else None,
        "instanceId": summary["instance_id"],
        "agent": "mini-SWE-agent 2.4.6",
        "model": "openai/gpt-5.4-mini",
        "skill": "systematic-debugging",
        "startedAt": (PILOT / "control.started_utc.txt").read_text(encoding="utf-8").strip(),
        "cost": sum(float(row.get("model_cost_usd") or 0) for row in arms.values()),
        "runs": [{"id": arm, "resolved": row.get("resolved"), "cost": row.get("model_cost_usd")}
                 for arm, row in arms.items()],
        "source": "artifacts/pilot/pair_001_retry1/analysis_summary.json",
    }]


def experiment_detail(experiment_id: str) -> dict[str, Any]:
    if experiment_id != PILOT_ID or not _ready():
        raise FileNotFoundError(experiment_id)
    summary = _json(PILOT / "analysis_summary.json")
    item = list_experiments()[0]
    annotations = _json(ANNOTATIONS / f"{PILOT_ID}.json")
    with zipfile.ZipFile(PILOT / "treatment.traj.skill_evidence.package.zip") as package:
        skill_text = package.read("SKILL.md").decode("utf-8")
        package_files = package.namelist()
    catalog = []
    for line in (ROOT / "src/pilot/instruction_catalog.md").read_text(encoding="utf-8").splitlines():
        cells = [cell.strip().strip("`") for cell in line.strip().strip("|").split("|")]
        if len(cells) >= 5 and re.fullmatch(r"SD\d{2}", cells[0]):
            catalog.append({"id": cells[0], "location": cells[1], "instruction": cells[2], "evidenceToLookFor": cells[3], "applicability": cells[4]})
    return {
        **item,
        "runs": {arm: _arm(arm, summary["arms"][arm], True) for arm in ("control", "treatment")},
        "nonSkillConfigEqual": summary.get("non_skill_config_equal"),
        "evaluatorVersion": summary.get("evaluator"),
        "annotations": annotations,
        "instructionCatalog": catalog,
        "skillText": skill_text,
        "packageFiles": package_files,
        "artifacts": artifact_catalog(),
        "report": (ROOT / "src/pilot/pair_001_report.md").read_text(encoding="utf-8"),
    }


def artifact_catalog() -> list[dict[str, str]]:
    files = {
        "summary": PILOT / "analysis_summary.json",
        "control-trajectory": PILOT / "control.traj.json",
        "treatment-trajectory": PILOT / "treatment.traj.json",
        "control-skill-evidence": PILOT / "control.traj.skill_evidence.json",
        "treatment-skill-evidence": PILOT / "treatment.traj.skill_evidence.json",
        "control-patch": PILOT / "control.prediction.json",
        "treatment-patch": PILOT / "treatment.prediction.json",
        "control-evaluator": PILOT / "logs/run_evaluation/pilot_pair001_retry1_control/openai__gpt-5.4-mini_control/pytest-dev__pytest-7236/report.json",
        "treatment-evaluator": PILOT / "logs/run_evaluation/pilot_pair001_retry1_treatment/openai__gpt-5.4-mini_treatment/pytest-dev__pytest-7236/report.json",
        "annotations": ANNOTATIONS / f"{PILOT_ID}.json",
        "instruction-catalog": ROOT / "src/pilot/instruction_catalog.md",
        "pilot-report": ROOT / "src/pilot/pair_001_report.md",
        "skill-package": PILOT / "treatment.traj.skill_evidence.package.zip",
    }
    return [{"key": key, "path": path.relative_to(ROOT).as_posix(), "available": path.is_file()}
            for key, path in files.items()]


def artifact_content(key: str) -> tuple[str, bytes, str]:
    if not re.fullmatch(r"[a-z-]+", key):
        raise FileNotFoundError(key)
    item = next((row for row in artifact_catalog() if row["key"] == key and row["available"]), None)
    if item is None:
        raise FileNotFoundError(key)
    path = ROOT / item["path"]
    if path.suffix == ".zip":
        return path.name, path.read_bytes(), "application/zip"
    if path.suffix == ".json":
        body = json.dumps(_sanitize(json.loads(path.read_text(encoding="utf-8"))), ensure_ascii=False, indent=2).encode("utf-8")
        return path.name, body, "application/json; charset=utf-8"
    return path.name, _sanitize(path.read_text(encoding="utf-8")).encode("utf-8"), "text/plain; charset=utf-8"
