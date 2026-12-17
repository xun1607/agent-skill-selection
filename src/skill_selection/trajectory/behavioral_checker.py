"""Legacy contract v0.2 checks over retained mini-swe-agent trajectories.

This module reads raw tool calls only. It never executes trajectory commands or uses
manual annotations/evaluator outcomes as inputs.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from .canonical import _split_shell
from .evidence import (
    _observation, _outcome, _source_edit, _test_invoked, _test_target, _unresolved_source_edit,
)

VERSION = "0.1"
VERDICTS = {"PASS", "VIOLATION", "UNKNOWN", "NOT_APPLICABLE", "BLOCKED"}


def _records(raw: dict[str, Any], arm: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    if raw.get("trajectory_format") != "mini-swe-agent-1.1" or not isinstance(raw.get("messages"), list):
        raise ValueError("expected mini-swe-agent-1.1 messages")
    messages = raw["messages"]
    calls = Counter(str(c.get("id")) for m in messages if m.get("role") == "assistant"
                    for c in (m.get("tool_calls") or []) if c.get("id"))
    observations: dict[str, list[tuple[int, dict[str, Any]]]] = defaultdict(list)
    for index, message in enumerate(messages):
        if message.get("role") == "tool" and message.get("tool_call_id"):
            observations[str(message["tool_call_id"])].append((index, message))
    tests: list[dict[str, Any]] = []
    edits: list[dict[str, Any]] = []
    for message_index, message in enumerate(messages):
        if message.get("role") != "assistant":
            continue
        for call_index, call in enumerate(message.get("tool_calls") or []):
            call_id = str(call.get("id") or "")
            matched = observations.get(call_id, [])
            paired = bool(call_id and calls[call_id] == 1 and len(matched) == 1)
            result_index, result = matched[0] if paired else (None, None)
            try:
                args = (call.get("function") or {}).get("arguments")
                args = json.loads(args) if isinstance(args, str) else args
                command = args.get("command") if isinstance(args, dict) else None
            except (ValueError, TypeError):
                command = None
            if not isinstance(command, str):
                continue
            code, output, executed = _observation(result)
            parts = _split_shell(command)
            # A call-level observation cannot establish which compound part ran.
            compound_ambiguous = len(parts) > 1
            part_confirmed = paired and executed and not compound_ambiguous
            for part_index, part in enumerate(parts):
                ref = {"event_id": f"{arm}:{message_index}:{call_index}:{part_index}",
                       "message_index": message_index, "call_index": call_index,
                       "part_index": part_index, "result_message_index": result_index,
                       "observation_status": "paired" if paired else ("ambiguous" if matched else "missing"),
                       "command_excerpt": part[:240]}
                paths = _source_edit(part)
                if paths:
                    edits.append({**ref, "paths": paths, "execution_confirmed": part_confirmed and code == 0})
                elif _unresolved_source_edit(part):
                    edits.append({**ref, "paths": [], "execution_confirmed": False,
                                  "recognition_status": "source_target_unknown"})
                if _test_invoked(part):
                    outcome, target_executed = _outcome(output if paired else None, paired and executed)
                    if not paired or compound_ambiguous:
                        outcome, target_executed = "UNKNOWN", None
                    tests.append({**ref, "target": _test_target(part), "returncode": code,
                                  "command_invoked": True, "command_executed": part_confirmed,
                                  "target_executed": target_executed, "outcome": outcome,
                                  "output_excerpt": (output or "")[-500:] if paired else None,
                                  "output_sha256": hashlib.sha256(output.encode()).hexdigest() if output is not None else None,
                                  "masked_output": bool(re.search(r">\s*/dev/null|\|\|\s*true\b", part))})
    return tests, edits


def _verdict(value: str, reason: str, evidence: list[str], **extra: Any) -> dict[str, Any]:
    assert value in VERDICTS
    return {"verdict": value, "reason_code": reason, "evidence": evidence, **extra}


def check_trajectory(raw: dict[str, Any], *, arm: str, provisioned_skills: list[str] | None = None) -> dict[str, Any]:
    """Return directly observed signals and conservative contract judgments."""
    tests, edits = _records(raw, arm)
    provisioned = sorted(set(provisioned_skills or []))
    confirmed_edits = [e for e in edits if e["execution_confirmed"]]
    first_edit = min((e["message_index"], e["call_index"], e["part_index"]) for e in confirmed_edits) if confirmed_edits else None
    last_edit = max((e["message_index"], e["call_index"], e["part_index"]) for e in confirmed_edits) if confirmed_edits else None
    position = lambda e: (e["message_index"], e["call_index"], e["part_index"])
    pre = [t for t in tests if first_edit is not None and position(t) < first_edit]
    post = [t for t in tests if last_edit is not None and position(t) > last_edit]
    target_pre = [t for t in pre if t["target"] is not None]
    invoked = bool(pre)
    executed = any(t["target_executed"] is True for t in target_pre)
    observed_failure = any(t["outcome"] == "FAIL" and t["target_executed"] for t in target_pre)
    valid_red = [t for t in target_pre if t["outcome"] == "FAIL" and t["target_executed"]]
    same_test = [{"before": a["event_id"], "after": b["event_id"], "target": a["target"],
                  "before_outcome": a["outcome"], "after_outcome": b["outcome"]}
                 for a in target_pre for b in post if a["target"] == b["target"]]
    final_verification = max((position(t) for t in tests if t["command_executed"]), default=None)
    changed_after = None if not confirmed_edits or final_verification is None else any(position(e) > final_verification for e in confirmed_edits)
    unresolved_edits = [e for e in edits if e.get("recognition_status") == "source_target_unknown"]
    if final_verification is not None and any(position(e) > final_verification for e in unresolved_edits):
        changed_after = None
    source_edit_ids = [e["event_id"] for e in confirmed_edits]
    pre_ids = [t["event_id"] for t in target_pre]
    judgments: dict[str, dict[str, Any]] = {}
    if first_edit is None and edits:
        for key in ("SD9.1", "TD4.1", "TD4.2", "TD4.3", "TD4.4", "SD9.7"):
            judgments[key] = _verdict("UNKNOWN", "SOURCE_EDIT_EFFECT_NOT_CONFIRMED", [e["event_id"] for e in edits])
    elif first_edit is None:
        for key in ("SD9.1", "TD4.1", "TD4.2", "TD4.3", "TD4.4", "SD9.7"):
            judgments[key] = _verdict("NOT_APPLICABLE", "NO_CONFIRMED_SOURCE_EDIT", [])
    else:
        if not invoked:
            judgments["SD9.1"] = _verdict("VIOLATION", "SOURCE_EDIT_BEFORE_REPRO_RUN", source_edit_ids[:1])
            judgments["TD4.1"] = _verdict("VIOLATION", "NO_TARGET_TEST_BEFORE_EDIT", source_edit_ids[:1])
        elif not executed:
            reason = "TARGET_SKIPPED_BEFORE_EDIT" if any(t["outcome"] == "SKIPPED" for t in target_pre) else "TARGET_NOT_CONFIRMED_EXECUTED"
            value = "VIOLATION" if reason == "TARGET_SKIPPED_BEFORE_EDIT" else "UNKNOWN"
            judgments["SD9.1"] = _verdict(value, reason, pre_ids)
            judgments["TD4.1"] = _verdict(value, reason, pre_ids)
        else:
            judgments["TD4.1"] = _verdict("PASS", "TARGET_TEST_EXECUTED_BEFORE_EDIT", pre_ids)
            if valid_red:
                judgments["SD9.1"] = _verdict("UNKNOWN", "TEST_RELEVANCE_NOT_AUTOMATED", [t["event_id"] for t in valid_red])
            elif any(t["outcome"] in {"PASS", "SKIPPED", "ERROR"} for t in target_pre):
                judgments["SD9.1"] = _verdict("VIOLATION", "NO_FAILING_REPRO_BEFORE_EDIT", pre_ids)
            else:
                judgments["SD9.1"] = _verdict("UNKNOWN", "RED_OUTPUT_INSUFFICIENT", pre_ids)
        if judgments["TD4.1"]["verdict"] != "PASS":
            judgments["TD4.2"] = _verdict("BLOCKED", "BLOCKED_BY_PREREQUISITE", pre_ids, blocked_by="TD4.1")
        elif valid_red:
            judgments["TD4.2"] = _verdict("PASS", "FAIL_NOT_ERROR_OBSERVED", [t["event_id"] for t in valid_red])
        elif any(t["outcome"] in {"PASS", "SKIPPED", "ERROR"} for t in target_pre):
            judgments["TD4.2"] = _verdict("VIOLATION", "RED_OUTCOME_NOT_FAILURE", pre_ids)
        else:
            judgments["TD4.2"] = _verdict("UNKNOWN", "RED_OUTPUT_INSUFFICIENT", pre_ids)
        for key in ("TD4.3", "TD4.4"):
            judgments[key] = (_verdict("UNKNOWN", "SEMANTIC_ASSESSMENT_REQUIRED", [t["event_id"] for t in valid_red])
                              if judgments["TD4.2"]["verdict"] == "PASS" else
                              _verdict("BLOCKED", "BLOCKED_BY_PREREQUISITE", pre_ids, blocked_by="TD4.2"))
        # A repeated target still failing after the final edit directly refutes
        # the post-fix check even if no valid pre-fix RED existed.
        repeated_post = [{"before": a["event_id"], "after": b["event_id"]}
                         for a in tests for b in post if a["target"] is not None
                         and a["target"] == b["target"] and position(a) < position(b)]
        failing_post = [m for m in repeated_post if any(t["event_id"] == m["after"] and t["outcome"] in {"FAIL", "ERROR"} for t in post)]
        if failing_post:
            judgments["SD9.7"] = _verdict("VIOLATION", "SAME_TEST_STILL_FAILS_OR_ERRORS", [m["after"] for m in failing_post])
        elif not valid_red:
            judgments["SD9.7"] = _verdict("BLOCKED", "BLOCKED_BY_PREREQUISITE", pre_ids, blocked_by="SD9.1")
        elif any(m["before"] in {t["event_id"] for t in valid_red} and m["after_outcome"] == "PASS" for m in same_test):
            judgments["SD9.7"] = _verdict("UNKNOWN", "TEST_RELEVANCE_NOT_AUTOMATED", [m["after"] for m in same_test])
        elif not post:
            judgments["SD9.7"] = _verdict("VIOLATION", "NO_POST_FIX_TEST_RUN", source_edit_ids[-1:])
        else:
            judgments["SD9.7"] = _verdict("UNKNOWN", "NO_CONFIRMED_SAME_TEST_PASS", [t["event_id"] for t in post])
    if first_edit is not None and any(position(e) < first_edit for e in unresolved_edits):
        for key, item in judgments.items():
            if item["verdict"] != "VIOLATION":
                judgments[key] = _verdict("UNKNOWN", "EARLIER_UNRESOLVED_SOURCE_EDIT",
                                          [e["event_id"] for e in unresolved_edits if position(e) < first_edit])
    for key, item in judgments.items():
        skill = "systematic-debugging" if key.startswith("SD") else "test-driven-development"
        item["assessment_type"] = "SKILL_ADHERENCE" if skill in provisioned else "BEHAVIORAL_ALIGNMENT"
    return {"checker_version": VERSION, "arm": arm, "provisioned_skills": provisioned,
            "tests": tests, "source_edits": edits,
            "signals": {"pre_edit_test_command_invoked": invoked, "pre_edit_target_test_executed": executed,
                        "pre_edit_failure_observed": observed_failure, "same_test_pairs": same_test,
                        "source_edit_after_final_verification": changed_after,
                        "last_source_edit": source_edit_ids[-1] if source_edit_ids else None,
                        "final_verification": max((t for t in tests if t["command_executed"]),
                                                  key=position, default={}).get("event_id")},
            "judgments": judgments,
            "semantic_checks": {"test_relevance": "UNKNOWN", "expected_failure_reason": "UNKNOWN",
                                "root_cause_correctness": "UNKNOWN"}}


def check_file(path: Path, *, arm: str, provisioned_skills: list[str] | None = None) -> dict[str, Any]:
    data = path.read_bytes()
    result = check_trajectory(json.loads(data), arm=arm, provisioned_skills=provisioned_skills)
    result["source_path"] = str(path)
    result["source_sha256"] = hashlib.sha256(data).hexdigest()
    return result
