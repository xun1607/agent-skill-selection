"""Check the mini-SWE-agent Docker startup path without loading a dataset or model."""

import argparse
import json
import re
import subprocess
from pathlib import Path

from minisweagent.config import builtin_config_dir, get_config_from_spec
from minisweagent.run.benchmarks.swebench import get_sb_environment
from minisweagent.utils.serialize import recursive_merge


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--overlay", default="runner_base_checkout_sanitized.yaml")
    parser.add_argument("--reject-commit", default=None)
    args = parser.parse_args()
    if args.reject_commit and not re.fullmatch(r"[0-9a-f]{40}", args.reject_commit):
        parser.error("--reject-commit must be a full lowercase Git SHA")

    pilot_dir = Path(__file__).resolve().parent
    design = json.loads((pilot_dir / "experiment_config.json").read_text(encoding="utf-8"))
    task = design["task"]
    normal_config = get_config_from_spec(builtin_config_dir / "benchmarks" / "swebench.yaml")
    checkout_overlay = get_config_from_spec(pilot_dir / args.overlay)
    config = recursive_merge(normal_config, checkout_overlay)

    # Supply only the fields needed by the runner's Docker path. Gold answer,
    # test patch, hints, and even the problem statement are never loaded.
    instance = {
        "instance_id": task["instance_id"],
        "base_commit": task["base_commit"],
        "image_name": task["image"]["name"],
    }

    env = None
    try:
        env = get_sb_environment(config, instance)
        head = env.execute({"command": "git rev-parse HEAD"})
        if head["returncode"] != 0:
            raise RuntimeError(f"Cannot read /testbed HEAD: {head['output']}")
        actual = head["output"].strip()
        print(f"Expected base: {task['base_commit']}")
        print(f"Runner HEAD:   {actual}")
        if actual != task["base_commit"]:
            raise RuntimeError("Runner did not start at the dataset base commit")

        status = env.execute({"command": "git status --porcelain"})
        if status["returncode"] != 0:
            raise RuntimeError(f"Cannot read /testbed status: {status['output']}")
        if status["output"].strip():
            raise RuntimeError(f"Checkout has local changes:\n{status['output']}")
        if args.reject_commit:
            reachable = env.execute({"command": f"git cat-file -e {args.reject_commit}^{{commit}}"})
            if reachable["returncode"] == 0:
                raise RuntimeError(f"Post-base commit remains accessible: {args.reject_commit}")
            refs = env.execute({"command": "git for-each-ref --format='%(refname)'"})
            if refs["returncode"] != 0 or refs["output"].strip():
                raise RuntimeError(f"Git refs remain after sanitization: {refs['output']}")
            print(f"PASS: post-base commit {args.reject_commit} is inaccessible and no refs remain")
        print("PASS: runner checkout reached the base commit with a clean worktree")
    finally:
        if env is not None and env.container_id is not None:
            container_id = env.container_id
            removal = subprocess.run([env.config.executable, "rm", "-f", container_id], capture_output=True, text=True)
            if removal.returncode == 0:
                env.container_id = None
            else:
                print(f"Container cleanup failed for {container_id}: {removal.stderr.strip()}")


if __name__ == "__main__":
    main()
