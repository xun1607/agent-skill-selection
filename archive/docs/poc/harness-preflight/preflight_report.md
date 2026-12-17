# GR2 P0/P1-core preflight — 2026-10-30

Scope approved: read-only probes, P1 code/unit tests/offline validation. M01 controls, models, installation/login/download and P2–P6 remain unauthorized.

| Probe | Observed result | Status |
|---|---|---|
| `git status --short --untracked-files=all` | Existing 10 untracked design/audit docs preserved; no tracked changes at start | VERIFIED |
| Docker version, selected version fields only | Client 28.3.3; server unavailable; tool context cannot read Docker config and cannot open engine pipe | BLOCKED in current tool context; host feasibility UNKNOWN |
| `wsl --list --verbose` | E_ACCESSDENIED; distro state not observable here | UNKNOWN; do not infer host WSL is stopped |
| Project Python/package metadata (no framework imports) | Python 3.11.1; PyYAML 6.0.3; pytest 9.1.1; jsonschema 4.26.0; mini 2.4.6; LiteLLM 1.105.1 | VERIFIED metadata only |
| Harbor PATH/project distribution metadata | No executable/package; prior pin is 0.25.0, requires Python >=3.12 | BLOCKED for current project runtime |
| Images/cache/isolation | Not queried after daemon probe failure; no containers started | UNKNOWN |

Preferred backend remains Harbor + Docker. No fallback was executed, no environment was repaired, and the old pin was not changed. Read-only probes inside this tool context do not prove the user's terminal has identical permissions or daemon state.

Evidence: [preflight.json](../../../artifacts/harness-p1/20261029T175809922851Z/preflight.json), [draft validation](../../../artifacts/harness-p1/20261029T175809922851Z/validation-draft.json), [negative validation](../../../artifacts/harness-p1/20261029T175809922851Z/validation-negative.json). Artifact directory timestamp is UTC; report date follows the user's timezone. No Docker/auth config contents, environment credential values or model tokens were collected.

P1 exposes `validate`/`dry-run` only. Draft structural/hash validation never materializes workspace, reserves a run or authorizes execution. Runnable validation retains unverified environment/oracle/authorization gaps. RunStore is separate metadata-only bookkeeping with exclusive creation and immutable finalization; it is not an execution backend or Windows ACL proof.

Existing `evaluation/__init__.py` and `metrics.py` were discovered and preserved; new modules do not modify selector, registry, agent, verifier or dependencies. Unit tests run only the two new P1 modules; no existing PoC tests/benchmark controls were executed.

Verification: **85 passed** in the final targeted run ([JUnit](../../../artifacts/harness-p1/20261029T175809922851Z/unit-tests-verified.xml)). Draft validation exits 0 with NOT_RUNNABLE preserved; duplicate-key input and [runnable validation](../../../artifacts/harness-p1/20261029T175809922851Z/validation-runnable.json) are rejected (CLI exit 2). Dry-run tests guard filesystem writes, subprocess/network calls, model/backend imports and RunStore reservation. Store tests cover ownership/hash checks, concurrent reservation, partial writes and no-overwrite finalization. P1 bookkeeping does not prove crash-complete artifact capture, production ACLs or runtime isolation; those remain later gates.

Before M01: separately approve and verify runtime/setup, local image/dependency pins, restricted storage ACL, isolation boundaries and exact calibration controls. Reference candidate remains unapproved for execution; see [calibration inputs](../../registry/calibration_inputs.md).
