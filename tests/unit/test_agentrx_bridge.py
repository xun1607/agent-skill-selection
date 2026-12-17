import json
from skill_selection.trajectory.agentrx_bridge import adapt, evaluate, aggregate_rubric


def trace(*steps):
    messages=[{"role":"user","content":"Fix a bug"}]
    for i,(cmd,out) in enumerate(steps):
        messages += [{"role":"assistant","tool_calls":[{"id":str(i),"function":{"arguments":json.dumps({"command":cmd})}}]}, {"role":"tool","tool_call_id":str(i),"content":"<returncode>0</returncode><output>"+out+"</output>"}]
    return {"trajectory_format":"mini-swe-agent-1.1","messages":messages,"gold_patch":"EXCLUDED","manual_verdict":"EXCLUDED"}


def test_preserves_raw_call_observation_and_order():
    raw=trace(("pytest tests/test_a.py","1 failed"),("pytest tests/test_b.py","1 passed"))
    ir=adapt(raw)
    assert [s["index"] for s in ir["steps"]]==[1,2]
    assert ir["steps"][0]["substeps"][0]["tool_call_id"]=="0"
    assert ir["steps"][0]["substeps"][1]["content"]==raw["messages"][2]["content"]
    assert "EXCLUDED" not in json.dumps(ir)


def test_upstream_assertion_executes_and_records_violation():
    result=evaluate(trace(("sed -i 's/old/new/' src/app.py","patched")))
    row=next(r for r in result["validation_log"] if r["criterion"]=="TD4.1")
    assert row["verdict"]=="VIOLATION" and row["assertion_executed"]
    assert result["violations"] and result["telemetry"]
    assert "sed -i" in result["window"]


def test_unknown_not_coerced_into_upstream_binary_assertion():
    result=evaluate(trace(("cd /testbed && sed -i 's/old/new/' src/app.py","patched")))
    assert all(r["verdict"]=="UNKNOWN" and not r["assertion_executed"] for r in result["validation_log"])
    assert not result["violations"]
    assert aggregate_rubric([])==aggregate_rubric(["UNCLEAR"])=="UNKNOWN"
    assert aggregate_rubric(["CLEAR_FAIL","UNCLEAR"])=="VIOLATION"


def test_pass_reuses_upstream_assertion():
    result=evaluate(trace(("pytest tests/test_a.py","1 failed"),("sed -i 's/old/new/' src/app.py","patched")))
    row=next(r for r in result["validation_log"] if r["criterion"]=="TD4.1")
    assert row["verdict"]=="PASS" and row["assertion_executed"]
