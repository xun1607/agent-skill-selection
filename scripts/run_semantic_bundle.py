"""One explicitly authorized semantic API request; no retries."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from skill_selection.trajectory.br_protocol import QUESTIONS
from skill_selection.trajectory.semantic import br_request, request, verify, verify_br


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--br-question", choices=QUESTIONS)
    parser.add_argument("--dry-run", action="store_true", help="Validate and save the prompt without API access")
    args = parser.parse_args()
    bundle = json.loads(args.bundle.read_text(encoding="utf-8"))
    if args.br_question:
        prompt = br_request(bundle, args.br_question)
    else:
        prompt = request(bundle)
        prompt["user"] += "\nReturn the requested result as JSON."
    # UTF-8 byte count is a conservative token bound for this text request.
    token_bound = len(json.dumps(prompt, ensure_ascii=False).encode("utf-8")) + 1000
    bound_cost = token_bound * 0.10 / 1e6 + 600 * 0.50 / 1e6
    if bound_cost > 1: raise ValueError("Request exceeds approved $1 budget")
    if args.output.exists(): raise FileExistsError(args.output)
    args.output.mkdir(parents=True)
    (args.output / "input.json").write_text(json.dumps(prompt, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.dry_run:
        print(f"Dry run only: {args.output / 'input.json'}")
        return
    from openai import OpenAI
    metadata = {"model_requested": "gpt-6-luna", "bundle_sha256": hashlib.sha256(args.bundle.read_bytes()).hexdigest(),
                "started_at": datetime.now(timezone.utc).isoformat(), "budget_usd": 1,
                "request_upper_estimate_usd": bound_cost, "max_output_tokens": 600, "max_retries": 0}
    def responder(prompt):
        response = OpenAI(max_retries=0, timeout=90).responses.create(
            model="gpt-6-luna", instructions=prompt["system"], input=prompt["user"],
            reasoning={"effort": "none"}, max_output_tokens=600, store=False,
            **({"text": prompt["text"]} if args.br_question else {}))
        raw = response.model_dump(mode="json")
        (args.output / "response.json").write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")
        metadata["status"] = response.status
        metadata["usage"] = response.usage.model_dump() if response.usage else None
        if response.usage:
            metadata["estimated_cost_usd"] = response.usage.input_tokens * .10 / 1e6 + response.usage.output_tokens * .50 / 1e6
        if response.status != "completed": raise ValueError("Incomplete response: " + response.status)
        return response.output_text
    if args.br_question:
        metadata["question"] = args.br_question
        try:
            result = verify_br(bundle, args.br_question, responder)
        except Exception as exc:
            metadata["verification_error"] = f"{type(exc).__name__}: {exc}"
            (args.output / "result.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
            raise
    else:
        result = verify(bundle, responder)
    metadata["result"] = result
    (args.output / "result.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(metadata, ensure_ascii=False, indent=2))

if __name__ == "__main__": main()
