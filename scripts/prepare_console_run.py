from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from skill_selection.console.launch import prepare_run  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate and create a non-launched console run configuration")
    parser.add_argument("--name", required=True)
    parser.add_argument("--benchmark", choices=("swebench-lite", "swebench-verified"), required=True)
    parser.add_argument("--task", required=True, help="SWE-bench instance_id")
    parser.add_argument("--model", required=True)
    parser.add_argument("--cost-limit", type=float, required=True)
    parser.add_argument("--time-limit", type=int, required=True)
    parser.add_argument("--condition", choices=("no-skill", "fixed-skill"), required=True)
    parser.add_argument("--repetitions", type=int, default=1)
    parser.add_argument("--mini-root", type=Path, default=Path(os.environ.get("MINI_SWE_AGENT_ROOT", r"D:\2026.1\GR\tuan 9\mini-swe-agent")))
    args = parser.parse_args()
    payload = {
        "name": args.name,
        "benchmarkId": args.benchmark,
        "taskId": args.task,
        "agent": "mini_swe_agent",
        "model": args.model,
        "connection": "external mini-SWE-agent config",
        "noSkill": args.condition == "no-skill",
        "fixedSkill": args.condition == "fixed-skill",
        "skill": "",
        "timeLimit": args.time_limit,
        "costLimit": args.cost_limit,
        "repetitions": args.repetitions,
    }
    result = prepare_run(ROOT, payload, ROOT / "config/console/tasks.yaml", args.mini_root)
    print(json.dumps(result, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
