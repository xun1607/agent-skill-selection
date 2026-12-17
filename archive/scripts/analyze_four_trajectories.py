"""Offline four-condition analysis and raw-evidence review bundles."""
import hashlib
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from skill_selection.trajectory.canonical import parse_trajectory
from skill_selection.trajectory.behavioral_checker import check_trajectory, _observation
from skill_selection.trajectory.semantic import CRITERIA, retrieve
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "artifacts/pilot/four_condition_behavior"
OUT.mkdir(exist_ok=True)
conditions = [("no_skill", "pair_001_retry1/control", []), ("sd", "pair_001_retry1/treatment", ["systematic-debugging"]), ("tdd", "extended_runs/tdd", ["test-driven-development"]), ("sd_tdd", "extended_runs/sd_tdd", ["systematic-debugging", "test-driven-development"])]
summary = {}
for arm, relative, skills in conditions:
    source = ROOT / "artifacts/pilot" / (relative + ".traj.json")
    data = source.read_bytes(); raw = json.loads(data); sha = hashlib.sha256(data).hexdigest()
    canonical = parse_trajectory(raw, arm=arm, source_sha256=sha)
    checked = check_trajectory(raw, arm=arm, provisioned_skills=skills)
    for name, result in (("canonical",canonical), ("checker",checked), ("retrieval_original",retrieve(raw,source_hash=sha))):
        (OUT / f"{arm}.{name}.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    evidence = []
    for event in canonical["events"]:
        if event["event_kind"] != "tool_call" or event["pairing_status"] != "paired": continue
        # Broad raw context for review: source reads, searches, mutations and inline Python reproductions.
        command = event.get("command") or ""
        if not any(op in event["contained_operations_ordered"] for op in ("READ_FILE","SEARCH_REPOSITORY","MUTATE_FILE","RUN_FORMAL_TEST")) and "python" not in command: continue
        index = event["result_message_index"]
        code, output, executed = _observation(raw["messages"][index])
        text = "COMMAND:\n" + command + "\nOBSERVATION:\n" + (output or "")
        evidence.append({"id":event["event_id"],"kind":"tool_evidence","text":text,"sha256":hashlib.sha256(text.encode()).hexdigest(),"event_ref":{"tool_call_id":event["tool_call_id"],"result_message_index":index},"returncode":code})
    issue = next(m["content"] for m in raw["messages"] if m.get("role")=="user")
    for criterion, requirement in CRITERIA.items():
        bundle = {"criterion":{"id":criterion,"requirement":requirement},"issue_description":{"text":issue,"ref":"user:first"},"evidence":evidence,"missing_evidence":[],"source_sha256":sha}
        (OUT / f"{arm}.{criterion}.bundle.json").write_text(json.dumps(bundle,ensure_ascii=False,indent=2),encoding="utf-8")
    summary[arm] = {"source":str(source),"sha256":sha,"signals":checked["signals"],"judgments":checked["judgments"],"evidence_count":len(evidence),"evidence_chars":sum(len(e["text"]) for e in evidence),"unpaired":canonical["diagnostics"]["missing"]+canonical["diagnostics"]["ambiguous"]}
(OUT / "summary.json").write_text(json.dumps(summary,indent=2))
for arm, row in summary.items():
 print(arm,{k:v["verdict"] for k,v in row["judgments"].items()},row["signals"],"evidence",row["evidence_count"],row["evidence_chars"])
