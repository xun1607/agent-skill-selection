"""Extract unchanged model submissions for separate pinned evaluator runs."""

import hashlib
import importlib.metadata
import inspect
import json
from pathlib import Path

import swebench.harness.run_evaluation as evaluator_module


def main() -> None:
    root = Path(__file__).resolve().parents[2] / "artifacts" / "pilot" / "pair_001_retry1"
    instance_id = "pytest-dev__pytest-7236"
    evidence = {}
    for arm in ("control", "treatment"):
        trajectory_path = root / f"{arm}.traj.json"
        prediction_path = root / f"{arm}.prediction.json"
        if prediction_path.exists():
            raise FileExistsError(prediction_path)
        trajectory = json.loads(trajectory_path.read_text(encoding="utf-8"))
        info = trajectory["info"]
        patch = info.get("submission", "")
        if info.get("exit_status") != "Submitted" or not isinstance(patch, str) or not patch.startswith("diff --git "):
            raise RuntimeError(f"{arm} has no submitted unified diff")
        prediction = [{
            "instance_id": instance_id,
            "model_name_or_path": f"openai/gpt-5.4-mini_{arm}",
            "model_patch": patch,
        }]
        prediction_path.write_text(json.dumps(prediction, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        evidence[arm] = {
            "trajectory": str(trajectory_path),
            "prediction": str(prediction_path),
            "patch_bytes_utf8": len(patch.encode("utf-8")),
            "patch_sha256": hashlib.sha256(patch.encode("utf-8")).hexdigest(),
            "api_calls": info["model_stats"]["api_calls"],
            "model_cost_usd": info["model_stats"]["instance_cost"],
            "exit_status": info["exit_status"],
        }

    evaluator_path = Path(inspect.getfile(evaluator_module))
    evidence["evaluator"] = {
        "package_version": importlib.metadata.version("swebench"),
        "run_evaluation_path": str(evaluator_path),
        "run_evaluation_sha256": hashlib.sha256(evaluator_path.read_bytes()).hexdigest(),
    }
    (root / "prediction_provenance.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(evidence, indent=2))


if __name__ == "__main__":
    main()
