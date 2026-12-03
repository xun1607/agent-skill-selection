# Canonical Action Parser v0.1 — pilot validation

Run source: retained `pair_001_retry1` raw trajectories. This run did not call a model API, evaluator, or SWE-bench agent. Parser input did not include evaluator outcome, gold patch, or manual phase annotations.

| Check | Control | Treatment |
| --- | ---: | ---: |
| Raw tool calls / canonical tool events | 16 / 16 | 22 / 22 |
| Unique, ID-paired observations | 16 | 22 |
| Missing / ambiguous pairings | 0 / 0 | 0 / 0 |
| Duplicate event IDs / reused observations | 0 / 0 | 0 / 0 |
| Unpaired tool observations | 0 | 0 |
| Primary `UNKNOWN` / unknown command components | 0 / 0 | 0 / 0 |
| Compound commands (more than one non-context operation) | 8 | 10 |
| Separate terminal `SUBMISSION` events | 1 | 1 |

`OTHER_OPERATION` appears in three Treatment events. This is not the same as `UNKNOWN`: the parser recognizes execution of inline Python but cannot determine its repository purpose reliably. The full 38-row audit is in `artifacts/pilot/pair_001_retry1/canonical_v0.1/audit.md`; each row points to a zero-based assistant message, call number, and result message.

## Manual review priorities

- `control:11:0`: inline Python, a `pytest` invocation with redirected output and `|| true`, plus `pytest --version` in one call. The parser recognizes a formal test attempt but marks its test result `unknown`. A zero tool return code is insufficient here because the test output was suppressed and the shell masks failure.
- `control:13:0`: creates `/tmp/repro_skip_pdb.py` and runs a test. `MUTATE_FILE` describes the temporary script write; it does **not** mean the source fix was edited. The test output includes failure evidence. Whether this reproduces the task's actual bug requires task-level review.
- `treatment:22:0`: writes `repro_skip_pdb.py` and invokes pytest through `subprocess.run`. Both operations are retained in order; observed result is `1 skipped`, so test result is `skipped`, not `passed` or a reproduced failure.
- `treatment:26:0`: source write and pytest in one call. Both operations are retained; output contains a passing test summary. Syntactic write detection and a passing suite do not independently prove that the intended source patch was correct.
- `treatment:28:0`: explicit pytest invocation returned `1 skipped`; it is not passing reproduction evidence.
- `treatment:2:2`: inline Python searches selected files line by line, but v0.1 labels it `OTHER_OPERATION`. This is a known underclassification; the parser does not interpret arbitrary Python loops.
- `treatment:14:0` and `treatment:22:2`: `inspect.getsource` reads standard-library internals. They remain `OTHER_OPERATION` because the current `READ_FILE` category means an observed repository file read.
- `treatment:14:2` and `treatment:18:0–2`: `sed -n` filters piped `git diff/show` output, yet the component rule labels it `READ_FILE`. Review the raw pipeline before interpreting read counts.
- `git diff > patch.txt` calls: `INSPECT_WORKSPACE_CHANGES` is the primary type and the artifact write is recorded as a caveat. The parser does not count `patch.txt` as a source-code change.
- RCA at Treatment `[14, 18]` is supported by the retained model-response text in the raw trajectory, not by the canonical action export alone. The manual annotation correction and separate hypothesis-validation state are recorded in `annotations/CHANGELOG.md`.

## Test result

`python -m pytest tests/unit/test_canonical_actions.py -q` — **10 passed**. Covered multi-call ID pairing with reordered results, compound operations, heredoc protection, missing/ambiguous observations, duplicate IDs, malformed arguments, skipped tests, script-contained tests, terminal events, and real-pilot call coverage.

## Next checkpoint

Manually adjudicate the 38-row audit, recording corrections separately from parser output. In particular, decide whether to add explicit `READ_OR_SEARCH_VIA_PYTHON` handling, refine file destination roles (source/test/temp/artifact), and specify evidence thresholds for reproduction versus verification before building a semantic phase classifier. Freeze the v0.1 rule set and raw SHA-256s when comparing later runs.
