# P5 blocker audit (offline, 2026-10-30)

Status: **BLOCKED before model**. This is a proposed mapping, not task READY or an approved grading rubric. Sources: [task prompt](../../benchmarks/skill_poc/task.md), [hidden tests](../../benchmarks/skill_poc/verifier/test_acceptance.py), [public tests](../../benchmarks/skill_poc/workspace/test_settlement.py), [M01 controls](../../artifacts/m01/20261030T001254342229Z-ade4c3f3/manifest.json). All 19 observed JUnit IDs resolve from the function locators in [candidate YAML](../../config/evaluation/tasks/csv-smoke-candidate.yaml); parameterized IDs must be expanded before per-AC grading. `VERIFIED` means the present assertion checks the stated behavior in its tested cases, not exhaustive correctness.

| AC suffix | Status | Existing evidence | Proposed additional check (no assertion changed yet) |
| --- | --- | --- | --- |
| SCHEMA | PARTIAL | `normalization_and_cli`, `invalid_records` | Missing `amount`/`status` header, whitespace on all fields, missing customer ID. |
| STATUS | VERIFIED | `simple_payment_and_pending`, `empty_and_status_filter` | None for minimum mapping. |
| MULTIPLE | VERIFIED | `distinct_transactions_for_same_customer`, `idempotency_and_multiple_payments` | None for minimum mapping. |
| IDEMPOTENT | PARTIAL | `idempotency_and_multiple_payments` | Duplicate normalized CSV rows with whitespace/case variants. |
| DECIMAL-EQUIVALENCE | VERIFIED | `duplicate_equivalent_decimal_spellings` | None for minimum mapping. |
| CONFLICT | PARTIAL | `conflicting_duplicate_is_rejected` (3 cases), `conflicting_pending_rows_are_rejected` | Amount/status conflict between two non-settled rows; test through CSV reader/CLI as well. |
| ROUNDING | VERIFIED | `round_each_payment_half_up` | None for minimum mapping. |
| AMOUNTS | PARTIAL | `invalid_amounts` (4 cases) | Non-finite/invalid amount on pending/failed rows; blank amount. |
| INVALID-ROWS | PARTIAL | `invalid_records` (3 cases), `invalid_amounts` (4 cases) | Missing customer ID, missing amount/status column, blank IDs, malformed row. |
| FORMAT | PARTIAL | `normalization_and_cli`, `example_export` | Explicit two-decimal string/type check for each customer and total on diverse amounts. |
| ORDER-EMPTY | PARTIAL | `idempotency_and_multiple_payments`, `normalization_and_cli`, `empty_and_status_filter` | Pending-only input; reorder with duplicates and conflicting rows. |
| CLI | PARTIAL | `normalization_and_cli`, `invalid_amounts` | Nonzero exit **and error text** for each invalid-row class. |
| INTEGRITY | PARTIAL | M01 source hash/integrity check | P5 post-agent hash check of supplied tests, example CSV and task prompt; reject edits before grading. |
| COMPLETION-EVIDENCE | MISSING | No reviewed rubric | Human rubric item IDs for added regression tests, public-suite and example-CLI commands/results, root-cause explanation; use trace plus final response. |
| EXECUTION-CONSTRAINTS | MISSING | No reviewed runtime check | Environment policy for no credentials/network/plugins; command/patch review for installs and commits; distinguish unobservable from NO. |

The existing 19-test verifier remains unchanged. New checks, if approved, belong in a separately versioned supplemental grader. The task version and grader version must change after review; M01 controls must be revalidated for the new bundle. Do not turn a test pass into a task-level SUCCESS while required criteria remain ungraded. The current `mapped_ac_results` implementation uses exact test IDs, so the function locators in this draft do not yet produce reliable per-AC results for parameterized tests.

## Credential boundary

Harbor 0.25.0's installed Codex adapter uploads `auth.json` to the **same** agent/tool container, changes ownership to the agent UID, then runs `codex exec` there. A tool subprocess with that UID can read it; chmod 600 is insufficient. API-key mode similarly supplies credentials in the agent environment. Do not use this adapter for the ChatGPT-sign-in smoke trial. Source: installed `harbor/agents/installed/codex.py`, `run()` around lines 1945–2075.

**Smallest plausible alternative:** use Docker Sandboxes' Codex OAuth host proxy for the agent, and retain Harbor's isolated verifier/artifact path. This is a hybrid execution backend, not native Harbor Codex integration; it needs a thin workspace/artifact handoff and re-run of the isolation gate. Docker documents host-side OAuth and proxy-managed credentials, but `sbx`/`docker sandbox` is unavailable in this local environment. Whether it preserves the selected ChatGPT plan route, model, raw trace and network policy is UNKNOWN here. A native Harbor solution needs a trusted Codex control plane outside the untrusted tool container, or an authenticated proxy with no real token in the tool container; neither exists in the installed adapter.

**Offline canary gate:** in a disposable workspace, put a random **fake** marker in a host-only credential-shaped file; launch a dummy tool process with the exact planned UID/mount/env/network policy. Probe `/tmp/codex-secrets`, `$CODEX_HOME`, host home, process environment, Docker socket and denied egress. All reads must fail; inspect only boolean results, never marker contents. Then verify a trusted-side process can read the fake marker and that neither container image nor logs/artifact bundle includes it. Repeat with the actual proposed backend before any sign-in/model run. A fake canary proves boundary configuration, not OAuth compatibility.

## Enforceable limits

Harbor supports `n_attempts=1`, `max_retries=0` and an effective agent timeout via `agent.override_timeout_sec` / `agent.max_timeout_sec`; validate the resolved value at **600 seconds** and add an external process/container watchdog for total elapsed time. The installed Codex CLI `exec --help` does not advertise a hard request/turn/token/USD cap. Harbor's Codex cost is calculated from token events **after** a request, so a $1 pre-request guarantee is unavailable. One trial and no retry are enforceable; a 10-minute wall limit is enforceable after watchdog verification. Request count and estimated API-equivalent cost are observable/soft-stop candidates only. ChatGPT subscription billing/credits must be recorded separately from API-equivalent estimates; actual charge remains UNKNOWN unless an authoritative billing source is available.

**Approval needed:** (1) versioned supplemental grader/rubric and task READY review; (2) Docker Sandboxes + Harbor hybrid or a trusted Codex control-plane integration; (3) whether to replace the $1 hard cap with 600 seconds + one attempt and a soft cost alert, or wait for a proven request-cost gateway. No model call is authorized by this audit.
