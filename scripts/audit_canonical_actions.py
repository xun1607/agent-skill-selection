"""Audit one or more canonical-action exports against their raw trajectories."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


def cell(value: object) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ⏎ ").replace("\r", "")


def check(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def audit_run(run_id: str, raw_path: Path, actions_path: Path) -> tuple[list[str], dict[str, Any]]:
    raw_bytes = raw_path.read_bytes()
    raw = json.loads(raw_bytes)
    parsed = json.loads(actions_path.read_text(encoding="utf-8"))
    prefix = f"{run_id}: "
    check(parsed.get("arm") == run_id, prefix + "export run ID does not match --run ID")
    check(parsed.get("source_sha256") == hashlib.sha256(raw_bytes).hexdigest(), prefix + "raw trajectory SHA-256 mismatch")
    messages = raw.get("messages")
    check(isinstance(messages, list), prefix + "raw messages must be a list")
    calls = [(i, k) for i, message in enumerate(messages)
             for k, _ in enumerate(message.get("tool_calls") or [])]
    events = [event for event in parsed["events"] if event["event_kind"] == "tool_call"]
    count = len(calls)
    check(len(events) == count, prefix + f"{count} raw calls but {len(events)} canonical events")
    check(len({event["event_id"] for event in events}) == count, prefix + "duplicate event IDs")
    check({(e["assistant_message_index"], e["call_index"]) for e in events} == set(calls),
          prefix + "missing or duplicate raw call coordinates")
    check(all(e["event_id"] == f"{run_id}:{e['assistant_message_index']}:{e['call_index']}" for e in events),
          prefix + "event ID does not match run ID or raw call position")
    paired_indices: list[int] = []
    for event in events:
        result_index = event["result_message_index"]
        if result_index is None:
            check(event["pairing_status"] in {"missing", "ambiguous"}, prefix + "unpaired call has invalid pairing status")
            continue
        check(isinstance(result_index, int) and 0 <= result_index < len(messages), prefix + "result index out of range")
        observation = messages[result_index]
        check(observation.get("role") == "tool" and observation.get("tool_call_id") == event["tool_call_id"],
              prefix + f"tool call/result ID mismatch at message[{result_index}]")
        paired_indices.append(result_index)
    check(len(set(paired_indices)) == len(paired_indices), prefix + "one observation was paired more than once")
    diagnostics = parsed["diagnostics"]
    check(diagnostics["tool_call_count"] == count and diagnostics["paired"] == len(paired_indices),
          prefix + "export diagnostics disagree with raw count or pairings")

    lines = [f"## {run_id} — {count} tool calls", "",
             f"Raw: `{raw_path}` · Canonical: `{actions_path}`", "",
             f"Diagnostics: `{json.dumps(diagnostics, ensure_ascii=False, sort_keys=True)}`", "",
             "| Event | Call → result | Operation(s) | Test result | Rule IDs | Command excerpt | Review note |",
             "| --- | --- | --- | --- | --- | --- | --- |"]
    for event in events:
        evidence = event["evidence"]
        excerpt = " ".join((event.get("command") or "").split())[:105]
        note = "; ".join(evidence["caveats"]) or "—"
        if event["pairing_status"] != "paired":
            note = f"{event['pairing_status']}; " + note
        result_index = event["result_message_index"]
        result_label = f"m[{result_index}]" if result_index is not None else "—"
        lines.append("| " + " | ".join(map(cell, [event["event_id"],
            f"m[{event['assistant_message_index']}]#{event['call_index']} → {result_label}",
            " → ".join(event["contained_operations_ordered"]), evidence["test_result"],
            ", ".join(event["matched_rule_ids"]), excerpt, note])) + " |")
    terminal = [event for event in parsed["events"] if event["event_kind"] == "terminal"]
    terminal_text = ", ".join(f"{e['event_id']} → m[{e['result_message_index']}]" for e in terminal) or "none"
    lines += ["", f"Terminal: {terminal_text}.", ""]
    return lines, diagnostics


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", nargs=3, action="append", required=True,
                        metavar=("RUN_ID", "RAW_TRAJECTORY", "CANONICAL_JSON"),
                        help="Repeat for every run to include; RUN_ID must match parser --arm/--run-id")
    parser.add_argument("--output", type=Path, required=True, help="Markdown audit output path")
    parser.add_argument("--title", default="Canonical action audit")
    args = parser.parse_args()
    run_ids = [row[0] for row in args.run]
    check(len(run_ids) == len(set(run_ids)), "duplicate --run IDs")
    input_paths = {Path(path).resolve() for _, raw, actions in args.run for path in (raw, actions)}
    check(args.output.resolve() not in input_paths, "--output must not overwrite a raw trajectory or canonical export")
    lines = [f"# {args.title}", "", "Generated from raw trajectories and canonical exports. Message indices start at zero.", ""]
    for run_id, raw, actions in args.run:
        section, _ = audit_run(run_id, Path(raw), Path(actions))
        lines.extend(section)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("\n".join(lines), encoding="utf-8")
    print(args.output)


if __name__ == "__main__":
    main()
