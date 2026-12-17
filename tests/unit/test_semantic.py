import json
from skill_selection.trajectory.semantic import retrieve, request, verify


def fixture():
    return {"trajectory_format": "mini-swe-agent-1.1", "messages": [{"role": "user", "content": "Fix bug"}]}


def test_missing_evidence_and_independent_rules():
    result = retrieve(fixture())
    assert len(result["bundles"]) == 3
    assert result["bundles"][0]["missing_evidence"]
    assert "rule_based" in result
    assert "rule_based" not in request(result["bundles"][0])["user"]


def test_retrieval_error_is_distinct():
    assert retrieve({})["retrieval_errors"]
    b = retrieve(fixture())["bundles"][0]
    assert verify(b)["verification_error"] == "API_NOT_AUTHORIZED"


def test_reference_validation_and_transport_error():
    b = retrieve(fixture())["bundles"][0]
    response = {"verdict": "PASS", "evidence_references": ["invented"], "explanation": "ok", "missing_evidence": []}
    assert verify(b, lambda _: response)["verification_error"]
    response.update(verdict="UNKNOWN", evidence_references=[])
    assert verify(b, lambda _: json.dumps(response))["semantic_verdict"]["verdict"] == "UNKNOWN"
    assert verify(b, lambda _: "not json")["verification_error"]


def test_excluded_top_level_labels_do_not_enter_prompt():
    raw = fixture(); raw.update(gold_patch="SECRET", evaluator_outcome="SECRET", manual_verdict="SECRET")
    b = retrieve(raw)["bundles"][0]
    assert "SECRET" not in request(b)["user"]
