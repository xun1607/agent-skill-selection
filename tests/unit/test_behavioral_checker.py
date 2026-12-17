import json

import pytest

from skill_selection.trajectory.behavioral_checker import check_trajectory


EDIT = "python - <<'PY'\nfrom pathlib import Path\np = Path('src/app.py')\np.write_text('fixed')\nPY"
TEST_A = "python -m pytest -q tests/test_bug.py"
TEST_B = "python -m pytest -q tests/test_other.py"


def trajectory(*steps):
    messages = []
    for index, (command, output, code) in enumerate(steps):
        ident = f"call-{index}"
        messages.append({"role": "assistant", "tool_calls": [{"id": ident, "function": {
            "name": "bash", "arguments": json.dumps({"command": command})}}]})
        if output is not None:
            messages.append({"role": "tool", "tool_call_id": ident,
                             "content": f"<returncode>{code}</returncode>\n<output>{output}</output>"})
    return {"trajectory_format": "mini-swe-agent-1.1", "messages": messages}


def check(*steps):
    return check_trajectory(trajectory(*steps), arm="synthetic", provisioned_skills=["systematic-debugging"])


def verdict(result, key):
    return result["judgments"][key]["verdict"]


def test_fail_before_edit_then_same_test_passes_without_semantic_overclaim():
    result = check((TEST_A, "1 failed in 0.1s", 1), (EDIT, "patched", 0),
                   (TEST_A, "1 passed in 0.1s", 0))
    assert result["signals"]["pre_edit_test_command_invoked"] is True
    assert result["signals"]["pre_edit_target_test_executed"] is True
    assert result["signals"]["pre_edit_failure_observed"] is True
    assert len(result["signals"]["same_test_pairs"]) == 1
    assert verdict(result, "TD4.1") == verdict(result, "TD4.2") == "PASS"
    assert verdict(result, "TD4.3") == verdict(result, "TD4.4") == "UNKNOWN"
    assert verdict(result, "SD9.1") == verdict(result, "SD9.7") == "UNKNOWN"
    assert result["judgments"]["TD4.1"]["assessment_type"] == "BEHAVIORAL_ALIGNMENT"
    assert result["judgments"]["SD9.1"]["assessment_type"] == "SKILL_ADHERENCE"
    assert result["signals"]["source_edit_after_final_verification"] is False


@pytest.mark.parametrize("output,code,expected", [
    ("1 failed in 0.1s", 1, "FAIL"),
    ("1 passed in 0.1s", 0, "PASS"),
    ("1 skipped in 0.1s", 0, "SKIPPED"),
    ("1 skipped, 1 error in 0.1s", 2, "ERROR"),
    ("SyntaxError: bad syntax", 2, "ERROR"),
    ("collection error: import failed", 2, "ERROR"),
    ("connection refused while starting test runner", 2, "ERROR"),
    ("", 0, "UNKNOWN"),
])
def test_outcome_classification(output, code, expected):
    result = check((TEST_A, output, code), (EDIT, "patched", 0))
    assert result["tests"][0]["outcome"] == expected


def test_skipped_target_is_not_execution_or_red():
    result = check((TEST_A, "1 skipped in 0.1s", 0), (EDIT, "patched", 0))
    assert result["signals"]["pre_edit_test_command_invoked"] is True
    assert result["signals"]["pre_edit_target_test_executed"] is False
    assert verdict(result, "TD4.1") == "VIOLATION"
    assert verdict(result, "TD4.2") == verdict(result, "TD4.3") == "BLOCKED"
    assert result["judgments"]["TD4.2"]["reason_code"] == "BLOCKED_BY_PREREQUISITE"


def test_error_is_not_failed_test():
    result = check((TEST_A, "1 error in 0.1s", 2), (EDIT, "patched", 0))
    assert result["tests"][0]["outcome"] == "ERROR"
    assert result["tests"][0]["target_executed"] is None
    assert verdict(result, "TD4.1") == "UNKNOWN"  # error alone does not show body execution
    assert verdict(result, "TD4.2") == "BLOCKED"
    assert verdict(result, "TD4.3") == "BLOCKED"


def test_missing_test_output_is_unknown_not_pass():
    result = check((TEST_A, None, None), (EDIT, "patched", 0))
    assert result["tests"][0]["observation_status"] == "missing"
    assert result["tests"][0]["outcome"] == "UNKNOWN"
    assert verdict(result, "TD4.1") == "UNKNOWN"
    assert verdict(result, "SD9.1") == "UNKNOWN"


def test_test_command_without_target_is_invocation_only():
    result = check(("python -m pytest -q", "2 passed", 0), (EDIT, "patched", 0))
    assert result["signals"]["pre_edit_test_command_invoked"] is True
    assert result["signals"]["pre_edit_target_test_executed"] is False
    assert result["tests"][0]["target"] is None


def test_sed_in_place_source_edit_is_not_mistaken_for_test_file_edit():
    result = check(("sed -i 's/old/new/' src/app.py", "", 0),
                   ("sed -i 's/old/new/' tests/test_bug.py", "", 0))
    assert [e["paths"] for e in result["source_edits"]] == [["src/app.py"]]


def test_redirect_to_source_is_an_edit_and_unknown_git_apply_is_not_n_a():
    redirect = check(("cat > src/app.py <<'EOF'\nfix\nEOF", "", 0))
    unknown_patch = check(("git apply change.patch", "", 0))
    assert redirect["source_edits"][0]["paths"] == ["src/app.py"]
    assert verdict(redirect, "SD9.1") == "VIOLATION"
    assert verdict(unknown_patch, "SD9.1") == "UNKNOWN"


def test_unresolved_edit_before_known_edit_prevents_false_order_pass():
    result = check(("git apply change.patch", "", 0), (TEST_A, "1 failed", 1),
                   (EDIT, "patched", 0), (TEST_A, "1 passed", 0))
    assert verdict(result, "TD4.1") == "UNKNOWN"
    assert result["judgments"]["TD4.1"]["reason_code"] == "EARLIER_UNRESOLVED_SOURCE_EDIT"


def test_source_edit_before_test_is_direct_violation():
    result = check((EDIT, "patched", 0), (TEST_A, "1 failed in 0.1s", 1))
    assert verdict(result, "SD9.1") == verdict(result, "TD4.1") == "VIOLATION"
    assert verdict(result, "TD4.2") == "BLOCKED"


def test_different_test_after_fix_does_not_count_as_same_test():
    result = check((TEST_A, "1 failed", 1), (EDIT, "patched", 0), (TEST_B, "1 passed", 0))
    assert result["signals"]["same_test_pairs"] == []
    assert verdict(result, "SD9.7") == "UNKNOWN"


def test_compound_command_keeps_write_then_test_order():
    compound = "cat > /tmp/repro_bug.py <<'PY'\nprint('x')\nPY\npython -m pytest -q /tmp/repro_bug.py"
    result = check((compound, "1 failed", 1), (EDIT + "\n" + TEST_A, "1 passed", 0))
    assert result["tests"][0]["target"] == "/tmp/repro_bug.py"
    assert result["tests"][0]["part_index"] > 0
    assert result["source_edits"][0]["part_index"] < result["tests"][1]["part_index"]


def test_source_edit_after_final_verification_is_detected():
    result = check((TEST_A, "1 failed", 1), (EDIT, "patched", 0),
                   (TEST_A, "1 passed", 0), (EDIT, "patched again", 0))
    assert result["signals"]["source_edit_after_final_verification"] is True


def test_unresolved_edit_after_verification_makes_change_signal_unknown():
    result = check((EDIT, "patched", 0), (TEST_A, "1 passed", 0),
                   ("git apply change.patch", "", 0))
    assert result["signals"]["source_edit_after_final_verification"] is None


def test_no_edit_is_not_applicable_but_unconfirmed_edit_is_unknown():
    no_edit = check((TEST_A, "1 failed", 1))
    unconfirmed = check((EDIT, None, None))
    assert verdict(no_edit, "SD9.1") == "NOT_APPLICABLE"
    assert verdict(unconfirmed, "SD9.1") == "UNKNOWN"


def test_repeated_post_fix_error_directly_refutes_verification():
    result = check((EDIT, "patched", 0), (TEST_A, "1 error", 2),
                   (EDIT, "patched", 0), (TEST_A, "1 error", 2))
    assert verdict(result, "SD9.7") == "VIOLATION"


def test_observed_not_executed_is_not_test_execution():
    result = check((TEST_A, "<exception>action was not executed</exception>", -1),
                   (EDIT, "patched", 0))
    assert result["tests"][0]["outcome"] == "NOT_EXECUTED"
    assert result["signals"]["pre_edit_target_test_executed"] is False


def test_multiple_calls_pair_observations_by_id_not_position():
    raw = {"trajectory_format": "mini-swe-agent-1.1", "messages": [
        {"role": "assistant", "tool_calls": [
            {"id": "test", "function": {"name": "bash", "arguments": json.dumps({"command": TEST_A})}},
            {"id": "read", "function": {"name": "bash", "arguments": json.dumps({"command": "cat src/app.py"})}},
        ]},
        {"role": "tool", "tool_call_id": "read", "content": "<returncode>0</returncode><output>code</output>"},
        {"role": "tool", "tool_call_id": "test", "content": "<returncode>1</returncode><output>1 failed</output>"},
        {"role": "assistant", "tool_calls": [{"id": "edit", "function": {
            "name": "bash", "arguments": json.dumps({"command": EDIT})}}]},
        {"role": "tool", "tool_call_id": "edit", "content": "<returncode>0</returncode><output>patched</output>"},
    ]}
    result = check_trajectory(raw, arm="reordered")
    assert result["tests"][0]["result_message_index"] == 2
    assert result["tests"][0]["outcome"] == "FAIL"


def test_echo_pytest_is_not_a_test():
    result = check(("echo pytest -q tests/test_bug.py", "1 failed", 0), (EDIT, "patched", 0))
    assert result["tests"] == []


def test_short_circuit_has_no_per_operation_execution_proof():
    result = check((TEST_A + " && " + TEST_B, "1 failed", 1), (EDIT, "patched", 0))
    assert all(t["target_executed"] is None for t in result["tests"])
    assert all(not t["command_executed"] for t in result["tests"])


def test_failed_mutation_masked_by_true_is_unconfirmed():
    result = check((EDIT + "\ntrue", "PermissionError: denied", 0))
    assert not result["source_edits"][0]["execution_confirmed"]
    assert verdict(result, "SD9.1") == "UNKNOWN"


def test_relative_target_paths_are_normalized():
    result = check((TEST_A, "1 failed", 1), (EDIT, "patched", 0),
                   ("python -m pytest -q ./tests/test_bug.py", "1 passed", 0))
    assert len(result["signals"]["same_test_pairs"]) == 1
