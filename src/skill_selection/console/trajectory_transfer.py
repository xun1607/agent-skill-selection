"""Read-only view of the frozen v0.1 trajectory-transfer artifacts."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from .artifacts import _sanitize

ROOT = Path(__file__).resolve().parents[3]
ARTIFACTS = ROOT / "artifacts/trajectory_transfer_v0.1"
TRIAL_ANNOTATION = ROOT / "src/pilot/annotations/flask_4045_skill_trial_ai_assisted_v0.1.json"
RUN_IDS = (
    "matplotlib_25960_console",
    "flask_4045_skill",
    "sqlfluff_1625_no_skill",
)


def _object(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected JSON object: {path.name}")
    return value


def _inventory() -> list[dict[str, Any]]:
    records = _object(ARTIFACTS / "inventory.json").get("records")
    if not isinstance(records, list):
        raise ValueError("Invalid trajectory inventory")
    return records


def _export(run_id: str) -> dict[str, Any]:
    if run_id not in RUN_IDS:
        raise FileNotFoundError(run_id)
    return _object(ARTIFACTS / f"{run_id}.actions.json")


def list_transfer_runs() -> dict[str, Any]:
    records = _inventory()
    selected = []
    selected_hashes = set()
    for run_id in RUN_IDS:
        export = _export(run_id)
        selected_hashes.add(export["source_sha256"])
        source = next((row for row in records if row.get("source_sha256") == export.get("source_sha256")), None)
        if source is None:
            raise ValueError(f"Inventory has no source for {run_id}")
        diagnostics = export["diagnostics"]
        selected.append(_sanitize({
            "id": run_id,
            "instanceId": source.get("instance_id"),
            "repo": source.get("repo"),
            "agent": source.get("agent"),
            "model": source.get("model"),
            "messages": source.get("messages"),
            "toolCalls": diagnostics["tool_call_count"],
            "paired": diagnostics["paired"],
            "unknown": diagnostics["unknown"],
            "unknownComponents": diagnostics["unknown_components"],
            "other": diagnostics["operations"].get("OTHER_OPERATION", 0),
            "compound": diagnostics["compound"],
            "notExecuted": source.get("tool_observation_not_executed", 0),
            "hasPhaseTrial": run_id == "flask_4045_skill" and TRIAL_ANNOTATION.is_file(),
        }))
    inventory = []
    for row in records:
        relative_path = str(row.get("relative_path") or "")
        if row.get("source_sha256") in selected_hashes:
            state = "parsed"
        elif "pair_001_retry1" in relative_path:
            state = "pilot_baseline"
        elif row.get("complete_for_parser_audit"):
            state = "held_out"
        else:
            state = "incomplete"
        inventory.append(_sanitize({
            "path": relative_path,
            "sourceGroup": row.get("source_group"),
            "instanceId": row.get("instance_id"),
            "repo": row.get("repo"),
            "model": row.get("model"),
            "messages": row.get("messages"),
            "toolCalls": row.get("tool_calls"),
            "status": state,
        }))
    return {
        "inventoryCount": len(records),
        "structurallyAuditableCount": sum(bool(row.get("complete_for_parser_audit")) for row in records),
        "parsedCount": len(selected),
        "heldOutCompatibleCount": sum(row["status"] == "held_out" for row in inventory),
        "runs": selected,
        "inventory": inventory,
    }


def transfer_run_detail(run_id: str) -> dict[str, Any]:
    export = _export(run_id)
    source = next((row for row in _inventory() if row.get("source_sha256") == export.get("source_sha256")), None)
    if source is None:
        raise ValueError(f"Inventory has no source for {run_id}")

    raw = None
    raw_status = "unavailable"
    raw_path = Path(str(source["absolute_path"]))
    if raw_path.is_file():
        if hashlib.sha256(raw_path.read_bytes()).hexdigest() == export["source_sha256"]:
            raw = _object(raw_path)
            raw_status = "sha256_verified"
        else:
            raw_status = "sha256_mismatch"

    messages = raw.get("messages", []) if raw else []
    trial = _object(TRIAL_ANNOTATION) if run_id == "flask_4045_skill" and TRIAL_ANNOTATION.is_file() else None
    trial_by_event = {row["event_id"]: row for row in trial["annotations"] if "event_id" in row} if trial else {}
    events = []
    for event in export["events"]:
        assistant_index = event.get("assistant_message_index")
        result_index = event.get("result_message_index")
        assistant = messages[assistant_index] if isinstance(assistant_index, int) and assistant_index < len(messages) else {}
        result = messages[result_index] if isinstance(result_index, int) and result_index < len(messages) else {}
        choices = (((assistant.get("extra") or {}).get("response") or {}).get("choices") or [])
        thought = (choices[0].get("message") or {}).get("content") if choices else assistant.get("content")
        events.append(_sanitize({
            **event,
            "assistantText": thought or "",
            "observation": result.get("content") or "",
            "phaseTrial": trial_by_event.get(event["event_id"]),
        }))
    return {
        "id": run_id,
        "instanceId": source.get("instance_id"),
        "repo": source.get("repo"),
        "agent": source.get("agent"),
        "model": source.get("model"),
        "sourcePath": source.get("relative_path"),
        "sourceGroup": source.get("source_group"),
        "sourceSha256": export["source_sha256"],
        "rawStatus": raw_status,
        "messageCount": export["message_count"],
        "diagnostics": export["diagnostics"],
        "events": events,
        "phaseTrialStatus": trial.get("status") if trial else None,
        "phaseTrialReasoning": _sanitize([row for row in trial["annotations"] if row.get("record_type") == "assistant_reasoning"]) if trial else [],
    }
