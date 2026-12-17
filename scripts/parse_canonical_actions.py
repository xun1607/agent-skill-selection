"""Offline CLI: parse one mini-swe-agent trajectory into canonical actions."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from skill_selection.trajectory.canonical import parse_file


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trajectory", type=Path)
    parser.add_argument("--run-id", "--arm", dest="arm", required=True,
                        help="Stable run identifier used in event IDs; --arm remains an alias")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = parse_file(args.trajectory, arm=args.arm)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result["diagnostics"], ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
