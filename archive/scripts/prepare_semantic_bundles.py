"""Export at most six offline review bundles from explicitly selected trajectories."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from skill_selection.trajectory.semantic import retrieve, request


def main():
    p = argparse.ArgumentParser()
    p.add_argument("trajectories", nargs="+", type=Path)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    rows = []
    for source in args.trajectories:
        data = source.read_bytes()
        extracted = retrieve(json.loads(data), source_hash=hashlib.sha256(data).hexdigest())
        if extracted["retrieval_errors"]:
            rows.append({"source": str(source), "retrieval_errors": extracted["retrieval_errors"]})
            continue
        for bundle in extracted["bundles"]:
            if sum("bundle" in row for row in rows) >= 6: break
            name = f"bundle_{sum('bundle' in row for row in rows)+1:02}.json"
            (args.output / name).write_text(json.dumps(bundle, ensure_ascii=False, indent=2), encoding="utf-8")
            prompt = request(bundle)
            chars = len(prompt["system"]) + len(prompt["user"])
            rows.append({"source": str(source), "bundle": name, "criterion": bundle["criterion"]["id"],
                         "rule_based": extracted["rule_based"]["judgments"],
                         "estimated_input_tokens_range": [chars // 4, chars],
                         "output_token_cap_proposed": 600, "sufficiency": bundle["sufficiency_review"]})
    (args.output / "review_index.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"bundles": sum("bundle" in row for row in rows), "output": str(args.output)}))

if __name__ == "__main__": main()
