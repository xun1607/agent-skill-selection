# P0 calibration input candidates — 2026-10-30

CSV fixture/reference are approved as **candidates only**. No controls or readiness promotion are authorized or performed in P0/P1-core.

| Input | Provenance / current state |
|---|---|
| CSV task/workspace | `benchmarks/skill_poc/task.md`, `benchmarks/skill_poc/workspace/`; unchanged local source |
| Prompt hash | `sha256:da20516ad239f363d8d714eff7fe4917ca702f7f933e50f004758f1a03407dfb` |
| Workspace manifest | `sha256:85cf3b895142a621a05b227f31b74287d58dcc73774ea37573a1d1264cef49bf`; sorted file paths/hashes/sizes, excludes Python/pytest caches |
| Base provenance | Source repo commit `d3cfcea83585039dfd579065d37b516f0b1f8127`; copied workspace checkout/isolation not verified |
| Verifier assets | Original `workspace/test_settlement.py` + `verifier/test_acceptance.py`; assertions unchanged; no control/test collection run |
| Positive candidate | `tests/unit/test_agent_skill_poc.py::test_verifier_accepts_a_correct_implementation`; exact literal replacement is in source, not extracted/applied/imported/executed |
| Task YAML | `tests/fixtures/evaluation/p1_csv_draft.yaml`, copied from task_suite_spec.md v0.3 §9; remains NOT_RUNNABLE; three AC mappings illustrate partial coverage only |
| Runtime config | `tests/fixtures/evaluation/p1_config_draft.yaml`, from harness_architecture.md v0.1; Codex/Luna/ChatGPT/no_external_skill; unknown budgets/backend, no execution authorization |

AC source_evidence describes the existing requirements. No observed_evidence/trial results are placed into the task definition. Reference/control approval, complete AC coverage/partial policy, native test-ID resolution, baseline/reference checks, grader environment and isolation proofs remain pending. Validation checks available file hashes, not correctness of reference or symbol resolution.

Offline P1 usage from repo root:

```powershell
.\.venv\Scripts\python.exe scripts/gr2_eval.py validate --root . --task tests/fixtures/evaluation/p1_csv_draft.yaml --config tests/fixtures/evaluation/p1_config_draft.yaml
```

Exit 0 in draft mode means structurally valid despite reported gaps; `execution_allowed` is always false. `--mode runnable` exits 2 until unresolved gates; `--report <new-path>` writes only a new report within root, existing parent required, no overwrite. No task/agent/control/run command is available.

Next checkpoint is review of P1-core, then a **separate** M01 approval. No reference/grader assertion or selector/skill registry changes are proposed here.
