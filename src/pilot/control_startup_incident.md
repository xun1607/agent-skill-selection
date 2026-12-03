# Pilot pair 001 — Control startup incident

The authorized Control command ran once on 2026-12-03 and exited with code `1` **before any model API call**. Treatment was not started.

Evidence retained under ignored `artifacts/pilot/pair_001/`:

- `control.console.log`: Rich's Windows console renderer raised `UnicodeEncodeError` while writing the issue text to a redirected CP1252 stream.
- `control.traj.json`: `model_stats.instance_cost = 0.0`, `api_calls = 0`, and only the initial `system` and `user` messages are present. There is no agent action or submitted patch.
- `control.started_utc.txt`, `control.ended_utc.txt`, and `control.exit_code.txt`: capture the attempted run boundaries and exit code.
- `control.resolved_config.json` and `control.traj.skill_evidence.json`: preserve the resolved configuration and evidence from the failed attempt.

This is a host console encoding failure, not a task failure or cost-limit stop. A no-cost reproduction using the same pinned issue text, Rich console, redirected output, and `PYTHONIOENCODING=utf-8` exited `0`; its output is `utf8_console_probe.log`. The proposed correction adds only that host environment variable. Model, skill package, prompts, dataset snapshot, sanitized checkout, limits, CLI flags, and arm order remain as approved.

Recovery was executed **once after the researcher's explicit approval**: `pair_001/` was preserved; `PYTHONIOENCODING=utf-8` was set for both arms in new `artifacts/pilot/pair_001_retry1/`; Control finished `Submitted` with exit code 0, then Treatment ran. Both patches were evaluated once. See `pair_001_report.md`. No further paid retry or experiment was run.
