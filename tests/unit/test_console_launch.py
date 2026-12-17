import json

from skill_selection.console.launch import prepare_run, validate_request
from skill_selection.console.swebench import read_manifest
from skill_selection.console import worker


def mini_root(tmp_path):
    root = tmp_path / "mini"
    scripts = root / ".venv/Scripts"
    scripts.mkdir(parents=True)
    (scripts / "mini-extra.exe").touch()
    (scripts / "python.exe").touch()
    package = root / "src/minisweagent"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text('__version__ = "2.4.6"\n', encoding="utf-8")
    return root


def task_file(tmp_path):
    path = tmp_path / "tasks.yaml"
    path.write_text("tasks:\n  - id: example\n    instance_id: owner__repo-1\n    category: Easy\n    subset: verified\n    split: test\n", encoding="utf-8")
    return path


def payload():
    return {
        "name": "prepared", "benchmarkId": "swebench-verified", "taskId": "owner__repo-1",
        "agent": "mini_swe_agent", "model": "openai/gpt-5.4-mini", "connection": "redacted label",
        "noSkill": True, "fixedSkill": False, "skill": "", "timeLimit": 600,
        "costLimit": 0.5, "repetitions": 1,
    }


def test_validate_and_prepare_without_launching(tmp_path):
    mini = mini_root(tmp_path)
    tasks = task_file(tmp_path)
    result = prepare_run(tmp_path, payload(), tasks, mini)
    manifest = read_manifest(tmp_path / "artifacts/console" / result["runId"])
    assert manifest["state"] == "CONFIGURED"
    assert manifest["condition"] == "no-skill"
    assert manifest["requested_time_limit_seconds"] == 600
    assert any("chưa được runner enforce" in warning for warning in manifest["preparation_warnings"])
    assert manifest["launch_command"][1] == "swebench-single"
    cost_index = manifest["launch_command"].index("--cost-limit")
    assert manifest["launch_command"][cost_index + 1] == "0.5"
    assert not any(str(value).startswith("--skill-") for value in manifest["launch_command"])
    assert manifest["launch_command"][-1].endswith("trajectory.json")
    assert "redacted label" not in json.dumps(manifest)


def test_fixed_skill_is_rejected_until_adapter_exists(tmp_path):
    request = payload() | {"noSkill": False, "fixedSkill": True, "skill": "systematic-verification@1.0.0"}
    result = validate_request(request, task_file(tmp_path), mini_root(tmp_path))
    assert result["valid"] is False
    assert any("--skill-id" in error for error in result["errors"])


def test_worker_failures_keep_launch_and_grader_states_separate(tmp_path, monkeypatch):
    mini = mini_root(tmp_path)
    result = prepare_run(tmp_path, payload(), task_file(tmp_path), mini)
    run = tmp_path / "artifacts/console" / result["runId"]
    monkeypatch.setattr(worker, "_run", lambda *args, **kwargs: 1)

    worker.run_agent(run)
    assert read_manifest(run)["state"] == "AGENT_FAILED"

    trajectory = {
        "info": {"exit_status": "Submitted", "model_stats": {}, "submission": "diff --git a/a b/a\n"},
        "messages": [],
    }
    (run / "trajectory.json").write_text(json.dumps(trajectory), encoding="utf-8")
    worker.run_evaluator(run)
    assert read_manifest(run)["state"] == "EVALUATOR_ERROR"
