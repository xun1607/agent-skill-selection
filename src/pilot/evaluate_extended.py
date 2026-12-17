"""Evaluate submitted extended-pilot patches, never invoke coding agents."""
import hashlib
import importlib.metadata
import inspect
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import swebench.harness.run_evaluation as evaluator

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "artifacts/pilot/extended_runs"
INSTANCE = "pytest-dev__pytest-7236"

def main():
    old = json.loads((ROOT / "artifacts/pilot/pair_001_retry1/prediction_provenance.json").read_text())["evaluator"]
    digest = hashlib.sha256(Path(inspect.getfile(evaluator)).read_bytes()).hexdigest()
    assert importlib.metadata.version("swebench") == old["package_version"]
    assert digest == old["run_evaluation_sha256"]
    dataset = Path.home() / ".cache/huggingface/hub/datasets--SWE-bench--SWE-bench_Verified/snapshots/78f471bf655a3137b2e8a75af1501690ec009ec3/data/test-00000-of-00001.parquet"
    assert dataset.is_file()
    os.environ["HF_DATASETS_OFFLINE"] = "1"
    os.environ["HF_DATASETS_CACHE"] = str(ROOT / "artifacts/hf_datasets_cache")
    os.environ["PYTHONIOENCODING"] = "utf-8"
    for arm in ("tdd", "sd_tdd"):
        trajectory = json.loads((OUT / f"{arm}.traj.json").read_text())
        patch = trajectory["info"]["submission"]
        assert trajectory["info"]["exit_status"] == "Submitted" and patch.startswith("diff --git")
        model = "openai/gpt-5.4-mini_" + arm
        run_id = "pilot_extended_" + arm
        prediction = [{"instance_id": INSTANCE, "model_name_or_path": model, "model_patch": patch}]
        prediction_path = OUT / f"{arm}.prediction.json"
        if prediction_path.exists(): assert json.loads(prediction_path.read_text()) == prediction
        else: prediction_path.write_text(json.dumps(prediction, indent=2))
        report_path = OUT / "logs/run_evaluation" / run_id / model.replace("/", "__") / INSTANCE / "report.json"
        metadata_path = OUT / f"{arm}.evaluation_provenance.json"
        if report_path.exists():
            assert metadata_path.exists(), "Existing report has no provenance"
            meta = json.loads(metadata_path.read_text())
            assert meta["patch_sha256"] == hashlib.sha256(patch.encode()).hexdigest()
            assert meta["evaluator_sha256"] == digest
            report = json.loads(report_path.read_text())[INSTANCE]
            assert report.get("tests_status") and not report.get("infra_failure", False)
            print(arm, "reused", flush=True)
            continue
        command = [sys.executable, "-X", "utf8", "-m", "swebench.harness.run_evaluation", "--dataset_name", str(dataset), "--predictions_path", str(prediction_path), "--max_workers", "1", "--run_id", run_id, "--instance_ids", INSTANCE, "--timeout", "1800"]
        metadata = {"patch_sha256": hashlib.sha256(patch.encode()).hexdigest(), "evaluator_sha256": digest, "evaluator_version": old["package_version"], "dataset": str(dataset), "command": command}
        metadata_path.write_text(json.dumps(metadata, indent=2))
        started = time.monotonic()
        with (OUT / f"{arm}.evaluator.console.log").open("w", encoding="utf-8") as log:
            result = subprocess.run(command, cwd=OUT, stdout=log, stderr=subprocess.STDOUT)
        metadata.update(exit_code=result.returncode, elapsed_seconds=time.monotonic()-started)
        metadata_path.write_text(json.dumps(metadata, indent=2))
        print(arm, metadata, flush=True)
        if result.returncode: raise RuntimeError("Evaluator failed; inspect console log")

if __name__ == "__main__": main()
