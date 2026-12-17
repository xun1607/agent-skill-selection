"""Validate and snapshot the two paid-run configs without calling a model."""

import copy
import hashlib
import json
from pathlib import Path

from datasets import load_dataset
from minisweagent.config import builtin_config_dir, get_config_from_spec
from minisweagent.environments.docker import DockerEnvironmentConfig
from minisweagent.run.benchmarks.skill_package import SkillPackage, load_checks
from minisweagent.utils.serialize import recursive_merge


def main() -> None:
    pilot_dir = Path(__file__).resolve().parent
    repo = pilot_dir.parent.parent
    design = json.loads((pilot_dir / "experiment_config.json").read_text(encoding="utf-8"))
    task = design["task"]
    limits = design["limits"]
    assert design["model"] == "openai/gpt-5.4-mini"
    assert limits == {
        "max_cost_usd_per_run": 3.0,
        "max_iterations_per_run": 250,
        "max_nominal_pair_cost_usd": 6.0,
    }

    snapshot = Path.home() / task["runner_dataset_snapshot"]["path_relative_to_home"]
    if not snapshot.is_dir():
        raise FileNotFoundError(snapshot)
    dataset = load_dataset(str(snapshot), split=task["split"])
    rows = [row for row in dataset if row["instance_id"] == task["instance_id"]]
    if len(dataset) != 500 or len(rows) != 1:
        raise RuntimeError("Pinned dataset has unexpected row count or instance cardinality")
    issue_hash = hashlib.sha256(rows[0]["problem_statement"].encode()).hexdigest()
    if issue_hash != task["runner_dataset_snapshot"]["problem_statement_sha256"]:
        raise RuntimeError("Problem statement hash changed")
    if rows[0]["base_commit"] != task["base_commit"]:
        raise RuntimeError("Base commit changed")
    image = rows[0]["image"].removeprefix("docker.io/")
    if image != task["image"]["name"].removeprefix("docker.io/"):
        raise RuntimeError("Dataset image differs from pinned image")

    skill_dir = repo / design["conditions"][1]["fixed_skill_package"]
    package = SkillPackage.load(skill_dir)
    manifest = json.loads((pilot_dir / "skill_manifest.json").read_text(encoding="utf-8"))
    if package.sha256 != manifest["mini_swe_agent_package_sha256"].removeprefix("sha256:"):
        raise RuntimeError("Fixed skill package hash changed")

    checks = repo / design["behavior_checks"]
    if load_checks(checks) != []:
        raise RuntimeError("Behavior checks differ from the reviewed empty set")
    base_config = get_config_from_spec(builtin_config_dir / "benchmarks" / "swebench.yaml")
    overlay = get_config_from_spec(repo / design["runner_base_checkout_overlay"])
    iteration_config = get_config_from_spec(f"agent.step_limit={limits['max_iterations_per_run']}")
    common = recursive_merge(base_config, overlay, iteration_config)
    if common["agent"]["step_limit"] != 250:
        raise RuntimeError("Step limit did not resolve to 250")
    if common["run"]["env_startup_command"].count("{{ base_commit }}") != 3:
        raise RuntimeError("Startup command has unexpected template variables")
    docker_config = DockerEnvironmentConfig(image=task["image"]["name"], **common["environment"])
    if docker_config.cwd != "/testbed" or docker_config.run_args != ["--rm"] or docker_config.forward_env:
        raise RuntimeError("Agent container may have unexpected mounts or forwarded environment")

    run_dir = repo / "artifacts" / "pilot" / "pair_001"
    names = [
        "control.traj.json", "control.traj.skill_evidence.json",
        "treatment.traj.json", "treatment.traj.skill_evidence.json",
        "treatment.traj.skill_evidence.package.zip",
    ]
    collisions = [name for name in names if (run_dir / name).exists()]
    if collisions:
        raise FileExistsError(f"Paid-run artifacts already exist: {collisions}")

    resolved = {}
    for arm in ("control", "treatment"):
        config = copy.deepcopy(common)
        config["agent"]["mode"] = "yolo"
        config["agent"]["confirm_exit"] = False
        config["agent"]["cost_limit"] = limits["max_cost_usd_per_run"]
        config["agent"]["output_path"] = str(run_dir / f"{arm}.traj.json")
        config["model"]["model_name"] = design["model"]
        if arm == "treatment":
            config["agent"]["system_template"] += (
                "\n<fixed_skill>\n"
                "The following fixed skill is available in the task workspace at "
                f"{package.container_path}/SKILL.md. Its complete instructions are:\n"
                "{{ fixed_skill_document }}\n"
                "You may read or run its packaged resources through the shell.\n"
                "</fixed_skill>\n"
            )
        resolved[arm] = config

    control_normalized = copy.deepcopy(resolved["control"])
    treatment_normalized = copy.deepcopy(resolved["treatment"])
    for config in (control_normalized, treatment_normalized):
        config["agent"].pop("output_path")
        config["agent"].pop("system_template")
    if control_normalized != treatment_normalized:
        raise RuntimeError("Non-skill config differs between arms")
    if not resolved["treatment"]["agent"]["system_template"].startswith(
        resolved["control"]["agent"]["system_template"]
    ):
        raise RuntimeError("Treatment system template is not a pure skill append")

    run_dir.mkdir(parents=True, exist_ok=True)
    for arm, config in resolved.items():
        (run_dir / f"{arm}.resolved_config.json").write_text(
            json.dumps(config, indent=2, default=str) + "\n", encoding="utf-8"
        )
    report = {
        "status": "passed_without_model_call",
        "instance_id": task["instance_id"],
        "dataset_snapshot": str(snapshot),
        "dataset_rows": len(dataset),
        "problem_statement_sha256": issue_hash,
        "skill_package_sha256": package.sha256,
        "model": design["model"],
        "cost_limit_usd_per_arm": 3.0,
        "step_limit_per_arm": 250,
        "nominal_pair_limit_usd": 6.0,
        "config_difference": "treatment system_template skill append and package provisioning; artifact paths differ",
        "container_run_args": docker_config.run_args,
        "container_forward_env": docker_config.forward_env,
        "gold_artifacts_mounted": False,
        "artifact_collision": False,
        "cost_limit_is_hard_cap": False,
        "cost_limit_note": "Agent checks current accumulated cost before a model call, so the final call can exceed $3.",
    }
    (run_dir / "preflight_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
