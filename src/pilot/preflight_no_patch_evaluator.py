"""Run SWE-bench's evaluator without applying any model patch for one pinned task."""

import json
import os
import uuid
from pathlib import Path

import pyarrow.parquet as pq
from swebench.harness.constants import LOG_REPORT, RUN_EVALUATION_LOG_DIR
from swebench.harness.run_evaluation import run_instances


DATASET_REVISION = "78f471bf655a3137b2e8a75af1501690ec009ec3"
COLUMNS = [
    "instance_id",
    "image",
    "repo",
    "version",
    "FAIL_TO_PASS",
    "PASS_TO_PASS",
    "log_parser",
    "eval_type",
    "eval_script",
]


def main() -> None:
    pilot_dir = Path(__file__).resolve().parent
    design = json.loads((pilot_dir / "experiment_config.json").read_text(encoding="utf-8"))
    instance_id = design["task"]["instance_id"]
    parquet_path = (
        Path.home()
        / ".cache"
        / "huggingface"
        / "hub"
        / "datasets--SWE-bench--SWE-bench_Verified"
        / "snapshots"
        / DATASET_REVISION
        / "data"
        / "test-00000-of-00001.parquet"
    )
    if not parquet_path.is_file():
        raise FileNotFoundError(f"Pinned dataset snapshot not found: {parquet_path}")

    # Project only evaluator inputs. The gold patch, test_patch, hints, and
    # problem_statement columns are not loaded by this script.
    rows = pq.read_table(parquet_path, columns=COLUMNS).to_pylist()
    matches = [row for row in rows if row["instance_id"] == instance_id]
    if len(matches) != 1:
        raise RuntimeError(f"Expected one row for {instance_id}; found {len(matches)}")
    instance = matches[0]
    if instance["image"].removeprefix("docker.io/") != design["task"]["image"]["name"].removeprefix("docker.io/"):
        raise RuntimeError("Dataset image differs from the inspected image")

    output_dir = (pilot_dir.parent.parent / "artifacts" / "pilot" / "evaluator_preflight").resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    os.chdir(output_dir)
    run_id = f"pytest7236_no_patch_{uuid.uuid4().hex[:8]}"
    prediction = {
        "instance_id": instance_id,
        "model_name_or_path": "no_patch_control",
        "model_patch": "",
    }

    print(f"Dataset revision: {DATASET_REVISION}")
    print(f"Image: {instance['image']}")
    print(f"Run ID: {run_id}")
    print("Running evaluator with skip_patch=True; no model patch is applied.")
    run_instances({instance_id: prediction}, [instance], 1, run_id, 1800, skip_patch=True)

    report_path = (RUN_EVALUATION_LOG_DIR / run_id / "no_patch_control" / instance_id / LOG_REPORT).resolve()
    if not report_path.is_file():
        raise RuntimeError(f"Evaluator did not write a report; inspect logs under {report_path.parent}")
    result = json.loads(report_path.read_text(encoding="utf-8"))[instance_id]
    print(f"Report: {report_path}")
    print(f"Resolved without model patch: {result['resolved']}")
    print(f"Infrastructure failure flag: {result.get('infra_failure', False)}")
    for group in ("FAIL_TO_PASS", "PASS_TO_PASS"):
        group_result = result.get("tests_status", {}).get(group, {})
        print(f"{group}: {len(group_result.get('success', []))} pass, {len(group_result.get('failure', []))} fail")
    if "tests_status" not in result:
        raise RuntimeError("No parsed test status; evaluator control is inconclusive")


if __name__ == "__main__":
    main()
