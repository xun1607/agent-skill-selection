"""Run the pinned SWE-bench gold positive control without displaying the patch."""

import json
import os
import uuid
from pathlib import Path

from swebench.harness.constants import LOG_REPORT, RUN_EVALUATION_LOG_DIR
from swebench.harness.run_evaluation import main as run_evaluation


DATASET_REVISION = "78f471bf655a3137b2e8a75af1501690ec009ec3"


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

    output_dir = (pilot_dir.parent.parent / "artifacts" / "pilot" / "evaluator_preflight").resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    os.chdir(output_dir)
    run_id = f"pytest7236_gold_{uuid.uuid4().hex[:8]}"

    print(f"Dataset revision: {DATASET_REVISION}")
    print(f"Run ID: {run_id}")
    print("The evaluator will load and apply the gold patch internally; this script does not print it.")
    run_evaluation(
        dataset_name=str(parquet_path),
        split="test",
        instance_ids=[instance_id],
        predictions_path="gold",
        max_workers=1,
        open_file_limit=4096,
        run_id=run_id,
        timeout=1800,
        rewrite_reports=False,
        modal=False,
        report_dir=str(output_dir),
    )

    report_path = (RUN_EVALUATION_LOG_DIR / run_id / "gold" / instance_id / LOG_REPORT).resolve()
    if not report_path.is_file():
        raise RuntimeError(f"Evaluator did not write a report; inspect logs under {report_path.parent}")
    result = json.loads(report_path.read_text(encoding="utf-8"))[instance_id]
    print(f"Report: {report_path}")
    print(f"Resolved with gold patch: {result['resolved']}")
    print(f"Infrastructure failure flag: {result.get('infra_failure', False)}")
    for group in ("FAIL_TO_PASS", "PASS_TO_PASS"):
        group_result = result.get("tests_status", {}).get(group, {})
        print(f"{group}: {len(group_result.get('success', []))} pass, {len(group_result.get('failure', []))} fail")
    if "tests_status" not in result:
        raise RuntimeError("No parsed test status; evaluator positive control is inconclusive")


if __name__ == "__main__":
    main()
