import json
from pathlib import Path

from skill_selection.console.artifacts import list_runs, resolve_run, run_detail


def write_run(root: Path, run_id: str, *, cost_marker=True, report=True) -> Path:
    run = root / run_id
    run.mkdir()
    manifest = {
        "run_id": run_id, "created_at": "2026-01-01T00:00:00Z", "updated_at": "2026-01-01T00:00:03Z",
        "state": "RESOLVED", "task": {"id": "task", "instance_id": "owner__repo-1", "split": "dev", "subset": "lite"},
        "model": "openai/test", "skill_config": None,
    }
    (run / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    stats = {"api_calls": 1}
    if cost_marker:
        stats["instance_cost"] = 0.25
    trajectory = {"info": {"exit_status": "Submitted", "model_stats": stats, "submission": "diff --git a/a b/a\n"}, "messages": [{"role": "tool", "content": "<returncode>0</returncode>ok"}]}
    (run / "trajectory.json").write_text(json.dumps(trajectory), encoding="utf-8")
    if report:
        (run / "console.eval.json").write_text(json.dumps({"resolved_ids": ["owner__repo-1"], "unresolved_ids": []}), encoding="utf-8")
    return run


def test_detail_reads_trajectory_patch_and_official_report(tmp_path):
    run = write_run(tmp_path, "real-run")
    detail = run_detail(run)
    assert detail["cost"] == 0.25
    assert detail["outcome"] == "resolved"
    assert detail["patch"].startswith("diff --git")
    assert detail["activity"][0]["returncode"] == 0
    assert detail["modelRequests"] == 1
    assert detail["totalTokens"] is None
    assert detail["benchmarkVariant"] == "lite"
    assert detail["revision"] is None


def test_missing_grader_and_cost_stay_unknown(tmp_path):
    write_run(tmp_path, "partial-run", cost_marker=False, report=False)
    summary = list_runs(tmp_path)[0]
    assert summary["cost"] is None
    assert summary["outcome"] is None
    assert summary["hasGraderReport"] is False
    assert summary["totalTokens"] is None


def test_run_id_cannot_escape_artifact_root(tmp_path):
    write_run(tmp_path, "safe-run")
    assert resolve_run(tmp_path, "safe-run").name == "safe-run"
    for unsafe in ("../safe-run", "a/b"):
        try:
            resolve_run(tmp_path, unsafe)
        except ValueError:
            pass
        else:
            raise AssertionError("unsafe run id accepted")
