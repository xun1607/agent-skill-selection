"""Offline only: check BR compatibility, optionally export deterministic judgments."""
import argparse
import hashlib
import json
from pathlib import Path
import re

from .trajectory.br_protocol import PYTEST, QUESTIONS, validate_bundle
from .trajectory.br_checker import check_br
from .trajectory.semantic import br_request


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--preflight-only", action="store_true", help="Validate inputs without running the checker")
    mode.add_argument("--checker-output", type=Path, help="Also write the judgments to a new JSON file")
    args = parser.parse_args(argv)
    if not args.folder.is_dir():
        parser.error(f"Folder not found: {args.folder}")
    cases = {}
    manifest = args.folder / "manifest.json"
    try:
        expected = json.loads(manifest.read_bytes()) if manifest.is_file() else {}
    except ValueError as exc:
        parser.error(f"{manifest}: {exc}")
    if not isinstance(expected, dict) or any(not isinstance(item, dict) for item in expected.values()):
        parser.error(f"Invalid manifest: {manifest}")
    # Windows glob("P*.json") also returns preflight.json.
    paths = [p for p in args.folder.iterdir() if p.is_file() and re.fullmatch(r"P[0-9]+\.json", p.name)]
    for path in sorted(paths, key=lambda p: int(p.stem[1:])):
        try:
            data = path.read_bytes()
            bundle = json.loads(data)
            validate_bundle(bundle)
        except ValueError as exc:
            parser.error(f"{path}: {exc}")
        case = bundle["case"]
        if case in cases or case != path.stem:
            parser.error(f"Invalid or duplicate case: {path}")
        if expected and expected.get(case, {}).get("bundle_sha256") != hashlib.sha256(data).hexdigest():
            parser.error(f"{path}: evidence hash does not match manifest")
        for question in QUESTIONS:
            payload = json.loads(br_request(bundle, question)["user"])
            if payload["bundle"] != bundle or payload["question"] != question:
                raise ValueError("Prompt does not preserve evidence")
        cases[case] = bundle
    if not cases:
        parser.error(f"No numbered evidence files (e.g. P5.json) in {args.folder}")
    if expected and set(expected) != set(cases):
        parser.error("Case IDs do not match manifest")
    print(f"{len(cases)} cases, {sum(len(b['events']) for b in cases.values())} events, "
          f"{len(cases)*len(QUESTIONS)} prompts validated offline. No model calls.")
    if args.preflight_only:
        return
    rows = []
    print("Behavioral Checker | L1 / L2 / L3")
    print(f"{'Case':<7} {'Task':<30} {'BR1':<25} BR2")
    for bundle in cases.values():
        result = check_br(bundle)
        rows.extend(result)
        answers = {r["question"]: r["answer"] for r in result}
        groups = [" / ".join(answers[f"BR{br}.L{level}"] for level in (1, 2, 3)) for br in (1, 2)]
        print(f"{bundle['case']:<7} {bundle.get('task_id', PYTEST):<30} {groups[0]:<25} {groups[1]}")
    if args.checker_output:
        if args.checker_output.exists():
            parser.error(f"Output already exists: {args.checker_output}. Choose a new filename.")
        with args.checker_output.open("x", encoding="utf8") as f:
            json.dump(rows, f, ensure_ascii=False, indent=2)
        print(f"{len(rows)} rule judgments written to {args.checker_output}")
    else:
        print(f"{len(rows)} rule judgments. Display only; no files written.")


if __name__ == "__main__":
    main()
