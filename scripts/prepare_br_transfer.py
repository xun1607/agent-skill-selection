"""Build label-free evidence for the two historical SWE-bench Lite pairs, offline."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from skill_selection.trajectory.br_protocol import FLASK, SQLFLUFF, validate_bundle
from skill_selection.trajectory.canonical import _split_shell
from skill_selection.trajectory.evidence import _source_edit

# Reviewed production-write anchors. No behavioral verdicts or evaluator outputs.
CASES = {
    "P5": (FLASK, "flask_no_skill", "m12.0", "m12.0"),
    "P6": (FLASK, "flask_skill", "m8.0", "m8.0"),
    "P7": (SQLFLUFF, "sqlfluff_no_skill", "m18.0", "m18.0"),
    "P8": (SQLFLUFF, "sqlfluff_skill", "m10.0", "m36.0"),
}


def extract(messages, case):
    task, _, first, last = CASES[case]
    content = messages[1]["content"]
    if "<pr_description>" not in content or "</pr_description>" not in content:
        raise ValueError("Missing issue")
    issue = content.split("<pr_description>", 1)[1].split("</pr_description>", 1)[0].strip()
    outputs = {}
    for j, msg in enumerate(messages):
        if msg["role"] == "tool":
            key = msg["tool_call_id"]
            if not key or key in outputs:
                raise ValueError("Ambiguous tool output")
            outputs[key] = (j, msg["content"])
    events, edits = [], []
    for i, msg in enumerate(messages):
        for k, call in enumerate(msg.get("tool_calls") or []):
            command = json.loads(call["function"]["arguments"])["command"]
            ref = f"m{i}.{k}"
            if "COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT" in command:
                if not edits or (edits[0], edits[-1]) != (first, last):
                    raise ValueError(f"{case}: source edits differ from reviewed anchors")
                bundle = dict(case=case, task_id=task, issue_m1=issue, first_edit=first,
                              last_edit=last, submission_cutoff=ref, events=events)
                validate_bundle(bundle)
                return bundle
            j, output = outputs.pop(call["id"])
            if any(_source_edit(part) for part in _split_shell(command)):
                edits.append(ref)
            events.append(dict(id=ref, command=command, observation=f"m{j}", output=output))
    raise ValueError("Missing submission cutoff")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    files, manifest, issues = {}, {}, {}
    for case, (task, stem, _, _) in CASES.items():
        source = args.source / (stem + ".traj.json")
        raw = source.read_bytes()
        bundle = extract(json.loads(raw)["messages"], case)
        if issues.setdefault(task, bundle["issue_m1"]) != bundle["issue_m1"]:
            raise ValueError("Issue differs within a pair")
        data = json.dumps(bundle, ensure_ascii=False, indent=2).encode()
        files[case] = data
        manifest[case] = dict(source=source.name, source_sha256=hashlib.sha256(raw).hexdigest(),
                              bundle_sha256=hashlib.sha256(data).hexdigest(), events=len(bundle["events"]))
    args.destination.mkdir(parents=True, exist_ok=False)
    for case, data in files.items():
        (args.destination / (case + ".json")).write_bytes(data)
    (args.destination / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
