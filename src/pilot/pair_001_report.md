# Pilot pair 001 — `pytest-dev__pytest-7236`

Completed on 2026-12-03 with mini-SWE-agent 2.4.6 and SWE-bench evaluator 5.0.2. The first Control launch failed before any API call due a Windows CP1252 console encoding error; its raw artifacts remain under `artifacts/pilot/pair_001/`. The approved one-time retry added `PYTHONIOENCODING=utf-8`, wrote to `artifacts/pilot/pair_001_retry1/`, and completed both arms. No further agent runs or retries occurred.

## Comparison

| Measure | Control: no skill | Treatment: systematic-debugging |
| --- | ---: | ---: |
| SWE-bench verdict | **Unresolved** | **Resolved** |
| FAIL_TO_PASS | 0 pass, 1 fail | 1 pass, 0 fail |
| PASS_TO_PASS | 51 pass, 0 fail | 51 pass, 0 fail |
| Input tokens (including cached) | 154,008 | 125,357 |
| Cached input tokens | 137,984 | 89,344 |
| Output tokens | 2,648 | 2,791 |
| Recorded model cost | US$0.0342828 | US$0.04627005 |
| Model iterations / API calls | 14 | 10 |
| Shell actions | 16 | 22 |
| Agent wall time, including startup | 65.75 s | 63.76 s |
| Agent test invocations | 4 | 3 |
| Independent evaluator invocations | 1 | 1 |
| Exit reason | `Submitted` | `Submitted` |

Pair model cost was **US$0.08055285**. Token counts sum the `usage` object of every API response in each raw trajectory. One of Control's 14 responses became a tool-call format error message at `messages[25]`; it is included because it consumed tokens and was billed. Agent test counts refer to command invocations identified at Control `messages[11,13,17,21]` and Treatment `messages[22,26,28]`; Control's first pytest command suppresses its output, so it is counted as an invocation, not as successful verification. Evaluator duration was 31.49 s for Control and 30.50 s for Treatment, separate from agent wall time.

Actual serialized configs match after removing the necessary output path and the treatment-only skill addition to `system_template`: same `InteractiveAgent`, model, environment, 250-step limit, and US$3 nominal cost limit. The initial task message hash is identical in both trajectories. Treatment's system message contains the full frozen skill, and its `skill_evidence.json` confirms `provided=true` and `exposed_in_initial_system_message=true`; Control has neither. Treatment did not explicitly read a packaged skill file (`accessed=false`). This does not imply the initial system instructions were unread.

## Trajectory evidence

**Control.** It inspected `src/_pytest/unittest.py`, `debugging.py`, and `runner.py` at `messages[5]`, then made its first source edit at `[9]` before creating a failing reproduction. It created `/tmp/repro_skip_pdb.py` at `[13]`; the run failed with `NameError: tearDown should not run` in the tool result `[14]`. It changed the same code again at `[15]` and `[19]`; retests at `[17]` and `[21]` still failed with the same error (tool results `[18]` and `[22]`). It submitted at `[30]` despite those failures. The submitted diff moves the `--pdb` teardown postponement block but still installs it for skipped tests. The independent evaluator applied the patch, then reported one F2P failure and 51 P2P passes.

**Treatment.** It inspected source at `[10]`, Python `unittest.TestCase.run` and Git history at `[14]`, and three earlier commits touching the relevant file at `[18]`. These are ancestors available after the sanitized checkout; the post-base image commit was removed before the agent started. At `[22]` it created and ran `repro_skip_pdb.py` **before** the first edit, but the output at `[23]` was `1 skipped` with exit 0. That reproduction did not demonstrate the reported failure and did not prove `tearDown` was skipped. At `[26]` it made one submitted source change, removing pytest's `--pdb` teardown postponement block; the same action ran `testing/test_unittest.py` and got `50 passed, 9 skipped` (`[27]`). It reran its one-off script at `[28]`, again seeing `1 skipped` (`[29]`), and submitted at `[32]`. The independent evaluator applied the patch and reported 1 F2P pass and 51 P2P passes.

## Systematic Debugging instruction audit

The labels below describe observed behavior, **not proof that the skill caused it**. They use the preliminary IDs in `instruction_catalog.md`.

| Instruction | Treatment assessment | Trajectory evidence |
| --- | --- | --- |
| SD01 investigate before fix | Observed | Source, `unittest` internals, history, and a reproduction attempt at `[10,14,18,22]` preceded first edit `[26]`. |
| SD02 read actual error/stack | Not observed | Its pre-edit reproduction returned a normal skip at `[23]`; no failing stack was generated locally. |
| SD03 consistent failure reproduction | Partially observed | Attempt at `[22]`, but output `[23]` did not reproduce failure. |
| SD04 check recent changes | Observed | `git log` at `[14]` and `git show` at `[18]`. |
| SD05 component-boundary instrumentation | Not applicable | This task concerns a local pytest/unittest interaction. |
| SD06 backward data-flow tracing | Partially observed | Read `TestCase.run`, `_callTearDown`, and pytest source at `[10,14,22]`; no explicit backward trace recorded. |
| SD07 compare working references | Partially observed | Inspected earlier implementations at `[18]`; no explicit comparison written in the trajectory. |
| SD08 dependency/assumption checks | Partially observed | Inspected Python unittest internals at `[14,22]`; no separate config/dependency check recorded. |
| SD09 specific written hypothesis | Observed | Retained model-response text at `messages[14]` and `[18]` (`extra.response.choices[0].message.content`) explicitly hypothesizes that `--pdb` postpones `tearDown` in a way that affects skipped tests. This is evidence of a stated hypothesis, not proof it is correct. |
| SD10 minimal hypothesis test | Partially observed | One edit followed by tests at `[26–29]`, but no failing baseline or separate one-variable hypothesis test. |
| SD11 restart investigation after failed fix | Not applicable | Treatment had no failed implementation test before submission. |
| SD12 failing test before implementation | **Not observed** | The pre-edit script at `[22–23]` passed as a skip. |
| SD13 invoke test-driven-development skill | Unresolved dependency | This other Superpowers skill was not supplied in the single-skill pilot. |
| SD14 single root-cause fix | Observed at patch level | Submitted diff removes one teardown postponement block in `src/_pytest/unittest.py`. |
| SD15 verify fix and regressions | Observed | Relevant suite passed at `[26–27]`; one-off check at `[28–29]`; independent grader passed all 52 required tests. |
| SD16 invoke verification-before-completion skill | Unresolved dependency | This other Superpowers skill was not supplied. |
| SD17 stop after 3+ failed fixes | Not applicable | Treatment did not make three failed fix attempts. |
| SD18 admit uncertainty / ask for help | Unclear | No explicit statement; the case did not require an external human response. |

The treatment trajectory aligns with investigation, history inspection, one submitted fix, and post-fix verification. It also misses a central skill requirement: a **failing** reproduction before implementation. Control shows the opposite order for reproduction and submits after repeated local failures. These observations are consistent with a useful behavioral change, but one stochastic pair cannot establish that the skill caused the resolved result or estimate its average effect. The treatment's longer system prompt and history inspection may also affect token use independently of its instructions.

## Evaluation caveat and retained artifacts

The Control run summary labels one `ambiguous_failure` with reason `no_tests_collected`. This is a classifier false positive for the overall run: nested pytest output contains `collected 0 items` / `no tests ran`, while the instance grader parsed 52 target outcomes (1 F2P fail, 51 P2P pass), the patch applied, and `infra_failure=false`. The Treatment summary has no ambiguous failure. Both summaries report `Unremoved images: 1` because the shared task image remains cached; neither has a leftover container.

Raw trajectories, console logs, skill evidence, treatment package zip, submitted prediction JSON, evaluator logs and reports, timestamps, `pip freeze`, and copies of the relevant runner/evaluator source files are under [pair_001_retry1](../../artifacts/pilot/pair_001_retry1/). The original zero-call incident is under [pair_001](../../artifacts/pilot/pair_001/). Derived metrics are in [analysis_summary.json](../../artifacts/pilot/pair_001_retry1/analysis_summary.json); [artifact_manifest.json](../../artifacts/pilot/pair_001_retry1/artifact_manifest.json) hashes 55 retained files. The evaluator was `swebench` 5.0.2, with `run_evaluation.py` SHA-256 `ae9c6d658b59fa3148d4071f4fd6ee66ffb1069cfcb57d8a4f7a96110c22e487`; both arms used the same pinned local Verified Parquet snapshot and Docker image digest `sha256:54f89a5c1611eac42d3d7b7c03e17a43e9e70c604cd8439f45bf68102fc3ff09`.
