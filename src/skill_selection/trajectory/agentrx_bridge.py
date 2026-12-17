"""Pinned AgentRx offline bridge. Never executes recorded commands or initializes API clients."""
import ast
import hashlib
import json
from pathlib import Path
import types
from .canonical import parse_trajectory
from .behavioral_checker import check_trajectory

ROOT = Path(__file__).resolve().parents[3]
VENDOR = ROOT / "vendor/AgentRx"
COMMIT = "7a18c79708e7671be15124460f4f7296107c2a55"


def upstream():
    # Execute unchanged upstream AST definitions; omit optional API imports and CLI startup.
    path = VENDOR / "agentrx/invariants/checker.py"
    lock = json.loads((ROOT / "config/agentrx_source_lock.json").read_text())
    assert hashlib.sha256(path.read_bytes()).hexdigest() == lock["files"]["agentrx/invariants/checker.py"]
    tree = ast.parse(path.read_text(encoding="utf-8"))
    body = []
    for node in tree.body:
        if isinstance(node, ast.ImportFrom) and (node.module or "").startswith("agentrx"): continue
        if isinstance(node, ast.Import) and any(a.name.startswith("agentrx") for a in node.names): continue
        if isinstance(node, (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.ClassDef)) and getattr(node,"name","") != "main": body.append(node)
    module = types.ModuleType("agentrx_offline")
    import sys
    sys.modules[module.__name__] = module
    exec(compile(ast.Module(body=body,type_ignores=[]),str(path),"exec"),module.__dict__)
    for name in ("DEBUG", "LOG_VERBOSE", "DEBUG_MATCH", "DEBUG_APPLY", "DEBUG_SUBSTEPS", "DEBUG_TOOL_PARSE", "DEBUG_PY_EXEC", "DEBUG_PY_CAPTURE_STDOUT", "DEBUG_NL_PROMPTS", "DEBUG_INV_DUMP"):
        setattr(module,name,False)
    module.DEBUG_ONLY_ASSERTION = ""
    module.DEBUG_MAX_JSON_CHARS = 4000; module.DEBUG_MAX_TEXT_CHARS = 600
    rubric_path = VENDOR / "agentrx/invariants/static_invariant_generator.py"
    assert hashlib.sha256(rubric_path.read_bytes()).hexdigest() == lock["files"]["agentrx/invariants/static_invariant_generator.py"]
    rubric_tree = ast.parse(rubric_path.read_text(encoding="utf-8"))
    for node in rubric_tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t,ast.Name) and t.id in ("RUBRIC_EVALUATION_ALGORITHM","OUTPUT_FORMAT","NL_CHECK_JUDGE_SYSTEM_PROMPT") for t in node.targets):
            exec(compile(ast.Module(body=[node],type_ignores=[]),str(rubric_path),"exec"),module.__dict__)
    ir_path=VENDOR / "agentrx/ir/trajectory_ir.py"
    assert hashlib.sha256(ir_path.read_bytes()).hexdigest()==lock["files"]["agentrx/ir/trajectory_ir.py"]
    ir_tree=ast.parse(ir_path.read_text(encoding="utf-8"))
    node=next(n for n in ir_tree.body if isinstance(n,ast.FunctionDef) and n.name=="validate_ir")
    module.Event=dict
    exec(compile(ast.Module(body=[node],type_ignores=[]),str(ir_path),"exec"),module.__dict__)
    return module


def adapt(raw):
    canonical = parse_trajectory(raw,arm="trace")
    steps = []
    for event in canonical["events"]:
        if event["event_kind"] != "tool_call": continue
        subs = [{"sub_index":1,"role":"assistant","content":event["command"] or "","tool_call_id":event["tool_call_id"]}]
        result = event["result_message_index"]
        if result is not None:
            message = raw["messages"][result]
            subs.append({"sub_index":2,"role":"tool","content":message.get("content") or "","tool_call_id":event["tool_call_id"],"raw_output":(message.get("extra") or {}).get("raw_output"),"returncode":(message.get("extra") or {}).get("returncode")})
        steps.append({"index":len(steps)+1,"substeps":subs,"event_ref":event["event_id"],"pairing_status":event["pairing_status"],"message_index":event["assistant_message_index"],"call_index":event["call_index"]})
    return {"trajectory_id":"trace","instruction":next((m.get("content","") for m in raw["messages"] if m.get("role")=="user"),""),"steps":steps}


def constraints():
    # Existing contract checks use the current deterministic recognizer; UNKNOWN never enters binary assertions.
    return [{"assertion_name":key,"invariant_type":"behavioral_contract_v0.2","check_type":"python_check","severity":"medium",
             "event_trigger":{"step_index":"*","role_name":"assistant"},
             "python_check":{"function_name":"check_contract","code_lines":["def check_contract(traj, step_pos):",f"    return traj['contract_results']['{key}']['verdict'] == 'PASS'"]}}
            for key in ("SD9.1","TD4.1","TD4.2","TD4.3","TD4.4","SD9.7")]


def evaluate(raw, skills=()):
    module = upstream(); ir = adapt(raw)
    module.validate_ir(ir)
    baseline = check_trajectory(raw,arm="trace",provisioned_skills=list(skills))
    runtime = dict(ir, contract_results=baseline["judgments"])
    verifier = module.AllVerifier.__new__(module.AllVerifier)
    verifier.policy_text=""; verifier.telemetry=[]; verifier.skipped_invariants=[]
    verifier.total_python_checks=0; verifier.total_python_check_errors=0
    rows=[]; violations=[]
    for inv in constraints():
        judgment = baseline["judgments"][inv["assertion_name"]]
        # Apply one trajectory-level contract assertion at the final observed call.
        pos=len(ir["steps"])-1
        if pos < 0:
            rows.append({"criterion":inv["assertion_name"],"verdict":"UNKNOWN","reason":"NO_TOOL_STEPS"}); continue
        guard, reason, matched=verifier._should_check_invariant_with_debug(inv,runtime,pos)
        if judgment["verdict"] not in ("PASS","VIOLATION") or not guard:
            rows.append({"criterion":inv["assertion_name"],"verdict":judgment["verdict"] if guard else "UNKNOWN","reason":judgment["reason_code"] if guard else reason,"assertion_executed":False}); continue
        before=len(verifier.telemetry)
        violation=verifier._check_python_invariant("trace",runtime,pos,inv,matched)
        telemetry=verifier.telemetry[before:]
        verdict="UNKNOWN" if not telemetry or not telemetry[-1].success else "VIOLATION" if violation else "PASS"
        rows.append({"criterion":inv["assertion_name"],"verdict":verdict,"assertion_executed":True})
        if violation: violations.append(violation.to_dict())
    return {"ir":ir,"baseline":baseline,"validation_log":rows,"violations":violations,"telemetry":[t.to_dict() for t in verifier.telemetry],"window":verifier._format_trajectory_window(ir,len(ir["steps"])-1)}


def aggregate_rubric(results):
    """Local override: retain UNCLEAR rather than upstream's empty-rubric PASS."""
    if "CLEAR_FAIL" in results: return "VIOLATION"
    if not results or "UNCLEAR" in results: return "UNKNOWN"
    return "PASS"
