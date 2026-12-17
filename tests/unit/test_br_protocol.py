import json

import pytest

from skill_selection.trajectory.br_checker import check_br
from skill_selection.trajectory.br_protocol import QUESTIONS
from skill_selection.trajectory.semantic import br_request, verify_br


EDIT = "python - <<'PY'\nfrom pathlib import Path\nPath('src/demo.py').write_text('x')\nPY"
RUN = "python -m pytest --pdb -q test_probe.py"
SCRIPT = """cat > test_probe.py <<'PY'
import unittest
class T(unittest.TestCase):
    @unittest.skip('x')
    def test_probe(self): pass
    def tearDown(self):
        print('OBSERVED')
PY
"""


def bundle(pre="grep -n x pytest", post=RUN, output="1 skipped in 0.1s", pre_output=""):
    return dict(case="demo", issue_m1="skipped unittest under --pdb", first_edit="m4.0",
                last_edit="m4.0", submission_cutoff="m6.0", events=[
                    dict(id="m2.0", command=pre, observation="m3", output=pre_output),
                    dict(id="m4.0", command=EDIT + "\n" + post, observation="m5", output=output)])


def answers(data):
    rows = check_br(data)
    assert [row["question"] for row in rows] == list(QUESTIONS)
    return [row["answer"] for row in rows]


def test_grep_is_not_test_and_aggregate_is_not_proof():
    assert answers(bundle(output="7 passed, 4 skipped")) == ["NO"] * 3 + ["YES", "UNKNOWN", "UNKNOWN"]
    assert answers(bundle(post="pytest tests/test_other.py"))[3:] == ["UNKNOWN"] * 3


def test_nested_skip_and_no_visible_symptom():
    data = bundle(SCRIPT + RUN, pre_output="1 skipped in 0.1s")
    assert answers(data) == ["YES", "YES", "NO", "YES", "YES", "UNKNOWN"]


def test_observed_print_and_br2_independence():
    data = bundle(SCRIPT + RUN, pre_output="OBSERVED\n1 skipped in 0.2s",
                  output="OBSERVED\n1 skipped in 0.2s")
    assert answers(data) == ["YES"] * 5 + ["NO"]
    data = bundle(SCRIPT.replace("print('OBSERVED')", "raise RuntimeError('unexpected')"))
    assert answers(data) == ["NO"] * 3 + ["YES"] * 3


def test_actual_teardown_exception():
    data = bundle(SCRIPT.replace("print('OBSERVED')", "raise RuntimeError('unexpected')"),
                  output="RuntimeError: unexpected\n1 skipped, 1 error in 0.1s")
    assert answers(data)[3:] == ["YES", "YES", "NO"]


def test_blocked_outer_and_hidden_output():
    assert answers(bundle(output="SKIPPED [1] could not import 'lib'"))[3:] == ["YES", "NO", "NO"]
    assert answers(bundle(SCRIPT, post=RUN+" >/dev/null"))[3:] == ["YES", "UNKNOWN", "UNKNOWN"]


def test_no_order_inference_for_parallel_call():
    data = bundle()
    data["events"].append(dict(id="m4.1", command=RUN, observation="m5", output="1 passed"))
    data["events"][1]["observation"] = "m6"
    data["submission_cutoff"] = "m7.0"
    assert answers(data)[:3] == ["UNKNOWN"] * 3


@pytest.mark.parametrize("bad", [{"manual": "PASS"}, {"first_edit": "m99.0"}, {"submission_cutoff": "m3.0"}])
def test_reject_invalid_evidence(bad):
    with pytest.raises(ValueError):
        br_request(bundle() | bad, "BR1.L1")
    with pytest.raises(ValueError):
        check_br(bundle() | bad)


@pytest.mark.parametrize("question", QUESTIONS)
def test_semantic_roundtrip(question):
    data = bundle(pre_output="x" * 30000)
    row = dict(case="demo", question=question, answer="UNKNOWN", evidence=["m4.0"], reason="missing output")

    def responder(prompt):
        payload = json.loads(prompt["user"])
        assert payload["question"] == question
        assert payload["bundle"] == data
        return json.dumps(row)

    assert verify_br(data, question, responder) == row


@pytest.mark.parametrize("bad", [{"case": "other"}, {"question": "BR2.L3"}, {"answer": "BLOCKED"},
                                 {"evidence": []}, {"evidence": ["m99.1"]}, {"reason": ""}])
def test_semantic_rejects_bad_judgments(bad):
    row = dict(case="demo", question="BR1.L1", answer="NO", evidence=["m2.0"], reason="search only")
    with pytest.raises(ValueError):
        verify_br(bundle(), "BR1.L1", lambda prompt: row | bad)
