"""Deterministic mini-swe-agent-1.1 tool-call parser; no evaluator inputs."""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

PARSER_VERSION = "0.1.0"
OPERATIONS = (
    "EXPLORE_REPOSITORY", "SEARCH_REPOSITORY", "READ_FILE", "MUTATE_FILE",
    "RUN_FORMAL_TEST", "INSPECT_WORKSPACE_CHANGES", "PACKAGE_OR_BUILD",
    "OTHER_OPERATION", "NO_REPOSITORY_OPERATION", "UNKNOWN",
)


def _split_shell(command: str) -> list[str]:
    """Split top-level shell operators while protecting quoted text and heredocs."""
    saved: list[str] = []
    pattern = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][\w]*)\1[^\n]*\n.*?^\s*\2\s*$", re.M | re.S)

    def protect(match: re.Match[str]) -> str:
        saved.append(match.group())
        return f"__CANONICAL_HEREDOC_{len(saved)-1}__"

    masked = pattern.sub(protect, command)
    parts: list[str] = []
    start = 0
    quote: str | None = None
    escaped = False
    i = 0
    while i < len(masked):
        char = masked[i]
        if escaped:
            escaped = False
        elif char == "\\" and quote != "'":
            escaped = True
        elif quote:
            if char == quote:
                quote = None
        elif char in "'\"":
            quote = char
        elif char in ";\n|&" and (char in ";\n" or (char == "|" and masked[i:i+2] != "||") or masked[i:i+2] in ("&&", "||")):
            part = masked[start:i].strip()
            if part:
                parts.append(part)
            step = 2 if masked[i:i+2] in ("&&", "||") else 1
            i += step
            start = i
            continue
        i += 1
    tail = masked[start:].strip()
    if tail:
        parts.append(tail)
    for index, value in enumerate(saved):
        parts = [part.replace(f"__CANONICAL_HEREDOC_{index}__", value) for part in parts]
    return parts


def _operation(part: str) -> tuple[str, str, list[str], list[str]]:
    """Return operation, rule, observed path hints, and caveats."""
    s = part.strip()
    paths = re.findall(r"(?<![\w./-])(?:/testbed/|src/|testing/|tests/|/tmp/)[\w./-]+", s)
    caveats: list[str] = []
    if re.match(r"^cd\b", s):
        return "NO_REPOSITORY_OPERATION", "shell.change_directory", paths, caveats
    if re.match(r"^(?:pwd|ls|find)\b", s):
        return "EXPLORE_REPOSITORY", "shell.navigation", paths, caveats
    if re.match(r"^(?:grep|rg|ag|git grep)\b", s):
        return "SEARCH_REPOSITORY", "shell.search", paths, caveats
    if re.match(r"^(?:head|tail|sort|true)\b|^sed\s+['\"]?s[^\s]", s):
        return "NO_REPOSITORY_OPERATION", "shell.output_filter", paths, caveats
    if re.match(r"^(?:cat|sed\s+-n|nl)\b", s) and not re.search(r"(?<!<)>(?!>)|\bsed\s+-i", s):
        return "READ_FILE", "shell.read", paths, caveats
    if re.match(r"^git\s+(?:diff|status|show|log|ls-files)\b", s):
        if re.search(r">\s*\S+", s):
            caveats.append("output_redirect_creates_artifact; not a source edit")
        return "INSPECT_WORKSPACE_CHANGES", "git.inspect", paths, caveats
    if re.search(r"\b(?:pytest|py\.test|tox|unittest)\b", s) and re.match(r"^(?:python(?:\d+(?:\.\d+)?)?\s+-m\s+|pytest\b|py\.test\b|tox\b)", s) and not re.search(r"(?:--version|--help|\s-h\b)", s):
        return "RUN_FORMAL_TEST", "test.framework_invocation", paths, caveats
    if re.match(r"^(?:python(?:\d+(?:\.\d+)?)?|uv\s+run\s+python)\s+-\b|^(?:python(?:\d+(?:\.\d+)?)?|uv\s+run\s+python)\s+-\s*<<", s, re.S):
        if re.search(r"\bos\.walk\s*\(|\bglob\.glob\s*\(", s):
            return "EXPLORE_REPOSITORY", "python.repository_walk", paths, caveats
        if re.search(r"\.write_(?:text|bytes)\s*\(|\bopen\s*\([^\n]*?,\s*['\"][wax]|\.unlink\s*\(|\.replace\s*\(", s):
            caveats.append("mutation inferred from script text; filesystem effect unverified")
            if re.search(r"\b(?:pytest|unittest)\b", s):
                caveats.append("script also mentions test; execution not proven by syntax alone")
            return "MUTATE_FILE", "python.script_write", paths, caveats
        if re.search(r"subprocess\.(?:run|call|check_call|check_output).*?(?:pytest|unittest)", s, re.S):
            caveats.append("formal test invoked inside Python script")
            return "RUN_FORMAL_TEST", "python.subprocess_test", paths, caveats
        return "OTHER_OPERATION", "python.inline_unknown", paths, ["inline script purpose not inferred"]
    if re.match(r"^(?:cat|echo|printf|tee)\b", s) and re.search(r">\s*\S+", s):
        caveats.append("write destination may be temporary or an artifact")
        return "MUTATE_FILE", "shell.redirect_write", paths, caveats
    if re.match(r"^(?:sed\s+-i|touch\b|rm\b|mv\b|cp\b|git\s+apply\b)", s):
        return "MUTATE_FILE", "shell.file_mutation", paths, caveats
    if re.match(r"^(?:pip|uv|npm|make)\b", s):
        return "PACKAGE_OR_BUILD", "shell.package_build", paths, caveats
    if re.match(r"^echo\b", s):
        return "NO_REPOSITORY_OPERATION", "shell.echo", paths, caveats
    if re.match(r"^python(?:\d+(?:\.\d+)?)?\b", s):
        return "OTHER_OPERATION", "python.execution_unknown", paths, ["Python execution not necessarily a formal test"]
    return "UNKNOWN", "shell.unmatched", paths, ["no matching deterministic rule"]


def _result_text(message: dict[str, Any]) -> str:
    extra = message.get("extra") or {}
    value = extra.get("raw_output")
    if isinstance(value, str):
        return value
    content = message.get("content") or ""
    match = re.search(r"<output>(.*?)</output>", str(content), re.S)
    return match.group(1) if match else str(content)


def _test_result(output: str, returncode: int | None) -> tuple[str, list[str]]:
    evidence = []
    if re.search(r"\b\d+\s+skipped\b", output, re.I):
        evidence.append("summary.skipped")
        if not re.search(r"\b\d+\s+(?:passed|failed|error)\b", output, re.I):
            return "skipped", evidence
    if re.search(r"\b\d+\s+(?:failed|error|errors)\b", output, re.I):
        return "failed", evidence + ["summary.failed"]
    if re.search(r"\b\d+\s+passed\b", output, re.I):
        return "passed", evidence + ["summary.passed"]
    if returncode is not None:
        evidence.append("returncode.observed")
    return "unknown", evidence


def parse_trajectory(raw: dict[str, Any], *, arm: str, source_sha256: str | None = None) -> dict[str, Any]:
    if raw.get("trajectory_format") != "mini-swe-agent-1.1":
        raise ValueError("expected trajectory_format mini-swe-agent-1.1")
    messages = raw.get("messages")
    if not isinstance(messages, list):
        raise ValueError("messages must be a list")
    observations: dict[str, list[tuple[int, dict[str, Any]]]] = defaultdict(list)
    call_ids = Counter(str(call.get("id")) for message in messages if message.get("role") == "assistant"
                       for call in (message.get("tool_calls") or []) if call.get("id"))
    for index, message in enumerate(messages):
        if message.get("role") == "tool" and message.get("tool_call_id"):
            observations[str(message["tool_call_id"])].append((index, message))
    used_results: set[int] = set()
    events: list[dict[str, Any]] = []
    for message_index, message in enumerate(messages):
        if message.get("role") != "assistant":
            continue
        for call_index, call in enumerate(message.get("tool_calls") or []):
            call_id = str(call.get("id") or "")
            matches = observations.get(call_id, []) if call_id else []
            available = [(i, m) for i, m in matches if i not in used_results]
            if call_id and (call_ids[call_id] > 1 or len(matches) > 1):
                pairing = "ambiguous"
            elif len(available) == 1:
                pairing = "paired"
                used_results.add(available[0][0])
            else:
                pairing = "missing"
            result_index, result = available[0] if pairing == "paired" else (None, None)
            arguments = (call.get("function") or {}).get("arguments")
            try:
                decoded = json.loads(arguments) if isinstance(arguments, str) else arguments
                command = decoded.get("command") if isinstance(decoded, dict) else None
            except (json.JSONDecodeError, TypeError):
                command = None
            parts = _split_shell(command) if isinstance(command, str) else []
            operations = []
            paths: list[str] = []
            caveats: list[str] = []
            rules = []
            for part in parts:
                operation, rule, found_paths, notes = _operation(part)
                operations.append(operation)
                rules.append(rule)
                paths.extend(found_paths)
                caveats.extend(notes)
            for part_index, part in enumerate(parts):
                if operations[part_index] == "MUTATE_FILE" and re.search(r"subprocess\.(?:run|call|check_call|check_output).*?(?:pytest|unittest)", part, re.S):
                    write_match = re.search(r"\.write_(?:text|bytes)\s*\(|\bopen\s*\(|\.unlink\s*\(|\.replace\s*\(", part)
                    insert_at = part_index if write_match and part.find("subprocess.") < write_match.start() else part_index + 1
                    operations.insert(insert_at, "RUN_FORMAL_TEST")
                    rules.insert(insert_at, "python.subprocess_test")
                    caveats.append("formal test invocation inferred from Python script text")
                    break
            primary = next((op for op in operations if op not in ("NO_REPOSITORY_OPERATION", "OTHER_OPERATION", "UNKNOWN")),
                           next((op for op in operations if op != "NO_REPOSITORY_OPERATION"),
                                operations[0] if operations else "UNKNOWN"))
            extra = (result or {}).get("extra") or {}
            returncode = extra.get("returncode") if isinstance(extra.get("returncode"), int) else None
            output = _result_text(result) if result else ""
            test_result, test_rules = _test_result(output, returncode) if "RUN_FORMAL_TEST" in operations else ("not_applicable", [])
            execution_status = "invalid_arguments" if not isinstance(command, str) else (
                "observed" if pairing == "paired" else "observation_" + pairing)
            events.append({
                "event_id": f"{arm}:{message_index}:{call_index}",
                "event_kind": "tool_call", "assistant_message_index": message_index,
                "call_index": call_index, "tool_call_id": call_id or None,
                "result_message_index": result_index, "pairing_status": pairing,
                "execution_status": execution_status,
                "tool_name": (call.get("function") or {}).get("name"),
                "command": command, "command_parts": parts,
                "compound_command": sum(op != "NO_REPOSITORY_OPERATION" for op in operations) > 1,
                "primary_operation": primary,
                "contained_operations_ordered": operations,
                "matched_rule_ids": (rules or ["arguments.invalid_or_missing"]) + test_rules,
                "evidence": {"observed_paths": list(dict.fromkeys(paths)), "returncode": returncode,
                             "output_sha256": hashlib.sha256(output.encode("utf-8")).hexdigest() if result else None,
                             "test_result": test_result, "caveats": list(dict.fromkeys(caveats))},
            })
    for index, message in enumerate(messages):
        if message.get("role") == "exit":
            events.append({"event_id": f"{arm}:{index}:terminal", "event_kind": "terminal",
                           "assistant_message_index": None, "call_index": None,
                           "result_message_index": index, "primary_operation": "SUBMISSION",
                           "matched_rule_ids": ["trajectory.exit_role"],
                           "evidence": {"exit_status": (raw.get("info") or {}).get("exit_status")}})
    tool_events = [e for e in events if e["event_kind"] == "tool_call"]
    result_indices = [e["result_message_index"] for e in tool_events if e["result_message_index"] is not None]
    return {
        "schema_version": PARSER_VERSION, "arm": arm, "trajectory_format": raw["trajectory_format"],
        "source_sha256": source_sha256, "message_count": len(messages), "events": events,
        "diagnostics": {"tool_call_count": len(tool_events), "paired": sum(e["pairing_status"] == "paired" for e in tool_events),
                        "missing": sum(e["pairing_status"] == "missing" for e in tool_events),
                        "ambiguous": sum(e["pairing_status"] == "ambiguous" for e in tool_events),
                        "unknown": sum(e["primary_operation"] == "UNKNOWN" for e in tool_events),
                        "unknown_components": sum(op == "UNKNOWN" for e in tool_events for op in e["contained_operations_ordered"]),
                        "compound": sum(e["compound_command"] for e in tool_events),
                        "duplicate_event_ids": len(tool_events) - len({e["event_id"] for e in tool_events}),
                        "reused_observations": len(result_indices) - len(set(result_indices)),
                        "unpaired_observation_indices": [i for i, m in enumerate(messages) if m.get("role") == "tool" and i not in used_results],
                        "operations": dict(Counter(e["primary_operation"] for e in tool_events))},
    }


def parse_file(path: Path, *, arm: str) -> dict[str, Any]:
    data = path.read_bytes()
    return parse_trajectory(json.loads(data), arm=arm, source_sha256=hashlib.sha256(data).hexdigest())
