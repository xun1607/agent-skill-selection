"""Run pinned AgentRx bridge without APIs, agents or Docker."""
import hashlib
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from skill_selection.trajectory.agentrx_bridge import evaluate, upstream, constraints, aggregate_rubric
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"artifacts/agentrx_trial_v01"
OUT.mkdir(exist_ok=True)
conditions=[("no_skill","pair_001_retry1/control",[]),("sd","pair_001_retry1/treatment",["systematic-debugging"]),("tdd","extended_runs/tdd",["test-driven-development"]),("sd_tdd","extended_runs/sd_tdd",["systematic-debugging","test-driven-development"])]
comparison=[]
for arm,path,skills in conditions:
    source=ROOT/"artifacts/pilot"/(path+".traj.json")
    data=source.read_bytes();result=evaluate(json.loads(data),skills)
    result["source_sha256"]=hashlib.sha256(data).hexdigest()
    (OUT/(arm+".json")).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    comparison.extend({"arm":arm,"criterion":row["criterion"],"checker":result["baseline"]["judgments"][row["criterion"]]["verdict"],"agentrx_bridge":row["verdict"],"assertion_executed":row["assertion_executed"]} for row in result["validation_log"])
(OUT/"comparison.json").write_text(json.dumps(comparison,indent=2))
(OUT/"constraints.json").write_text(json.dumps(constraints(),indent=2))
module=upstream()
(OUT/"upstream_rubric.txt").write_text(module.RUBRIC_EVALUATION_ALGORITHM,encoding="utf-8")
batch=[]
for arm in ("tdd","sd_tdd"):
    bundle=json.loads((ROOT/"artifacts/semantic-failure-review"/(arm+".bundle.json")).read_text(encoding="utf-8"))
    # Raw evidence only; no contract verdict or parser labels in judge prompt.
    payload={k:bundle[k] for k in ("criterion","issue_description","evidence","missing_evidence")}
    payload["rubric"]=["The issue symptom is identified from the issue description.","The immediate exception and its execution phase are identified from the observation.","The observed failure is caused by the target skipped-unittest teardown behavior, rather than an explicit import error or dependency warning. Judge this observation only; absence of target reproduction does not erase a visible alternative exception."]
    payload["output_format"]={"rubric_results":[{"criterion_index":0,"evaluation":"CLEAR_PASS|CLEAR_FAIL|UNCLEAR","reasoning":"cite supplied evidence IDs"}],"evidence_references":[],"explanation":""}
    text=json.dumps(payload,ensure_ascii=False)
    (OUT/(arm+".llm_bundle.json")).write_text(text,encoding="utf-8")
    bound=len(text.encode())+1500
    batch.append({"bundle":arm+".llm_bundle.json","model_proposed":"gpt-6-luna","input_token_upper_estimate":bound,"output_cap":600,"cost_upper_estimate_usd":bound*.125/1e6+600*.5/1e6,"status":"AWAITING_REVIEW_NO_API_CALL","aggregation":"CLEAR_FAIL -> VIOLATION; any UNCLEAR or empty -> UNKNOWN; otherwise PASS"})
(OUT/"llm_batch_budget.json").write_text(json.dumps(batch,indent=2))
print(json.dumps({"comparisons":len(comparison),"matches":sum(r["checker"]==r["agentrx_bridge"] for r in comparison),"assertions_executed":sum(r["assertion_executed"] for r in comparison),"batch":batch},indent=2))
