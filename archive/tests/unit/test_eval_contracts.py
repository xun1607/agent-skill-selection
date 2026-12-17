"""P1-only offline tests; no PoC preparation, grader, subprocess or agent calls."""
import builtins
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import socket
import stat
import subprocess

import pytest
import yaml

from skill_selection.evaluation.contracts import (
    ContractError, load_yaml, local_path, validate_config, validate_files, validate_task,
)

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "tests/fixtures/evaluation/p1_csv_draft.yaml"
CONFIG = ROOT / "tests/fixtures/evaluation/p1_config_draft.yaml"


@pytest.fixture
def task():
    return load_yaml(FIXTURE, ROOT)[0]


@pytest.fixture
def config():
    return load_yaml(CONFIG, ROOT)[0]


def codes(result, key="errors"):
    return {x["code"] for x in result[key]}


def cli():
    spec = importlib.util.spec_from_file_location("gr2_eval_p1_test", ROOT / "scripts/gr2_eval.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.main


def test_actual_draft_and_fingerprints_are_verified_without_promoting_ready():
    before = FIXTURE.read_bytes()
    result = validate_files([FIXTURE], root=ROOT, config_path=CONFIG)
    assert result["structurally_valid"] and result["validation_passed"]
    assert not result["execution_allowed"] and result["planned_actions"] == []
    assert result["tasks"][0]["declared_task_status"] == "NOT_RUNNABLE"
    assert "TASK_NOT_APPROVED_READY" in codes(result, "gaps")
    hashes = {r["sha256"] for r in result["tasks"][0]["references"]}
    assert "sha256:85cf3b895142a621a05b227f31b74287d58dcc73774ea37573a1d1264cef49bf" in hashes
    assert "sha256:da20516ad239f363d8d714eff7fe4917ca702f7f933e50f004758f1a03407dfb" in hashes
    assert FIXTURE.read_bytes() == before


def test_runnable_mode_does_not_invent_runtime_proof_or_authorization(task, tmp_path):
    task["metadata"]["record_status"] = "READY"
    p = tmp_path / "task.yaml"
    p.write_text(yaml.safe_dump(task), encoding="utf-8")
    result = validate_files([p], root=tmp_path, mode="runnable")
    assert not result["validation_passed"] and not result["execution_allowed"]
    assert "CHECKOUT_AND_ISOLATION_UNVERIFIED" in codes(result, "gaps")


@pytest.mark.parametrize("labels,good", [
    (["ambiguous", "incomplete"], True), (["clear"], True), (None, True),
    ("ambiguous", False), ([], False), (["clear", "incomplete"], False),
    (["ambiguous", "ambiguous"], False), (["unknown"], False), ([{}], False),
])
def test_clarity_is_multilabel(task, labels, good):
    task["metadata"]["scenarios"] = {"specification_clarity": labels}
    assert (not validate_task(task, ROOT)["errors"]) is good


@pytest.mark.parametrize("labels,good", [
    (["tests_available", "tests_failing"], True), (["tests_missing"], True),
    (["tests_missing", "tests_failing"], False), ("tests_available", False),
])
def test_verification_labels(task, labels, good):
    task["metadata"]["scenarios"] = {"verification_availability": labels}
    assert (not validate_task(task, ROOT)["errors"]) is good


@pytest.mark.parametrize("body", [
    "a: 1\na: 2\n", "outer:\n  a: 1\n  a: 2\n", "a: &a [1]\nb: *a\n",
    "a: !!python/object:os.system {}\n", "a: .nan\n", "a: 2026-01-01\n",
    "? [a, b]\n: 1\n", "[1, 2]", "a: 1\n---\nb: 2\n",
])
def test_yaml_untrusted_structures_fail_closed_without_echoing_content(tmp_path, body):
    p = tmp_path / "bad.yaml"
    p.write_text(body, encoding="utf-8")
    with pytest.raises(ContractError):
        load_yaml(p, tmp_path)


@pytest.mark.parametrize("ref", [
    "../outside", "a/../../b", "/etc/passwd", "C:/Windows/win.ini", "C:relative",
    "\\\\server\\share", "a\\b", "https://example.org/a", "a:stream", "a/./b",
    ".env", ".env.local", ".codex/auth.json", ".aws/credentials", "NUL", "a.",
])
def test_reference_policy_rejects_escapes_sensitive_files_and_windows_aliases(tmp_path, ref):
    with pytest.raises(ContractError):
        local_path(tmp_path, ref)


def test_symlink_and_reparse_points_are_rejected(tmp_path, monkeypatch):
    target = tmp_path / "target"
    target.mkdir()
    link = tmp_path / "link"
    try:
        link.symlink_to(target, target_is_directory=True)
    except OSError:
        pass  # Windows may not permit symlinks; still exercise the native reparse bit.
    else:
        with pytest.raises(ContractError, match="LINK_OR_REPARSE_POINT"):
            local_path(tmp_path, "link/data")
    real = Path.lstat
    class Reparse:
        st_mode = stat.S_IFDIR
        st_file_attributes = 0x400
    monkeypatch.setattr(Path, "lstat", lambda p: Reparse() if p == target else real(p))
    with pytest.raises(ContractError, match="LINK_OR_REPARSE_POINT"):
        local_path(tmp_path, "target/data")


def test_document_limit_and_outside_root(tmp_path):
    p = tmp_path / "big.yaml"
    p.write_bytes(b"x" * 1_048_577)
    with pytest.raises(ContractError, match="DOCUMENT_TOO_LARGE"):
        load_yaml(p, tmp_path)
    with pytest.raises(ContractError, match="DOCUMENT_OUTSIDE_ROOT"):
        load_yaml(p, tmp_path / "elsewhere")


def test_ac_design_does_not_accept_trial_results_or_duplicate_ids(task):
    ac = task["evaluation"]["acceptance_criteria"][0]
    for key in ("evidence", "observed_evidence", "result"):
        changed = deepcopy(task)
        changed["evaluation"]["acceptance_criteria"][0][key] = "PRIVATE_CANARY"
        result = validate_task(changed, ROOT)
        assert "UNKNOWN_FIELD" in codes(result)
        assert "PRIVATE_CANARY" not in json.dumps(result)
    task["evaluation"]["acceptance_criteria"].append(deepcopy(ac))
    assert "DUPLICATE_CRITERION_ID" in codes(validate_task(task, ROOT))


@pytest.mark.parametrize("value", [[], {}, 1, True, "", None])
def test_malformed_metadata_does_not_crash_or_expose_input(task, value):
    task["metadata"]["record_status"] = value
    assert validate_task(task, ROOT)["errors"]


def test_hash_mismatch_and_hidden_test_missing_reference_are_not_success(task):
    task["agent_input"]["prompt_sha256"] = "sha256:" + "0" * 64
    task["evaluation"]["test_suite_ref"] = "not-present.py"
    result = validate_task(task, ROOT)
    assert {"HASH_MISMATCH", "REFERENCE_NOT_FOUND"} <= codes(result)


def test_hidden_grader_cannot_be_declared_inside_agent_visible_tree(task):
    task["agent_input"]["workspace_files_ref"] = "benchmarks/skill_poc"
    assert "HIDDEN_RESOURCE_IN_AGENT_INPUT" in codes(validate_task(task, ROOT))


def test_reference_symbol_is_not_allowed_on_prompt_or_public_test(task):
    task["agent_input"]["prompt_ref"] = "benchmarks/skill_poc/task.md:stream"
    assert "UNSAFE_REFERENCE" in codes(validate_task(task, ROOT))


def test_huge_integer_budget_does_not_crash(config):
    config["budgets"]["steps"] = 10 ** 500
    assert not validate_config(config, ROOT)["errors"]


@pytest.mark.parametrize("key,value", [
    ("model_requested", "another-model"), ("auth_mode", "api_key"),
    ("skill_mode", "fixed_skills"), ("repetitions", True), ("seed", "123"),
    ("backend", "local"), ("api_key", "PRIVATE_CANARY"),
])
def test_config_preserves_chosen_model_auth_and_no_skills(config, key, value):
    config[key] = value
    result = validate_config(config, ROOT)
    assert result["errors"]
    assert "PRIVATE_CANARY" not in json.dumps(result)


def test_mini_candidate_needs_own_api_auth_and_remains_unverified(config):
    config.update(agent="mini_swe_agent", model_requested="openai/gpt-6-luna", auth_mode="api_key")
    assert not validate_config(config, ROOT)["errors"]
    config["auth_mode"] = "chatgpt"
    assert validate_config(config, ROOT)["errors"]


@pytest.mark.parametrize("key,value", [("steps", 1.2), ("tokens", True), ("cost_usd", -1), ("wall_seconds", 0)])
def test_budget_types_are_not_silently_coerced(config, key, value):
    config["budgets"][key] = value
    assert "INVALID_BUDGET" in codes(validate_config(config, ROOT))


def test_task_id_collisions_are_rejected():
    result = validate_files([FIXTURE, FIXTURE], root=ROOT)
    assert "DUPLICATE_TASK_ID_VERSION" in codes(result)


def test_cli_dry_run_has_no_subprocess_network_agent_import_or_store_side_effects(monkeypatch, capsys):
    real_import = builtins.__import__
    real_open = Path.open
    def guarded(name, *args, **kwargs):
        if name.split(".")[0] in {"openai", "litellm", "minisweagent", "harbor"}:
            pytest.fail("model/backend import during validate-only")
        return real_import(name, *args, **kwargs)
    def fail(*args, **kwargs):
        pytest.fail("process/network/store side effect")
    def read_only_open(path, mode="r", *args, **kwargs):
        if any(flag in mode for flag in ("w", "a", "x", "+")):
            pytest.fail("validate-only attempted a filesystem write")
        return real_open(path, mode, *args, **kwargs)
    monkeypatch.setattr(builtins, "__import__", guarded)
    monkeypatch.setattr(subprocess, "run", fail)
    monkeypatch.setattr(subprocess, "Popen", fail)
    monkeypatch.setattr(socket, "socket", fail)
    monkeypatch.setattr(Path, "open", read_only_open)
    monkeypatch.setattr(Path, "mkdir", fail)
    from skill_selection.evaluation.store import RunStore
    monkeypatch.setattr(RunStore, "reserve", fail)
    main = cli()
    assert main(["dry-run", "--root", str(ROOT), "--task", str(FIXTURE), "--config", str(CONFIG)]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["validation_passed"] and not report["execution_allowed"]
    assert "constraints" not in json.dumps(report)


def test_cli_report_is_explicit_exclusive_and_does_not_echo_secrets(tmp_path, capsys):
    main = cli()
    document = tmp_path / "bad.yaml"
    document.write_text("metadata: {secret: PRIVATE_CANARY}\n", encoding="utf-8")
    report = tmp_path / "report.json"
    args = ["validate", "--root", str(tmp_path), "--task", str(document), "--report", str(report)]
    assert main(args) == 2
    before = report.read_bytes()
    assert b"PRIVATE_CANARY" not in before
    assert main(args) == 2
    assert report.read_bytes() == before
    assert main(args[:-1] + [str(tmp_path.parent / "outside.json")]) == 2
    assert "PRIVATE_CANARY" not in str(capsys.readouterr())
    with pytest.raises(SystemExit):
        main(["validate", "--mode", "PRIVATE_CANARY"])
    assert "PRIVATE_CANARY" not in capsys.readouterr().err
