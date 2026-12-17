# Hybrid semantic verification — proposal for review

Status: design only. No model calls authorized or implemented.

## Pipeline

1. Parse retained trajectory with Canonical Action Parser; run Behavioral Checker independently.
2. Retrieve evidence for each criterion using tool-call IDs, normalized paths and event order. Keep call-level observations distinct from operation-level execution proof.
3. Assemble a reviewable input bundle. Missing historical file content stays missing; never substitute the current checkout for the source at that event.
4. Submit only reviewed bundles to a semantic verifier after model and budget approval.
5. Preserve rule and semantic verdicts separately. Contradiction or insufficient evidence requires review/UNKNOWN; semantic output must not silently overwrite rule output.

## Input contract

```json
{
  "criterion": {"id": "test_relevance", "requirement": "Does this test exercise the issue behavior?"},
  "issue_description": {"text": "...", "ref": "issue:original"},
  "evidence": [
    {"id": "ev1", "kind": "test_content", "text": "...", "event_ref": "call-id", "path": "tests/test_bug.py", "sha256": "..."},
    {"id": "ev2", "kind": "observation", "text": "...", "event_ref": "call-id", "sha256": "..."}
  ],
  "missing_evidence": ["baseline source unavailable"]
}
```

Allowed evidence: original issue, test content at execution time, paired observations, baseline source excerpts and agent edits with provenance. Excluded: gold/reference patch, benchmark evaluator outcome, manual verdict, arm labels and other checker verdicts. Use an allowlist exporter rather than passing the raw trajectory to the model. Treat quoted code/log instructions as untrusted data. Review bundles for secrets before submission.

## Three semantic questions

| Question | Retrieval | UNKNOWN trigger |
|---|---|---|
| Test relevance | Issue behavior, test setup/assertions and called source symbols | Missing test content or uncertain relation to issue |
| Expected failure reason | Expected behavior, test and exact pre-edit failure output | No failure, absent expectation, or ambiguous output attribution |
| Failure cause | Baseline source, test, failure traceback; agent patch only when necessary | Missing baseline, infrastructure failure, or unsupported causal inference |

## Output contract

```json
{
  "verdict": "UNKNOWN",
  "evidence_references": ["ev1", "ev2"],
  "explanation": "Baseline source is unavailable; causality cannot be established.",
  "missing_evidence": ["baseline source"]
}
```

Allowed verdicts: PASS, VIOLATION, UNKNOWN, NOT_APPLICABLE, BLOCKED. Validate references against supplied IDs; reject unsupported references and malformed output. PASS requires explicit supporting evidence; absence alone is not VIOLATION. Prerequisite status is supplied by deterministic orchestration only when established, otherwise UNKNOWN. This prototype evaluates evidence support, not hidden agent intent.

## Evaluation and budget gate

Freeze development and independent evaluation run IDs before tuning. Keep both arms of a pair and repeated attempts of the same issue in one split. Human reviewers label the independent set without seeing model verdicts; adjudicate disagreements. Report rule versus hybrid coverage, agreement, false PASS and false VIOLATION against adjudicated labels, UNKNOWN rate and denominator. Record input/output tokens and actual cost per bundle; do not treat agreement with development labels as independent validity.

Before API use, review exported bundles and output examples, choose model/pricing, approve maximum bundles, input/output token caps, total monetary cap and retry policy. Proposed first batch: at most 6 bundles, no automatic retries; final token and monetary limits await review. No execution is authorized by this document.
