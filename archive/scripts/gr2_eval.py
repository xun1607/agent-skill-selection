"""P1 validate-only CLI. No prepare/run/control/model commands are implemented."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from skill_selection.evaluation.contracts import ContractError, check_no_links, validate_files


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, '{"error":"INVALID_ARGUMENTS"}\n')


def main(argv=None):
    parser = _Parser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    validate = sub.add_parser("validate", aliases=["dry-run"])
    validate.add_argument("--root", type=Path, required=True, help="Trusted root for all local input refs")
    validate.add_argument("--task", type=Path, action="append", required=True)
    validate.add_argument("--config", type=Path)
    validate.add_argument("--mode", choices=["draft", "runnable"], default="draft")
    validate.add_argument("--report", type=Path, help="Explicit NEW JSON report under root; parent must exist")
    args = parser.parse_args(argv)
    root = args.root.absolute()
    tasks = [p if p.is_absolute() else root / p for p in args.task]
    config = args.config if args.config is None or args.config.is_absolute() else root / args.config
    result = validate_files(tasks, root=root, config_path=config, mode=args.mode)
    text = json.dumps(result, ensure_ascii=True, indent=2, allow_nan=False) + "\n"
    if args.report:
        target = args.report.absolute() if args.report.is_absolute() else root / args.report
        try:
            check_no_links(root)
            check_no_links(target)
            if not target.resolve().is_relative_to(root.resolve()):
                raise ContractError("REPORT_OUTSIDE_ROOT")
            # Exclusive create: do not replace an existing user report.
            with target.open("x", encoding="utf-8") as handle:
                handle.write(text)
        except (OSError, ContractError):
            print('{"error":"REPORT_WRITE_REFUSED"}', file=sys.stderr)
            return 2
    else:
        print(text, end="")
    return 0 if result["validation_passed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
