"""Build a reproducible metrics summary from the two raw pilot trajectories."""

import copy
import hashlib
import json
from datetime import datetime
from pathlib import Path


INSTANCE_ID = "pytest-dev__pytest-7236"
TEST_MESSAGE_INDICES = {"control": [11, 13, 17, 21], "treatment": [22, 26, 28]}
RUN_IDS = {"control": "pilot_pair001_retry1_control", "treatment": "pilot_pair001_retry1_treatment"}


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def timestamp(root: Path, arm: str, suffix: str) -> datetime:
    value = (root / f"{arm}.{suffix}_utc.txt").read_text(encoding="utf-8").strip()
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    root = Path(__file__).resolve().parents[2] / "artifacts" / "pilot" / "pair_001_retry1"
    summary = {"instance_id": INSTANCE_ID, "arms": {}, "raw_file_sha256": {}}
    configs = {}
    for arm in ("control", "treatment"):
        trajectory_path = root / f"{arm}.traj.json"
        trajectory = read_json(trajectory_path)
        info = trajectory["info"]
        configs[arm] = copy.deepcopy(info["config"])
        responses = [m["extra"]["response"] for m in trajectory["messages"] if "response" in m.get("extra", {})]
        usages = [response.get("usage", {}) for response in responses]
        evidence = read_json(root / f"{arm}.traj.skill_evidence.json")
        report_path = (
            root / "logs" / "run_evaluation" / RUN_IDS[arm]
            / f"openai__gpt-5.4-mini_{arm}" / INSTANCE_ID / "report.json"
        )
        report = read_json(report_path)[INSTANCE_ID]
        run_report = read_json(root / f"openai__gpt-5.4-mini_{arm}.{RUN_IDS[arm]}.json")
        test_indices = TEST_MESSAGE_INDICES[arm]
        if not all(
            trajectory["messages"][i]["role"] == "assistant"
            and "pytest" in str(trajectory["messages"][i].get("extra", {}).get("actions", []))
            for i in test_indices
        ):
            raise RuntimeError(f"Test-command indices changed for {arm}")
        stats = {
            "resolved": report["resolved"],
            "infra_failure": report.get("infra_failure", False),
            "input_tokens": sum(u.get("prompt_tokens", 0) for u in usages),
            "cached_input_tokens": sum((u.get("prompt_tokens_details") or {}).get("cached_tokens") or 0 for u in usages),
            "output_tokens": sum(u.get("completion_tokens", 0) for u in usages),
            "model_cost_usd": info["model_stats"]["instance_cost"],
            "model_steps": info["model_stats"]["api_calls"],
            "tool_actions": len(evidence["actions"]),
            "agent_wall_seconds": (timestamp(root, arm, "ended") - timestamp(root, arm, "started")).total_seconds(),
            "test_command_message_indices": test_indices,
            "agent_test_invocations": len(test_indices),
            "evaluator_invocations": 1,
            "exit_status": info["exit_status"],
            "skill_provided": evidence["provided"],
            "skill_in_initial_system_message": evidence["exposed_in_initial_system_message"],
            "skill_file_accessed": evidence["accessed"],
            "f2p_pass": len(report["tests_status"]["FAIL_TO_PASS"]["success"]),
            "f2p_fail": len(report["tests_status"]["FAIL_TO_PASS"]["failure"]),
            "p2p_pass": len(report["tests_status"]["PASS_TO_PASS"]["success"]),
            "p2p_fail": len(report["tests_status"]["PASS_TO_PASS"]["failure"]),
            "evaluator_failure_reason": run_report.get("failure_reasons", {}).get(INSTANCE_ID),
        }
        if len(responses) != stats["model_steps"]:
            raise RuntimeError(f"Usage rows do not match model calls for {arm}")
        if info["exit_status"] != "Submitted":
            raise RuntimeError(f"Unexpected agent exit for {arm}")
        summary["arms"][arm] = stats
        for name in (
            f"{arm}.traj.json", f"{arm}.traj.skill_evidence.json",
            f"{arm}.prediction.json", f"{arm}.console.log",
            f"{arm}.evaluator.console.log",
        ):
            summary["raw_file_sha256"][name] = file_hash(root / name)
        summary["raw_file_sha256"][str(report_path.relative_to(root))] = file_hash(report_path)

    for config in configs.values():
        config["agent"].pop("output_path")
        config["agent"].pop("system_template")
    summary["non_skill_config_equal"] = configs["control"] == configs["treatment"]
    summary["evaluator"] = read_json(root / "prediction_provenance.json")["evaluator"]
    output = root / "analysis_summary.json"
    output.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"arms": summary["arms"], "non_skill_config_equal": summary["non_skill_config_equal"]}, indent=2))


if __name__ == "__main__":
    main()
