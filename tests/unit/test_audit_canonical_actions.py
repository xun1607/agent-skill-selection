"""The audit CLI must work for arbitrary run IDs and raw call counts."""

import json
import subprocess
import sys
from pathlib import Path

from skill_selection.trajectory.canonical import parse_file


SCRIPT = Path(__file__).resolve().parents[2] / "scripts/audit_canonical_actions.py"


def make_run(tmp_path, run_id, commands):
    calls = [{"id": f"{run_id}-{index}", "function": {"name": "BASH", "arguments": json.dumps({"command": command})}}
             for index, command in enumerate(commands)]
    messages = [{"role": "assistant", "tool_calls": calls}]
    messages += [{"role": "tool", "tool_call_id": call["id"], "extra": {"raw_output": "ok", "returncode": 0}}
                 for call in calls]
    raw = tmp_path / f"{run_id}.traj.json"
    actions = tmp_path / f"{run_id}.actions.json"
    raw.write_text(json.dumps({"trajectory_format": "mini-swe-agent-1.1", "messages": messages}), encoding="utf-8")
    actions.write_text(json.dumps(parse_file(raw, arm=run_id)), encoding="utf-8")
    return raw, actions


def test_audit_accepts_unrelated_run_names_and_counts(tmp_path):
    first = make_run(tmp_path, "django_123_trial_a", ["pwd"])
    second = make_run(tmp_path, "flask_77_seed_2", ["ls", "pytest -q"])
    output = tmp_path / "review.md"
    subprocess.run([sys.executable, str(SCRIPT),
                    "--run", "django_123_trial_a", str(first[0]), str(first[1]),
                    "--run", "flask_77_seed_2", str(second[0]), str(second[1]),
                    "--output", str(output)], check=True, capture_output=True, text=True)
    report = output.read_text(encoding="utf-8")
    assert "django_123_trial_a — 1 tool calls" in report
    assert "flask_77_seed_2 — 2 tool calls" in report
    assert "django_123_trial_a:0:0" in report
    assert "flask_77_seed_2:0:1" in report


def test_audit_rejects_stale_canonical_export(tmp_path):
    raw, actions = make_run(tmp_path, "run_x", ["pwd"])
    raw.write_text(raw.read_text(encoding="utf-8") + " ", encoding="utf-8")
    output = tmp_path / "review.md"
    result = subprocess.run([sys.executable, str(SCRIPT), "--run", "run_x", str(raw), str(actions),
                             "--output", str(output)], capture_output=True, text=True)
    assert result.returncode != 0
    assert "SHA-256 mismatch" in result.stderr
    assert not output.exists()


def test_audit_never_overwrites_raw_input(tmp_path):
    raw, actions = make_run(tmp_path, "run_x", ["pwd"])
    original = raw.read_bytes()
    result = subprocess.run([sys.executable, str(SCRIPT), "--run", "run_x", str(raw), str(actions),
                             "--output", str(raw)], capture_output=True, text=True)
    assert result.returncode != 0
    assert "must not overwrite" in result.stderr
    assert raw.read_bytes() == original
