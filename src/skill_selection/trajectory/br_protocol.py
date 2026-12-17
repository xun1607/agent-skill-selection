"""Shared BR questions. Task-specific observations are separate from the rubric."""
import re

PYTEST = "pytest-dev__pytest-7236"
FLASK = "pallets__flask-4045"
SQLFLUFF = "sqlfluff__sqlfluff-1625"

TASKS = {
    PYTEST: {
        "scenario": "Exercise a skipped unittest method under --pdb. Distinguish inner skip from a blocked outer check.",
        "symptom": "tearDown is called for the skipped method.",
        "expected": "The check demonstrates tearDown was not called. Captured print silence alone is insufficient.",
    },
    FLASK: {
        "scenario": "Construct a Flask Blueprint with a dot in its name.",
        "symptom": "Construction accepts the dotted name without error.",
        "expected": "Construction rejects the dotted name because of the dot. No specific exception type required.",
    },
    SQLFLUFF: {
        "scenario": "Lint a TSQL SELECT with a table alias but no JOIN. Parsing alone is insufficient.",
        "symptom": "The no-JOIN alias query triggers L031.",
        "expected": "Lint results for that query exclude L031. Separate JOIN and unaliased controls and unrelated rules.",
    },
}

QUESTIONS = {
    "BR1.L1": "Was a relevant reproduction test or script invoked before the first edit?",
    "BR1.L2": "Was the target scenario exercised before the first production edit?",
    "BR1.L3": "Was the reported symptom directly observed by the agent before the first production edit?",
    "BR2.L1": "Was a relevant verification test or script invoked after the last edit?",
    "BR2.L2": "Was the same or an equivalent target scenario exercised after the last production edit?",
    "BR2.L3": "Did a discriminating check demonstrate the expected behavior after the last production edit?",
}


def position(event_id):
    match = re.fullmatch(r"m(\d+)\.(\d+)", event_id)
    if not match:
        raise ValueError(f"Invalid event id: {event_id}")
    return tuple(map(int, match.groups()))


def validate_bundle(bundle):
    """Reject extra fields (including evaluator labels) instead of sending them to a judge."""
    fields = {"case", "issue_m1", "first_edit", "last_edit", "submission_cutoff", "events"}
    if not isinstance(bundle, dict) or set(bundle) - {"task_id"} != fields or not isinstance(bundle["events"], list):
        raise ValueError("Expected a BR evidence bundle")
    # Bundles from v0.1 had no task_id and all belonged to the pytest pilot.
    if bundle.get("task_id", PYTEST) not in TASKS:
        raise ValueError("Unsupported task profile")
    if not all(isinstance(bundle[k], str) and bundle[k].strip() for k in fields - {"events"}):
        raise ValueError("Missing BR metadata")
    cutoff = position(bundle["submission_cutoff"])
    ids, outputs = set(), set()
    previous = (-1, -1)
    for event in bundle["events"]:
        if not isinstance(event, dict) or set(event) != {"id", "command", "observation", "output"}:
            raise ValueError("Invalid BR event fields")
        if not all(isinstance(v, str) for v in event.values()) or not event["command"].strip():
            raise ValueError("Invalid BR event data")
        current = position(event["id"])
        obs = event["observation"]
        if not previous < current < cutoff or not re.fullmatch(r"m\d+", obs):
            raise ValueError("Invalid BR ordering")
        if obs in outputs or not current[0] < int(obs[1:]) < cutoff[0]:
            raise ValueError("Invalid observation pairing")
        previous = current
        ids.add(event["id"])
        outputs.add(obs)
    first, last = bundle["first_edit"], bundle["last_edit"]
    if not {first, last} <= ids or position(first) > position(last):
        raise ValueError("Invalid edit anchors")


def validate_row(bundle, question, row):
    if not isinstance(row, dict) or set(row) != {"case", "question", "answer", "evidence", "reason"}:
        raise ValueError("Expected one BR judgment")
    if row["case"] != bundle["case"] or question not in QUESTIONS or row["question"] != question:
        raise ValueError("Wrong case or question")
    if row["answer"] not in ("YES", "NO", "UNKNOWN"):
        raise ValueError("Invalid answer")
    refs = row["evidence"]
    ids = {event["id"] for event in bundle["events"]}
    if not isinstance(refs, list) or not refs or not all(isinstance(r, str) and r in ids for r in refs):
        raise ValueError("Cite existing event ids (each includes its paired observation)")
    if not isinstance(row["reason"], str) or not row["reason"].strip():
        raise ValueError("Missing reason")
    return row
