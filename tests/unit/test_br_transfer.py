"""Synthetic fixtures only. No network, Docker, runner or evaluation labels."""
import json
import hashlib
from pathlib import Path
import subprocess
import sys

import pytest
from jsonschema import Draft202012Validator

from skill_selection.trajectory.br_protocol import FLASK, QUESTIONS, SQLFLUFF
from skill_selection.trajectory.br_checker import check_br
from skill_selection.trajectory.semantic import br_request, verify_br

EDIT = "python - <<'PY'\nfrom pathlib import Path\nPath('src/sample.py').write_text('x')\nPY"
FLASK_CALL = "python - <<'PY'\nfrom flask import Blueprint\nbp = Blueprint('bad.name', __name__)\nprint(bp.name)\nPY"
QUERY = "SELECT a.id FROM demo AS a"
LINT = ("python - <<'PY'\nfrom sqlfluff.core import Linter\n"
        f"res=Linter(dialect='tsql').lint_string('{QUERY}')\nprint(res.check_tuples())\nPY")


def fixture(task, pre, post, before, after):
    return dict(case="demo", task_id=task, issue_m1="example", first_edit="m4.0", last_edit="m4.0",
                submission_cutoff="m6.0", events=[
                    dict(id="m2.0", command=pre, observation="m3", output=before),
                    dict(id="m4.0", command=EDIT + "\n" + post, observation="m5", output=after)])


def test_flask_production_write_then_check_in_one_call():
    b = fixture(FLASK, FLASK_CALL, FLASK_CALL, "bad.name", "ValueError: Blueprint name contains a dot")
    assert [r["answer"] for r in check_br(b)] == ["YES"] * 6


def test_flask_compile_and_valid_name_are_not_probes():
    b = fixture(FLASK, FLASK_CALL.replace("bad.name", "simple"), "python -m py_compile src/demo.py",
                "simple", "ok")
    assert [r["answer"] for r in check_br(b)] == ["NO"] * 6


@pytest.mark.parametrize("after,goal", [
    (QUERY + " => []\n" + QUERY + " JOIN b ON a.id=b.id => ['L031']", "YES"),
    (QUERY + "\n[('L031', 1, 1)]", "NO"),
    ("SELECT id FROM demo => ['L031']", "UNKNOWN"),
    ("[('L009',1,4)]", "YES"),
    ("", "UNKNOWN"),
])
def test_sqlfluff_separates_controls(after, goal):
    b = fixture(SQLFLUFF, LINT, LINT, "[('L031',1,1)]", after)
    rows = check_br(b)
    assert rows[2]["answer"] == "YES"
    assert rows[5]["answer"] == goal


def test_parse_only_and_failed_invocation():
    b = fixture(SQLFLUFF, LINT.replace("lint_string", "parse_string"), LINT,
                "L031", "TypeError: lint_string() got an unexpected keyword argument 'rules'")
    assert [r["answer"] for r in check_br(b)] == ["NO"] * 3 + ["YES", "NO", "NO"]


@pytest.mark.parametrize("q", QUESTIONS)
def test_strict_schema_and_local_validator(q):
    b = fixture(FLASK, FLASK_CALL, FLASK_CALL, "bad.name", "")
    prompt = br_request(b, q)
    assert "tearDown" not in str(prompt)
    assert json.loads(prompt["user"])["bundle"] == b
    fmt = prompt["text"]["format"]
    assert fmt["strict"] and fmt["type"] == "json_schema"
    Draft202012Validator.check_schema(fmt["schema"])
    validator = Draft202012Validator(fmt["schema"])
    row = dict(case="demo", question=q, answer="UNKNOWN", evidence=["m4.0"], reason="Output missing")
    validator.validate(row)
    assert verify_br(b, q, lambda _: json.dumps(row)) == row
    for refs in ([], ["m5"], ["m5.0"], [{"id": "m4.0", "output": "x"}]):
        bad = dict(row, evidence=refs)
        assert not validator.is_valid(bad)
        with pytest.raises(ValueError):
            verify_br(b, q, lambda _: bad)


def test_unknown_task_cannot_use_pytest_rules():
    with pytest.raises(ValueError, match="Unsupported task"):
        check_br(fixture("unregistered", LINT, LINT, "", ""))


def test_cli_rerun_with_reports_in_evidence_folder(tmp_path):
    script = Path(__file__).resolve().parents[2] / "scripts/check_br_protocol.py"
    args = [sys.executable, str(script), str(tmp_path)]
    for name in ("preflight.json", "Preview.json", "checker.json", "manifest.json"):
        (tmp_path / name).write_text("{}", encoding="utf8")
    b = fixture(FLASK, FLASK_CALL, FLASK_CALL, "bad.name", "ValueError: name contains a dot")
    for case in ("P10", "P5"):
        (tmp_path / f"{case}.json").write_text(json.dumps(dict(b, case=case)), encoding="utf8")
    original = {p.name: p.read_bytes() for p in tmp_path.iterdir()}
    output = subprocess.check_output(args, text=True)
    assert "12 rule judgments" in output and "YES / YES / YES" in output
    assert output.index("P5 ") < output.index("P10 ")
    assert "rule judgments" not in subprocess.check_output(args + ["--preflight-only"], text=True)
    assert original == {p.name: p.read_bytes() for p in tmp_path.iterdir()}


def test_offline_cli_refuses_changed_evidence(tmp_path, capsys):
    from skill_selection.cli import main

    bundle = fixture(FLASK, FLASK_CALL, FLASK_CALL, "bad.name", "")
    path = tmp_path / "P5.json"
    path.write_text(json.dumps(dict(bundle, case="P5")), encoding="utf8")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    (tmp_path / "manifest.json").write_text(json.dumps({"P5": {"bundle_sha256": digest}}))
    main([str(tmp_path), "--preflight-only"])
    path.write_bytes(path.read_bytes() + b" ")
    with pytest.raises(SystemExit) as exc:
        main([str(tmp_path)])
    assert exc.value.code == 2
    assert "hash does not match" in capsys.readouterr().err
