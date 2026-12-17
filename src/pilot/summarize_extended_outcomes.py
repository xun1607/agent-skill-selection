"""Aggregate four existing trajectories and evaluator reports."""
import hashlib
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "artifacts/pilot"
INSTANCE = "pytest-dev__pytest-7236"
rows = []
old_summary = json.loads((BASE / "pair_001_retry1/analysis_summary.json").read_text())
for label, arm, old in (("No skill", "control", True), ("SD", "treatment", True), ("TDD", "tdd", False), ("SD+TDD", "sd_tdd", False)):
    directory = BASE / ("pair_001_retry1" if old else "extended_runs")
    trajectory = json.loads((directory / f"{arm}.traj.json").read_text())
    run = "pilot_pair001_retry1_" + arm if old else "pilot_extended_" + arm
    report_path = directory / "logs/run_evaluation" / run / ("openai__gpt-5.4-mini_" + arm) / INSTANCE / "report.json"
    report = json.loads(report_path.read_text())[INSTANCE]
    assert report["patch_successfully_applied"] and report.get("tests_status") and not report.get("infra_failure", False)
    prediction = json.loads((directory / f"{arm}.prediction.json").read_text())[0]
    assert prediction["model_patch"] == trajectory["info"]["submission"]
    usages = [(m.get("extra", {}).get("response") or {}).get("usage") for m in trajectory["messages"]]
    usages = [u for u in usages if u]
    times = [m["extra"]["timestamp"] for m in trajectory["messages"] if m.get("extra", {}).get("timestamp") is not None]
    row = {"condition": label, "outcome": "Resolved" if report["resolved"] else "Unresolved", "input_tokens": sum(u.get("prompt_tokens",0) for u in usages), "output_tokens":sum(u.get("completion_tokens",0) for u in usages), "cached_input_tokens":sum((u.get("prompt_tokens_details") or {}).get("cached_tokens",0) for u in usages), "model_cost_usd":trajectory["info"]["model_stats"]["instance_cost"], "trajectory_span_seconds":times[-1]-times[0], "agent_wall_seconds": old_summary["arms"][arm]["agent_wall_seconds"] if old else None, "report":str(report_path), "report_sha256":hashlib.sha256(report_path.read_bytes()).hexdigest()}
    for group in ("FAIL_TO_PASS", "PASS_TO_PASS"):
        row[group] = {k:len(report["tests_status"][group].get(k,[])) for k in ("success", "failure")}
    if old:
        from datetime import datetime
        stamps=[datetime.fromisoformat((directory / f"{arm}.evaluator.{suffix}_utc.txt").read_text().strip().replace("Z","+00:00")) for suffix in ("started","ended")]
        row["evaluator_wall_seconds"]=(stamps[1]-stamps[0]).total_seconds()
    else:
        row["evaluator_wall_seconds"]=json.loads((directory / f"{arm}.evaluation_provenance.json").read_text())["elapsed_seconds"]
    rows.append(row)
output=BASE / "extended_runs/four_condition_outcomes.json"
output.write_text(json.dumps(rows,indent=2))
print(json.dumps(rows,indent=2))
