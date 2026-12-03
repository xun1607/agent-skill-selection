import json
from pathlib import Path

from skill_selection.trajectory.canonical import _split_shell, parse_file, parse_trajectory


def call(call_id, command):
    return {"id": call_id, "function": {"name": "BASH", "arguments": json.dumps({"command": command})}}


def result(call_id, output="", returncode=0):
    return {"role": "tool", "tool_call_id": call_id, "extra": {"raw_output": output, "returncode": returncode}}


def parse(messages):
    return parse_trajectory({"trajectory_format": "mini-swe-agent-1.1", "messages": messages}, arm="test")


def test_multiple_calls_pair_by_id_even_when_results_reversed():
    rows = parse([{"role": "assistant", "tool_calls": [call("a", "sed -n '1,4p' src/a.py"), call("b", "pytest -q")]},
                  result("b", "1 passed", 0), result("a", "source", 0)])
    events = rows["events"]
    assert [e["event_id"] for e in events] == ["test:0:0", "test:0:1"]
    assert [e["result_message_index"] for e in events] == [2, 1]
    assert rows["diagnostics"]["reused_observations"] == 0


def test_compound_preserves_one_event_and_ordered_operations():
    command = "cd /testbed && rg 'skip|tearDown' src/_pytest/unittest.py | head -20 && python -m pytest -q"
    rows = parse([{"role": "assistant", "tool_calls": [call("a", command)]}, result("a", "1 passed")])
    event = rows["events"][0]
    assert event["compound_command"]
    assert event["contained_operations_ordered"] == ["NO_REPOSITORY_OPERATION", "SEARCH_REPOSITORY", "NO_REPOSITORY_OPERATION", "RUN_FORMAL_TEST"]
    assert rows["diagnostics"]["tool_call_count"] == 1


def test_heredoc_body_not_split_on_shell_operators():
    parts = _split_shell("cd /testbed && python - <<'PY'\nprint('a && b | c')\nPY\n")
    assert len(parts) == 2
    assert "a && b | c" in parts[1]


def test_missing_and_ambiguous_observation_are_explicit():
    rows = parse([{"role": "assistant", "tool_calls": [call("a", "pwd"), call("b", "pwd")]},
                  result("b"), result("b")])
    assert [e["pairing_status"] for e in rows["events"]] == ["missing", "ambiguous"]
    assert rows["diagnostics"]["unpaired_observation_indices"] == [1, 2]


def test_skipped_is_not_passing_reproduction():
    rows = parse([{"role": "assistant", "tool_calls": [call("a", "python -m pytest -q repro.py")]},
                  result("a", "1 skipped in 0.01s", 0)])
    assert rows["events"][0]["evidence"]["test_result"] == "skipped"


def test_script_write_and_subprocess_test_are_both_kept():
    command = "python - <<'PY'\nfrom pathlib import Path\nimport subprocess\nPath('repro.py').write_text('x')\nsubprocess.run(['pytest', '-q', 'repro.py'])\nPY"
    rows = parse([{"role": "assistant", "tool_calls": [call("a", command)]}, result("a", "1 skipped in 0.01s")])
    event = rows["events"][0]
    assert event["contained_operations_ordered"] == ["MUTATE_FILE", "RUN_FORMAL_TEST"]
    assert event["evidence"]["test_result"] == "skipped"


def test_duplicate_call_id_is_ambiguous_instead_of_reusing_result():
    rows = parse([{"role": "assistant", "tool_calls": [call("a", "pwd"), call("a", "ls")]}, result("a")])
    assert [e["pairing_status"] for e in rows["events"]] == ["ambiguous", "ambiguous"]
    assert rows["diagnostics"]["reused_observations"] == 0


def test_malformed_arguments_remain_unknown_with_provenance():
    bad = {"id": "a", "function": {"name": "BASH", "arguments": "{broken"}}
    rows = parse([{"role": "assistant", "tool_calls": [bad]}, result("a")])
    event = rows["events"][0]
    assert event["primary_operation"] == "UNKNOWN"
    assert event["execution_status"] == "invalid_arguments"
    assert event["matched_rule_ids"] == ["arguments.invalid_or_missing"]


def test_exit_is_separate_terminal_event():
    rows = parse([{"role": "exit", "content": "done"}])
    assert rows["diagnostics"]["tool_call_count"] == 0
    assert rows["events"][0]["primary_operation"] == "SUBMISSION"


def test_retained_pilot_call_coverage_and_skipped_evidence():
    root = Path(__file__).resolve().parents[2] / "artifacts/pilot/pair_001_retry1"
    for arm, expected in (("control", 16), ("treatment", 22)):
        rows = parse_file(root / f"{arm}.traj.json", arm=arm)
        diagnostic = rows["diagnostics"]
        assert diagnostic["tool_call_count"] == diagnostic["paired"] == expected
        assert diagnostic["missing"] == diagnostic["ambiguous"] == 0
        assert diagnostic["duplicate_event_ids"] == diagnostic["reused_observations"] == 0
        assert diagnostic["unpaired_observation_indices"] == []
    treatment = parse_file(root / "treatment.traj.json", arm="treatment")
    by_id = {event["event_id"]: event for event in treatment["events"]}
    assert by_id["treatment:22:0"]["evidence"]["test_result"] == "skipped"
    assert by_id["treatment:28:0"]["evidence"]["test_result"] == "skipped"
    assert by_id["treatment:26:0"]["evidence"]["test_result"] == "passed"
