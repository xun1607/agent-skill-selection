"""Offline expanded-pilot checks; never starts Docker or calls a model."""
import hashlib
import json
from pathlib import Path
import os
os.environ["HF_DATASETS_OFFLINE"] = "1"
os.environ["HF_DATASETS_CACHE"] = str(Path(__file__).resolve().parents[2] / "artifacts/hf_datasets_cache")
from datasets import load_dataset
from minisweagent.config import builtin_config_dir, get_config_from_spec
from minisweagent.run.benchmarks.skill_package import SkillPackage
from minisweagent.utils.serialize import recursive_merge

ROOT = Path(__file__).resolve().parents[2]
MINI = Path("D:/2026.1/GR/tuan 9/mini-swe-agent")

def main():
    design = json.loads((ROOT / "src/pilot/experiment_config.json").read_text())
    commit = "b739a8af570e10a95898f2bdf6cec97467fa6c12"
    upstream = ROOT / "data/raw/skill_sources/obra-superpowers" / commit / "repository"
    packages = [SkillPackage.load(ROOT / "src/pilot/skills" / name) for name in ("systematic-debugging", "test-driven-development")]
    for package in packages:
        for name, content in package.files.items():
            assert content == (upstream / "skills" / package.path.name / name).read_bytes()
    expected = json.loads((ROOT / "src/pilot/skill_manifest.json").read_text())
    assert packages[0].sha256 == expected["mini_swe_agent_package_sha256"].split(":")[1]
    manifest = json.loads((ROOT / "src/pilot/tdd_manifest.json").read_text())
    manifest["package_sha256"] = packages[1].sha256
    (ROOT / "src/pilot/tdd_manifest.json").write_text(json.dumps(manifest, indent=2))
    task = design["task"]
    snapshot = Path.home() / task["runner_dataset_snapshot"]["path_relative_to_home"]
    data = load_dataset(str(snapshot), split="test")
    row = next(r for r in data if r["instance_id"] == task["instance_id"])
    assert hashlib.sha256(row["problem_statement"].encode()).hexdigest() == task["runner_dataset_snapshot"]["problem_statement_sha256"]
    assert row["base_commit"] == task["base_commit"]
    common = recursive_merge(get_config_from_spec(builtin_config_dir / "benchmarks/swebench.yaml"), get_config_from_spec(ROOT / design["runner_base_checkout_overlay"]), get_config_from_spec("agent.step_limit=250"))
    old = json.loads((ROOT / "artifacts/pilot/pair_001_retry1/control.traj.json").read_text())["info"]["config"]
    from minisweagent.environments.docker import DockerEnvironmentConfig
    env_values = dict(common["environment"])
    env_values.pop("environment_class", None)
    normalized = DockerEnvironmentConfig(image=task["image"]["name"], **env_values).model_dump(mode="json")
    assert normalized == old["environment"]
    assert common["agent"]["system_template"] == old["agent"]["system_template"]
    common["agent"].update(cost_limit=3, mode="yolo", confirm_exit=False)
    common["model"]["model_name"] = "openai/gpt-5.4-mini"
    output = ROOT / "artifacts/pilot/extended_preflight"
    output.mkdir(exist_ok=True)
    for condition, selected in (("tdd", packages[1:]), ("sd_tdd", packages)):
        config = json.loads(json.dumps(common, default=str))
        config["agent"]["output_path"] = str(ROOT / "artifacts/pilot/extended_runs" / (condition + ".traj.json"))
        assert not Path(config["agent"]["output_path"]).exists()
        for index, package in enumerate(selected):
            variable = "fixed_skill_document" if index == 0 else "fixed_skill_document_" + str(index)
            config["agent"]["system_template"] += "\n<fixed_skill>\nThe following fixed skill is available in the task workspace at " + package.container_path + "/SKILL.md. Its complete instructions are:\n{{ " + variable + " }}\nYou may read or run its packaged resources through the shell.\n</fixed_skill>\n"
        config["skill_packages"] = [{"path": str(p.path), "sha256": p.sha256, "template_variable": "fixed_skill_document" if i == 0 else f"fixed_skill_document_{i}"} for i,p in enumerate(selected)]
        (output / (condition + ".config.json")).write_text(json.dumps(config, indent=2, default=str))
    report = {"status": "OFFLINE_PASS_DOCKER_UNAVAILABLE", "dataset_rows": len(data), "commit": commit, "packages": [{"name": p.name,"sha256":p.sha256} for p in packages], "environment_matches_old": True, "base_system_template_matches_old": True, "docker_image": "NOT_VERIFIED_DAEMON_UNAVAILABLE", "experiment_executed": False}
    (output / "report.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))

if __name__ == "__main__": main()
