"""Run Behavioral Checker v0.1 on an existing pilot pair (read-only inputs)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from skill_selection.trajectory.behavioral_checker import check_file  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--control", type=Path, required=True)
    parser.add_argument("--treatment", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = {"checker_version": "0.1", "inputs": {}, "arms": {}}
    for arm, path, skills in (("control", args.control, []),
                              ("treatment", args.treatment, ["systematic-debugging"])):
        if not path.is_file():
            parser.error(f"missing {arm} trajectory: {path}")
        checked = check_file(path, arm=arm, provisioned_skills=skills)
        result["inputs"][arm] = {"path": str(path), "sha256": checked["source_sha256"]}
        result["arms"][arm] = checked
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(args.output)


if __name__ == "__main__":
    main()
