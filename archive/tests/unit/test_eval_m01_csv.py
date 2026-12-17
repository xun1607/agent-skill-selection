"""Offline checks for the CSV control report adapter; no container or verifier run."""

import pytest

from skill_selection.evaluation.graders.csv import (
    mapped_ac_results,
    parse_junit,
)


def test_junit_ids_status_and_ac_evidence(tmp_path):
    xml = tmp_path / "junit.xml"
    xml.write_text(
        '<testsuite>'
        '<testcase classname="test_settlement" name="test_ok" time="0.1"/>'
        '<testcase classname="test_acceptance" name="test_param[x]" time="0.2">'
        '<failure message="expected"/></testcase>'
        '<testcase classname="test_acceptance" name="test_skip"><skipped/></testcase>'
        '</testsuite>', encoding="utf-8",
    )
    tests = parse_junit(xml)
    assert [(t["test_id"], t["status"]) for t in tests] == [
        ("test_settlement.py::test_ok", "PASS"),
        ("test_acceptance.py::test_param[x]", "FAIL"),
        ("test_acceptance.py::test_skip", "SKIP"),
    ]
    criteria = [
        {"criterion_id": "A", "mapping": {"test_ids": ["test_settlement.py::test_ok"]}},
        {"criterion_id": "B", "mapping": {"test_ids": ["test_acceptance.py::test_param[x]"]}},
        {"criterion_id": "C", "mapping": {"test_ids": ["test_acceptance.py::missing"]}},
        {"criterion_id": "D", "mapping": {"grader_check_ids": ["supplied_tests_and_sample_unchanged"]}},
    ]
    ac = mapped_ac_results(criteria, tests, True, "junit.xml")
    assert [(item["criterion_id"], item["result"]) for item in ac] == [
        ("A", "PASS"), ("B", "FAIL"), ("C", "UNKNOWN"), ("D", "PASS"),
    ]
    assert ac[1]["observed_evidence"][0]["raw_evidence_ref"] == "junit.xml"


def test_junit_rejects_duplicate_ids(tmp_path):
    xml = tmp_path / "duplicate.xml"
    xml.write_text('<testsuite><testcase classname="test_x" name="a"/>'
                   '<testcase classname="test_x" name="a"/></testsuite>', encoding="utf-8")
    with pytest.raises(ValueError, match="Duplicate"):
        parse_junit(xml)
