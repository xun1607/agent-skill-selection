"""Run on a single SWE-Bench instance."""

import hashlib
import json
from pathlib import Path
from typing import Annotated, Literal

import typer
from datasets import load_dataset

from minisweagent import global_config_dir
from minisweagent.agents import get_agent
from minisweagent.config import builtin_config_dir, get_config_from_spec
from minisweagent.models import get_model
from minisweagent.run.benchmarks.swebench import (
    DATASET_MAPPING,
    get_sb_environment,
)
from minisweagent.run.benchmarks.skill_package import SkillPackage, audit_skill, load_checks
from minisweagent.utils.log import logger
from minisweagent.utils.serialize import UNSET, recursive_merge

DEFAULT_OUTPUT_FILE = global_config_dir / "last_swebench_single_run.traj.json"
DEFAULT_CONFIG_FILE = builtin_config_dir / "benchmarks" / "swebench.yaml"

app = typer.Typer(rich_markup_mode="rich", add_completion=False)


def select_instance(instances: dict[str, dict], instance_spec: str, dataset_path: str, split: str) -> tuple[str, dict]:
    if instance_spec.isnumeric():
        index = int(instance_spec)
        if index >= len(instances):
            raise typer.BadParameter(f"Index {index} is outside the {len(instances)} instances in {dataset_path}/{split}")
        instance_spec = sorted(instances)[index]
    if instance_spec not in instances:
        raise typer.BadParameter(f"Instance {instance_spec!r} is not in {dataset_path}/{split}; check --subset and --split")
    return instance_spec, instances[instance_spec]

_CONFIG_SPEC_HELP_TEXT = """Path to config files, filenames, or key-value pairs.

[bold red]IMPORTANT:[/bold red] [red]If you set this option, the default config file will not be used.[/red]
So you need to explicitly set it e.g., with [bold green]-c swebench.yaml <other options>[/bold green]

Multiple configs will be recursively merged.

Examples:

[bold red]-c model.model_kwargs.temperature=0[/bold red] [red]You forgot to add the default config file! See above.[/red]

[bold green]-c swebench.yaml -c model.model_kwargs.temperature=0.5[/bold green]

[bold green]-c swebench.yaml -c agent.mode=yolo[/bold green]
"""


# fmt: off
@app.command()
def main(
    subset: str = typer.Option("lite", "--subset", help="SWEBench subset to use or path to a dataset", rich_help_panel="Data selection"),
    split: str = typer.Option("dev", "--split", help="Dataset split", rich_help_panel="Data selection"),
    instance_spec: str = typer.Option(0, "-i", "--instance", help="SWE-Bench instance ID or index", rich_help_panel="Data selection"),
    model_name: str | None = typer.Option(None, "-m", "--model", help="Model to use", rich_help_panel="Basic"),
    model_class: str | None = typer.Option(None, "--model-class", help="Model class to use (e.g., 'anthropic' or 'minisweagent.models.anthropic.AnthropicModel')", rich_help_panel="Advanced"),
    agent_class: str | None = typer.Option(None, "--agent-class", help="Agent class to use (e.g., 'interactive' or 'minisweagent.agents.interactive.InteractiveAgent')", rich_help_panel="Advanced"),
    environment_class: str | None = typer.Option(None, "--environment-class", help="Environment class to use (e.g., 'docker' or 'minisweagent.environments.docker.DockerEnvironment')", rich_help_panel="Advanced"),
    yolo: bool = typer.Option(False, "-y", "--yolo", help="Run without confirmation"),
    cost_limit: float | None = typer.Option(None, "-l", "--cost-limit", help="Cost limit. Set to 0 to disable."),
    config_spec: list[str] = typer.Option([str(DEFAULT_CONFIG_FILE)], "-c", "--config", help=_CONFIG_SPEC_HELP_TEXT, rich_help_panel="Basic"),
    exit_immediately: bool = typer.Option(False, "--exit-immediately", help="Exit immediately when the agent wants to finish instead of prompting.", rich_help_panel="Advanced"),
    output: Path | None = typer.Option(DEFAULT_OUTPUT_FILE, "-o", "--output", help="Output trajectory file", rich_help_panel="Basic"),
    skill_mode: Annotated[Literal["off", "observe", "enforced"], typer.Option("--skill-mode", help="Optional auditable skill wrapper mode.", rich_help_panel="Skill experiment")] = "off",
    skill_id: Annotated[str, typer.Option("--skill-id", help="Stable skill package identifier.", rich_help_panel="Skill experiment")] = "",
    skill_path: Annotated[Path | None, typer.Option("--skill-path", help="Host path to SKILL.md.", rich_help_panel="Skill experiment")] = None,
    skill_evidence: Annotated[Path | None, typer.Option("--skill-evidence", help="Output path for skill evidence JSON.", rich_help_panel="Skill experiment")] = None,
    fixed_skill_package: Annotated[Path | None, typer.Option("--fixed-skill-package", help="Package directory containing SKILL.md; uses the ordinary agent loop without gates.", rich_help_panel="Skill experiment")] = None,
    additional_skill_package: Annotated[list[Path] | None, typer.Option("--additional-skill-package", help="Additional independent packages, injected after the fixed package in argument order.")] = None,
    behavior_checks: Annotated[Path | None, typer.Option("--behavior-checks", help="Predeclared behavioral checks JSON; apply the same file to both conditions.", rich_help_panel="Skill experiment")] = None,
) -> None:
    # fmt: on
    """Run on a single SWE-Bench instance."""
    if skill_mode != "off" and (not skill_id or skill_path is None):
        raise typer.BadParameter("--skill-id and --skill-path are required when --skill-mode is not off")
    if skill_mode != "off" and not skill_path.is_file():
        raise typer.BadParameter(f"Skill file does not exist: {skill_path}")
    if skill_mode != "off" and agent_class:
        raise typer.BadParameter("--agent-class cannot be combined with an enabled skill wrapper")
    if skill_mode != "off" and output is None and skill_evidence is None:
        raise typer.BadParameter("--skill-evidence is required when skill mode is enabled without --output")
    if fixed_skill_package and (skill_mode != "off" or skill_path or skill_id or agent_class):
        raise typer.BadParameter("--fixed-skill-package uses the ordinary agent and cannot be combined with legacy skill or agent-class options")
    if behavior_checks and skill_mode != "off":
        raise typer.BadParameter("--behavior-checks cannot be combined with the legacy skill wrapper")
    if (fixed_skill_package or behavior_checks) and output is None and skill_evidence is None:
        raise typer.BadParameter("Fixed-skill runs and behavior checks require --output or --skill-evidence")
    if additional_skill_package and not fixed_skill_package:
        raise typer.BadParameter("Additional packages require --fixed-skill-package")
    package = SkillPackage.load(fixed_skill_package) if fixed_skill_package else None
    packages = ([package] if package else []) + [SkillPackage.load(p) for p in (additional_skill_package or [])]
    if len({p.container_path for p in packages}) != len(packages):
        raise typer.BadParameter("Duplicate package paths")
    checks_bytes = behavior_checks.read_bytes() if behavior_checks else None
    checks = load_checks(checks_bytes) if checks_bytes is not None else None
    evidence_path = (skill_evidence or output.with_name(f"{output.stem}.skill_evidence.json")) if package or checks is not None else None
    snapshot_path = evidence_path.with_name(f"{evidence_path.stem}.package.zip") if package and evidence_path else None
    if package:
        package.save_snapshot(snapshot_path)

    for extra in packages[1:]:
        extra.save_snapshot(evidence_path.with_name(f"{evidence_path.stem}.{extra.path.name}.package.zip"))

    dataset_path = DATASET_MAPPING.get(subset, subset)
    logger.info(f"Loading dataset from {dataset_path}, split {split}...")
    instances = {
        inst["instance_id"]: inst  # type: ignore
        for inst in load_dataset(dataset_path, split=split)
    }
    instance_spec, instance = select_instance(instances, instance_spec, dataset_path, split)

    logger.info(f"Building agent config from specs: {config_spec}")
    configs = [get_config_from_spec(spec) for spec in config_spec]
    configs.append({
        "agent": {
            "agent_class": "skill_wrapper" if skill_mode != "off" else agent_class or UNSET,
            "mode": "yolo" if yolo else UNSET,
            "cost_limit": cost_limit if cost_limit is not None else UNSET,
            "confirm_exit": False if exit_immediately else UNSET,
            "output_path": output or UNSET,
            "skill_mode": skill_mode if skill_mode != "off" else UNSET,
            "skill_id": skill_id or UNSET,
            "skill_path": skill_path or UNSET,
            "skill_evidence_path": (
                skill_evidence
                or (output.with_name(f"{output.stem}.skill_evidence.json") if output else UNSET)
                if skill_mode != "off"
                else UNSET
            ),
            "run_id": output.stem if skill_mode != "off" and output else UNSET,
            "task_id": instance_spec if skill_mode != "off" else UNSET,
        },
        "model": {
            "model_class": model_class or UNSET,
            "model_name": model_name or UNSET,
        },
        "environment": {
            "environment_class": environment_class or UNSET,
        },
    })
    config = recursive_merge(*configs)
    if package:
        config["agent"]["system_template"] += (
            "\n<fixed_skill>\n"
            "The following fixed skill is available in the task workspace at "
            f"{package.container_path}/SKILL.md. Its complete instructions are:\n"
            "{{ fixed_skill_document }}\n"
            "You may read or run its packaged resources through the shell.\n"
            "</fixed_skill>\n"
        )

    for index, extra in enumerate(packages[1:], 1):
        config["agent"]["system_template"] += (
            "\n<fixed_skill>\nThe following fixed skill is available in the task workspace at "
            + extra.container_path + "/SKILL.md. Its complete instructions are:\n"
            + "{{ fixed_skill_document_" + str(index) + " }}\n"
            + "You may read or run its packaged resources through the shell.\n</fixed_skill>\n"
        )

    env = get_sb_environment(config, instance)
    if package:
        package.provision(env)
    for extra in packages[1:]:
        extra.provision(env)
    agent = get_agent(
        get_model(config=config.get("model", {})),
        env,
        config.get("agent", {}),
        default_type="interactive",
    )
    if package:
        agent.extra_template_vars["fixed_skill_document"] = package.document
    for index, extra in enumerate(packages[1:], 1):
        agent.extra_template_vars[f"fixed_skill_document_{index}"] = extra.document
    if skill_mode == "off":
        try:
            agent.run(instance["problem_statement"])
        finally:
            if evidence_path:
                evidence_path.parent.mkdir(parents=True, exist_ok=True)
                evidence = audit_skill(agent.serialize(), package, checks)
                evidence.update(
                    task_id=instance_spec,
                    run_id=output.stem if output else evidence_path.stem,
                    package_snapshot_path=str(snapshot_path) if snapshot_path else None,
                    behavior_checks_sha256=hashlib.sha256(checks_bytes).hexdigest() if checks_bytes is not None else None,
                )
                evidence_path.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
                for extra in packages[1:]:
                    extra_path = evidence_path.with_name(f"{evidence_path.stem}.{extra.path.name}.json")
                    extra_evidence = audit_skill(agent.serialize(), extra, checks)
                    extra_evidence.update(task_id=instance_spec, run_id=output.stem if output else evidence_path.stem, package_snapshot_path=str(evidence_path.with_name(f"{evidence_path.stem}.{extra.path.name}.package.zip")))
                    extra_path.write_text(json.dumps(extra_evidence, indent=2) + "\n", encoding="utf-8")
    else:
        agent.run(instance["problem_statement"], task_id=instance_spec, run_id=output.stem if output else "")


if __name__ == "__main__":
    app()
