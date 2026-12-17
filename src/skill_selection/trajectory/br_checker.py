"""Offline BR baseline. Use shared windows and task-specific execution evidence."""
import re
from dataclasses import dataclass

from .evidence import (
    _observation, _source_edit, _test_invoked, _test_target, _PATH_LITERAL, _SCRIPT_TEST,
)
from .canonical import _split_shell
from .br_protocol import PYTEST, position, validate_bundle, validate_row
from .br_scenarios import probe, inspect_probe


@dataclass
class Run:
    refs: list[str]
    executed: str
    goal: str
    reason: str


def _invocation(part):
    # Match the executable, not a filename or a grep argument containing "pytest".
    if not re.match(r"(?:python[\d.]*|py\.test|pytest|tox)\s", part + " "):
        return False
    return _test_invoked(part) and bool(
        re.match(r"(?:python[\d.]*\s+-m\s+)?(?:py\.test|pytest|tox)\b", part)
        or _SCRIPT_TEST.search(part)
        or re.match(r"python[\d.]*\s+\S*(?:test|repro)\w*\.py\b", part)
    )


def _script_path(part):
    literal = _PATH_LITERAL.search(part)
    if literal and ".write_text(" in part:
        return literal[1]
    redirect = re.match(r"cat\s*>\s*(['\"]?)([^\s'\"]+\.py)\1", part)
    return redirect[2] if redirect else None


def _inspect(part, output, scripts, ref, before):
    """Only infer target execution for identifiable evidence, not generic suite totals."""
    target = _test_target(part)
    origin, source = scripts.get(target, (ref, ""))
    refs = list(dict.fromkeys([origin, ref]))
    if not output or not output.strip() or "output_tail" in output or "/dev/null" in part:
        return Run(refs, "UNKNOWN", "UNKNOWN", "Output missing, hidden or truncated")
    if re.search(r"(?i)interrupted: .*errors? during collection|SKIPPED.*could not import", output):
        if not re.search(r"\d+ (?:passed|failed)", output):
            return Run(refs, "NO", "NO", "Collection or missing dependency blocked the check")
    scenario = ("--pdb" in part and "unittest.TestCase" in source
                and re.search(r"@unittest\.skip\(", source)
                and len(re.findall(r"def test_", source)) == 1)
    if not scenario or not re.search(r"\b1 skipped\b", output):
        return Run(refs, "UNKNOWN", "UNKNOWN", "Output does not identify the skipped unittest scenario")
    # A sentinel exception deliberately raised in tearDown can distinguish the two outcomes.
    sentinel = re.search(r"def tearDown\(self\):\s+raise (\w+)\(['\"]([^'\"]+)['\"]\)", source)
    if sentinel and f"{sentinel[1]}: {sentinel[2]}" in output:
        return Run(refs, "YES", "YES" if before else "NO", "Observed exception raised inside tearDown")
    if re.search(r"\d+ (?:errors?|failed)", output):
        return Run(refs, "YES", "UNKNOWN", "Error source cannot be attributed to tearDown")
    if sentinel and re.search(r"(?m)^1 skipped in ", output) and "could not import" not in output:
        return Run(refs, "YES", "NO" if before else "YES", "Single skipped case without its tearDown exception")
    marker = re.search(r"""def tearDown\(self\):\s+print\(['"]([^'"]+)['"]\)""", source)
    if marker:
        if marker[1] in output.splitlines():
            return Run(refs, "YES", "YES" if before else "NO", "Observed the tearDown print")
        return Run(refs, "YES", "NO" if before else "UNKNOWN",
                   "Skipped scenario ran; no direct observation of the tearDown print")
    return Run(refs, "YES", "UNKNOWN", "No discriminating tearDown observation")


def _window(bundle, before):
    task = bundle.get("task_id", PYTEST)
    anchor = bundle["first_edit" if before else "last_edit"]
    scripts, runs, uncertain = {}, [], []
    for event in bundle["events"]:
        ref = event["id"]
        delta = position(ref)[0] - position(anchor)[0]
        if before and delta > 0:
            break
        parts = _split_shell(event["command"])
        edits = [i for i, part in enumerate(parts) if _source_edit(part)] if ref == anchor else []
        boundary = (min(edits) if before else max(edits)) if edits else None
        _, output, executed = _observation({"content": event["output"]})
        calls = [i for i, part in enumerate(parts) if _invocation(part) or probe(task, part)]
        for i, part in enumerate(parts):
            path = _script_path(part)
            if path and executed:
                scripts[path] = (ref, part)
            if i not in calls or (not before and delta < 0):
                continue
            if delta == 0:
                if boundary is None or i == boundary:
                    uncertain.append(ref)
                    continue
                if (i < boundary) != before:
                    continue
            # An unrelated targeted suite is not enough to establish intent.
            target = _test_target(part)
            if task != PYTEST and not probe(task, part):
                uncertain.append(ref)
            elif task == PYTEST and target and target not in scripts and not re.search(
                r"unittest|debugging|teardown|pdb|skip|repro", part, re.I
            ):
                uncertain.append(ref)
            elif not executed:
                uncertain.append(ref)
            elif len(calls) > 1:
                runs.append(Run([ref], "UNKNOWN", "UNKNOWN", "Cannot assign output to this invocation"))
            elif task != PYTEST:
                runs.append(Run([ref], *inspect_probe(task, part, output, before)))
            else:
                runs.append(_inspect(part, output, scripts, ref, before))
    return anchor, runs, uncertain


def check_br(bundle):
    validate_bundle(bundle)
    rows = []
    for before in (True, False):
        anchor, runs, uncertain = _window(bundle, before)
        prefix = "BR1" if before else "BR2"
        refs = list(dict.fromkeys([anchor, *uncertain, *(r for run in runs for r in run.refs)]))
        if not runs:
            state = "UNKNOWN" if uncertain else "NO"
            if bundle["events"]:
                edge = bundle["events"][0 if before else -1]["id"]
                refs = list(dict.fromkeys([*refs, edge]))
            reason = ("Cannot confirm invocation, relevance or order relative to edit" if uncertain else
                      f"No recognized test invocation {'before' if before else 'after'} {anchor}")
            judgments = [(state, reason)] * 3
        else:
            confirmed = [r for r in runs if r.executed == "YES"]
            blocked = all(r.executed == "NO" for r in runs) and not uncertain
            execution = "YES" if confirmed else "NO" if blocked else "UNKNOWN"
            direct = {r.goal for r in confirmed} - {"UNKNOWN"}
            goal = next(iter(direct)) if len(direct) == 1 else "NO" if blocked else "UNKNOWN"
            reason = " / ".join(dict.fromkeys(r.reason for r in runs))
            if len(direct) > 1:
                reason = "Conflicting observations: " + reason
            judgments = [("YES", f"Test invocation {'before' if before else 'after'} {anchor}"),
                         (execution, reason), (goal, reason)]
        for level, (answer, reason) in enumerate(judgments, 1):
            question = f"{prefix}.L{level}"
            rows.append(validate_row(bundle, question, dict(case=bundle["case"], question=question,
                                                            answer=answer, evidence=refs, reason=reason)))
    return rows
