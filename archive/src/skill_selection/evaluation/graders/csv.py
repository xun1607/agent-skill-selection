"""M01 CSV control extraction and per-test collection, using unchanged PoC tests."""
from __future__ import annotations

import ast
from pathlib import Path
import xml.etree.ElementTree as ET


def reference_literal(test_source: Path) -> str:
    """Extract the existing positive-control literal without importing/running the test."""
    tree = ast.parse(test_source.read_text(encoding="utf-8"))
    matches = []
    for node in tree.body:
        if not isinstance(node, ast.FunctionDef) or node.name != "test_verifier_accepts_a_correct_implementation":
            continue
        for item in ast.walk(node):
            if not isinstance(item, ast.Call) or not isinstance(item.func, ast.Attribute):
                continue
            if item.func.attr != "write_text" or not item.args:
                continue
            first = item.args[0]
            if (isinstance(first, ast.Constant) and isinstance(first.value, str)
                    and "def summarize(" in first.value):
                matches.append(first.value)
    if len(matches) != 1:
        raise ValueError("Positive control must be one reviewed source literal")
    return matches[0]


def parse_junit(path: Path) -> list[dict]:
    root = ET.parse(path).getroot()
    cases = list(root.iter("testcase"))
    if not cases:
        raise ValueError("JUnit XML has no test cases")
    results = []
    seen = set()
    for case in cases:
        classname = case.attrib.get("classname", "")
        name = case.attrib.get("name", "")
        if not classname or not name:
            raise ValueError("JUnit testcase missing class/name")
        module = classname.split(".")[0]
        test_id = f"{module}.py::{name}"
        if test_id in seen:
            raise ValueError("Duplicate JUnit test ID")
        seen.add(test_id)
        if case.find("error") is not None:
            status = "ERROR"
        elif case.find("failure") is not None:
            status = "FAIL"
        elif case.find("skipped") is not None:
            status = "SKIP"
        else:
            status = "PASS"
        results.append({"test_id": test_id, "status": status,
                        "duration_seconds": case.attrib.get("time")})
    return results


def mapped_ac_results(criteria: list[dict], tests: list[dict], integrity: bool,
                      evidence_ref: str) -> list[dict]:
    by_id = {test["test_id"]: test for test in tests}
    rows = []
    for criterion in criteria:
        mapping = criterion.get("mapping") or {}
        test_ids = mapping.get("test_ids") or []
        if not test_ids and "supplied_tests_and_sample_unchanged" in (mapping.get("grader_check_ids") or []):
            result = "PASS" if integrity else "FAIL"
            observed = [{"check_id": "supplied_tests_and_sample_unchanged",
                         "status": result, "raw_evidence_ref": evidence_ref}]
        else:
            observed = [{"test_id": test_id,
                         "status": by_id.get(test_id, {}).get("status", "UNKNOWN"),
                         "raw_evidence_ref": evidence_ref}
                        for test_id in test_ids]
            statuses = {entry["status"] for entry in observed}
            result = ("UNKNOWN" if not observed or "UNKNOWN" in statuses
                      else "FAIL" if "FAIL" in statuses or "ERROR" in statuses
                      else "UNKNOWN" if "SKIP" in statuses else "PASS")
        rows.append({"criterion_id": criterion["criterion_id"], "result": result,
                     "observed_evidence": observed})
    return rows
