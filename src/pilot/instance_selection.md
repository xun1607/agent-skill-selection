# SWE-bench Verified instance selection — 2026-12-03

This is a **pre-run selection record** for the systematic-debugging pilot. The inspection used a cached Parquet snapshot and projected only `instance_id`, `repo`, `problem_statement`, `base_commit`, `difficulty`, `version`, `environment_setup_commit`, and (separately) counts of `FAIL_TO_PASS` / `PASS_TO_PASS`. It did **not** load the dataset columns `patch`, `test_patch`, or `hints_text`. Test IDs and reference fixes were not shown to the agent or used to choose a fix.

Disclosure: after the rubric judgment from the three issue texts, a broad web search for the Docker image unexpectedly returned a snippet containing a **third-party model's candidate patch** for `7236`. That was not the dataset gold `patch` or `test_patch`, and it was not used to score the candidates. It does mean this auditor should not later serve as a blind trajectory annotator for `7236`; the researcher can still annotate without viewing that search result. The snippet is deliberately not reproduced here.

Dataset used for reading: `SWE-bench/SWE-bench_Verified`, cached revision `78f471bf655a3137b2e8a75af1501690ec009ec3`, split `test` (500 rows). The mini-SWE-agent `--subset verified` mapping points to the legacy alias `princeton-nlp/SWE-Bench_Verified`, cached revision `c104f840cc67f8b6eec6f759ebc8b2693d585d4a`. For the three inspected rows, projected metadata and issue text matched byte for byte; the two grader ID lists also matched after decoding their different representations (list versus JSON string). This does not prove all 500 records or later remote revisions are identical. Pin the actual runtime dataset revision before execution.

## Three issue texts inspected

| Instance | Base commit | Difficulty / version | What the issue text says | Selection judgment |
| --- | --- | --- | --- | --- |
| `pytest-dev__pytest-7236` | `c98bc4cd3d687fe9b392d8eecd905627191d4f06` | 15 min–1 hour / pytest 5.4 | A skipped `unittest.TestCase` runs `tearDown` under `--pdb`; the issue includes a minimal reproducer, expected skip, observed error, and a comparison with 5.4.1. | **Preferred first instance, pending runtime/evaluator preflight.** Clear bug and observable reproduction; cause is not fully given. |
| `pytest-dev__pytest-7432` | `e6e300e729dd33956e5448d8be9a0b1540b4e53a` | <15 min / pytest 5.4 | `--runxfail` shifts skip-location reporting to an internal file; reproducer and expected/actual output are given. The issue text itself points to a specific file and hook. | Reserve only: localization is largely supplied, so it is weaker for observing systematic investigation. |
| `pytest-dev__pytest-5809` | `8aba863a634f40560e25055d179220f0eefabe9a` | <15 min / pytest 4.6 | Pastebin upload can return HTTP 400. The issue describes the likely cause and a concrete replacement; reproduction uses the external `bpaste.net` service. | Reject for this pilot: external service and near-explicit fix. An [official SWE-bench issue](https://github.com/SWE-bench/SWE-bench/issues/331) also reports an image/base-commit problem for this instance; current applicability is unverified. |

Each row is from `pytest-dev/pytest`. SHA-256 of the **issue text only**, to identify the reviewed version: `7236` = `b97f13da12adf3cd4fbc5716c51b9b721331b69908c7d76241ad351fd9496845`; `7432` = `f8453cfb1e017be81d0fd5ac8fc5b6faeff6045f71763c81e7fd51537a81ef31`; `5809` = `22a2be85d2560116244c4051221d1ab5109fa7476651aac4e4ee8e26e4b8e6f1`.

## Rubric for the preferred instance

| Criterion | Assessment from metadata/issue text | Limit |
| --- | --- | --- |
| Real bug rather than feature request | Yes: skipped test executes teardown only with `--pdb`. | Based on issue report, not a local reproduction yet. |
| Actual and expected behavior | Yes: both command outputs and expected skip are described. | — |
| Reproducible | Strong candidate: minimal test and command provided. | `--pdb` can request input; use a bounded, noninteractive reproduction in a preflight. |
| Root cause not fully stated | Yes: version comparison narrows the search, but no source-level cause is supplied. | — |
| Local tests | Likely: pytest task and 1 FAIL_TO_PASS plus 51 PASS_TO_PASS IDs in the pinned dataset. | Test collection and gold/no-op evaluator controls have not run. |
| Low–medium difficulty | Yes: dataset label is 15 min–1 hour. | Human estimate is not an agent-cost guarantee. |
| No external service | Yes for the reported bug and reproduction. | Docker image/dependencies must still be present. |

The runner's `swebench.yaml` tells the agent not to modify repository tests and recommends a separate reproduction script. The skill's “create failing test case” instruction can be met by a one-off reproduction script when allowed, but an agent-written test must not be confused with the independent grader. This prompt/skill constraint should be recorded in the pair configuration and instruction annotation.

## Evaluation and image check

- SWE-bench Verified contains 500 human-validated tasks, which makes it a useful starting point; it does not guarantee this individual grader is correct. [Dataset card](https://huggingface.co/datasets/princeton-nlp/SWE-bench_Verified).
- A targeted search of the official SWE-bench issue tracker found no issue naming `pytest-dev__pytest-7236`; absence of a search hit is **not** a passed evaluator control. The known `no_tests_collected` report for [pytest-10051](https://github.com/SWE-bench/SWE-bench/issues/683) concerns another instance.
- The mini runner constructs `docker.io/swebench/sweb.eval.x86_64.pytest-dev_1776_pytest-7236:latest` from the instance ID. Harbor Hub also [lists the task](https://hub.harborframework.com/orgs/swe-bench/datasets/swe-bench-verified/latest/tasks).
- In the researcher's PowerShell terminal on 2026-12-03, `docker desktop status` reported `running` and `docker version --format '{{.Server.Version}}'` returned `28.3.3`. Docker Engine is available there. `docker image inspect` returned `No such image`, so the exact image is **not present locally**.
- The researcher then ran `docker buildx imagetools inspect` against that image. The registry returned OCI index digest `sha256:54f89a5c1611eac42d3d7b7c03e17a43e9e70c604cd8439f45bf68102fc3ff09` and a `linux/amd64` image manifest at `sha256:edcc72fd067a1b88f55fc9676cd2fa8ad6f0e624a3ae7d92eae232b7f39efadf`. The second `unknown/unknown` manifest is an attestation, not another runnable platform.
- The researcher pulled the image with `--platform linux/amd64`. Docker reported pull digest `sha256:54f89a5c1611eac42d3d7b7c03e17a43e9e70c604cd8439f45bf68102fc3ff09`; local `docker image inspect` returned the same digest and `linux/amd64`. Image presence, registry identity, and architecture are confirmed.
- A read-only `docker run ... git -C /testbed rev-parse HEAD` succeeded, so the container starts, but `/testbed` is at `f7dfda149bb2de17b9eeeff39c0c642a5386d1f4`, **not** dataset `base_commit` `c98bc4cd3d687fe9b392d8eecd905627191d4f06`. The dataset's `environment_setup_commit` is `678c1a0745f1cf175c442c719906a1f13e496910`, also different. A second read-only container check, `git -C /testbed cat-file -t c98bc4cd3d687fe9b392d8eecd905627191d4f06`, returned `commit`: the intended base object exists in the image. A disposable container checkout with `git reset --hard c98bc4cd3d687fe9b392d8eecd905627191d4f06` then returned the exact base SHA from `git rev-parse HEAD`. The mini runner supports `run.env_startup_command`; its default `swebench.yaml` has no such command. The original reset-only overlay passed a runner checkout test but left one post-base commit reachable through `ORIG_HEAD`; it was removed. The current `runner_base_checkout_sanitized.yaml` passed a runner preflight with the exact base HEAD, clean worktree, no refs, and inaccessible post-base commit. This tool process still receives `Access is denied` when opening `//./pipe/dockerDesktopLinuxEngine`.
- Before treating the pair as valid: verify image availability/digest and base checkout, run an isolated no-op evaluator control, then a reference/gold control **without exposing its patch to the agent or this selection review**; inspect the grader report for infrastructure or test-collection errors. Both controls have now run and produced the expected aggregate results.
- The installed harness's CLI filters out predictions whose `model_patch` is empty, so an empty-patch CLI invocation would not execute a real no-op test. `preflight_no_patch_evaluator.py` instead called the harness's `run_instances(..., skip_patch=True)` for the pinned instance. It projected evaluator inputs from the pinned Parquet snapshot without loading `patch`, `test_patch`, or `hints_text`; the evaluator received its opaque `eval_script` and wrote logs under ignored `artifacts/`. The researcher's console summary: `Resolved without model patch: False`; `Infrastructure failure flag: False`; `FAIL_TO_PASS: 0 pass, 1 fail`; `PASS_TO_PASS: 51 pass, 0 fail`. This confirms the grader observes the intended failing baseline and its preservation tests pass, but not that a valid fix can pass.
- The researcher ran `preflight_gold_evaluator.py` against the same pinned Parquet snapshot. The harness loaded and applied `patch` internally and wrote it under ignored `artifacts/`; this selection review received only the aggregate verdict: `Resolved with gold patch: True`; `Infrastructure failure flag: False`; `FAIL_TO_PASS: 1 pass, 0 fail`; `PASS_TO_PASS: 51 pass, 0 fail`. The harness summary also reported 1/1 completed, 1/1 resolved, 0 errors, and 0 unstopped containers. Its `Unremoved images: 1` means the previously pulled instance image remains cached: `reporting.py` counts any task image still present, regardless of grading outcome. It is not an evaluator failure and the image is intentionally retained for the pair. The agent and this selection review must not inspect the gold patch file or grader script.

## Seven selection gates

| Checklist item | Status |
| --- | --- |
| Load SWE-bench Verified dataset | Done from pinned local cache, selected columns only. |
| Read three problem statements | Done for `7236`, `7432`, `5809`. |
| Apply selection rubric | Done above; `7236` preferred. |
| Check known evaluation issues | Targeted official issue search done; no-patch control failed only its F2P test; gold control passed all 52 tests; neither reported an infrastructure failure. |
| Check Docker image usability | Image pulled, digest/architecture match, container starts; shared overlay passed through runner with correct base HEAD and clean worktree. Tool process cannot access the Docker pipe. |
| Finalize first instance | **Done:** `pytest-dev__pytest-7236` selected for the first pair. |
| Save reason before experiment | Done in this file before any agent/model run; evaluator controls were run afterward. |

Selection decision: use `pytest-dev__pytest-7236` for the first paired pilot. Image, base checkout, no-patch baseline, and gold positive control all passed. Keep `experiment_config.json` in draft status until model/budgets and exact paired commands are settled. No agent/model run has occurred.

After selection, the agent-container leakage audit found the image's one post-base commit reachable through `ORIG_HEAD`. The sanitized startup overlay was then tested through mini-SWE-agent: base HEAD and clean worktree remained, while the post-base object was inaccessible and no refs remained. The runner's local `--subset` path was also checked offline against the pinned dataset snapshot: 500 rows, one selected row, and issue-text SHA-256 `b97f13da12adf3cd4fbc5716c51b9b721331b69908c7d76241ad351fd9496845`. See `leakage_audit.md`. The actual paired commands used this overlay and local snapshot path after model and budget were selected.

The paired pilot was later completed after one explicitly approved zero-call Control startup retry. Outcomes and raw artifact pointers are in `pair_001_report.md`; this selection record remains the pre-run rationale.
