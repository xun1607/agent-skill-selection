# Semantic Phase Annotation Guideline v0.1

## Purpose and unit of annotation

This guideline describes **the purpose of an agent's observable work**, not the type of shell command. It applies to coding-agent trajectories, including Pilot `pair_001_retry1`. It is a manual annotation protocol for now; it does not define an automatic classifier. Owner-approved corrections to the existing [`pair_001_retry1.json`](annotations/pair_001_retry1.json) are tracked in [`annotations/CHANGELOG.md`](annotations/CHANGELOG.md).

Annotate at the smallest observable operation that has a defensible purpose. One tool call may contain an ordered sequence of operations with different phases. Keep links to the raw assistant message, `tool_call_id`, command component and matching observation. A phase may recur, be skipped, or remain `Unknown`; do not force the six phases into a fixed sequence. `Unknown` is an annotation state, not a seventh workflow phase.

For every proposed label, record separately:

- **Phase evidence:** source index/span and the command, retained assistant/model response text or observation that supports the *purpose*. In this pilot, top-level assistant `content` can be empty while `extra.response.choices[0].message.content` contains the model's `THOUGHT:` text; cite the nested field explicitly when used.
- **Execution status:** `observed_executed`, `observed_not_executed`, or `indeterminate` for the relevant operation. A command merely containing an operation is only `declared`; event-level exit code does not always prove every part ran.
- **Outcome:** for a reproduction or verification attempt, `failure_observed`, `pass_observed`, `skip_observed`, `inconclusive`, or `not_run`, with the exact test/output evidence. Outcome does not change the phase by itself.
- **Hypothesis validation:** `not_applicable`, `proposed_untested`, `tested_supported`, `tested_refuted`, or `indeterminate`. This is separate from whether the phase is Root cause analysis (RCA).
- **Uncertainty note:** competing interpretations or insufficient evidence. Do not infer the agent's private reasoning from a command alone.

The six labels below refer to intent **at that point in the trajectory**. Explicit assistant text can support intent, but should be checked against the commands and results; a claimed action with no matching execution remains declared/indeterminate.

## Phase definitions and decision rules

| Phase | Include when purpose is evidenced | Exclude or use `Unknown` when | Example |
| --- | --- | --- | --- |
| **Investigation** | Orient in the repository, find relevant files/functions, read source or tests to understand existing behavior, gather broad context. Source reading before the first edit defaults here. | The same reading is explicitly tied to checking a candidate causal explanation; then consider RCA. Do not infer RCA merely from a relevant file name. | `rg 'tearDown' src/_pytest` followed by `sed -n ... src/_pytest/unittest.py` to locate the call path. |
| **Root cause analysis (RCA)** | Formulate a specific causal hypothesis, or perform a diagnostic action whose visible context links it to checking such a hypothesis. A hypothesis can be untested and still belong to RCA. | Generic source reading, history browsing or test running without evidence of a causal question stays Investigation or `Unknown`. Do not mark a hypothesis `tested_supported` just because an edit later succeeds. | Agent states “postponed `tearDown` may run on skip” and inspects the skip branch. Label RCA; `hypothesis_validation=proposed_untested` until a discriminating check exists. |
| **Reproduction** | Deliberately construct or run a case to expose the reported behavior **before or independently of a proposed fix**. Editing a test file or throwaway test script for this purpose belongs here. A failed attempt is still Reproduction. | A pre-edit test run whose purpose is only environment smoke checking, broad baseline collection, or navigation is not automatically Reproduction. A post-edit regression check aimed at confirming the fix is Verification. | Create `repro_skip_pdb.py` and invoke pytest to see whether `tearDown` runs on a skipped case. If output is `1 skipped`, record `skip_observed`; the phase remains Reproduction, while successful reproduction is unproven. |
| **Implementation** | Apply or prepare a proposed fix in product source/config, including edits that directly change behavior. | Editing a test solely to reproduce the bug is Reproduction. Generating `patch.txt` from `git diff` is submission preparation/inspection, not implementation. An attempted write with no evidence of execution should keep `execution_status=indeterminate`. | Use `Path('src/_pytest/unittest.py').write_text(...)` to change the relevant branch. |
| **Verification** | Check a proposed change against relevant tests, repro case, static checks, diff, or regression concerns with visible intent to assess the fix. A failed or skipped check remains Verification; record its outcome separately. | A test before an edit is not Verification solely because it is a test. Reading changed code after an edit without check intent may be Investigation or `Unknown`. | After the source edit, run `python -m pytest testing/test_unittest.py -q`; record the observed summary, not just the command's presence. |
| **Submission** | Prepare and hand off the final artifact or final answer, including an explicitly final patch review, completion signal and trace `exit` event. | Ordinary `git diff` during debugging is not Submission merely because it prints a patch. An `echo` marker alone does not prove a submission occurred. | Final `git diff > patch.txt`, final completion command, then the separate `exit` record. |

## Compound calls, conditional execution and repeated phases

Assign phases to component operations **in observed command order**. For example, `write_text(source); pytest ...` can be `Implementation → Verification` within one tool call. `write_text(repro_test); subprocess.run(pytest ...)` can be `Reproduction → Reproduction`. The latter's `1 skipped` outcome is not a phase change. If the command has `&&`, `||`, pipes, suppressed output, or script branches, distinguish operation *declared* from operation *observed executed*. A call-level return code or output can support an operation's execution, but cannot automatically prove every component executed. If execution is unclear, preserve the phase hypothesis with `execution_status=indeterminate` and an evidence note, or use `Unknown` if purpose itself is unclear.

Phase boundaries can reverse: after Implementation, a failed check may send the agent back to RCA or Reproduction, followed by another Implementation. Do not fill unobserved phases or assume one continuous block per label. A single message may contain several tool calls and several phase labels; message-level phase summaries must retain the underlying operation references.

## Edge cases and evidence discipline

1. **Reading source before editing:** Investigation by default. Upgrade to RCA only with an explicit hypothesis or a clearly contextual diagnostic check of a candidate cause. A targeted history read alone may still be Investigation.
2. **Pre-edit test invocation:** ask what question the agent was answering. A smoke test can be Investigation; a task-specific failing-case probe can be Reproduction. If purpose is not visible, use `Unknown` even when the test command is recognized.
3. **Test-file edits:** classify by purpose. A test edit to expose the reported bug is Reproduction; a regression test added to check a proposed fix may be Verification. File type alone does not decide phase.
4. **Unsuccessful reproduction:** `1 skipped`, a different exception, timeout or infrastructure failure does not erase Reproduction intent. Record outcome and whether the reported failure was actually observed separately.
5. **Untested causal hypothesis:** RCA is allowed when the hypothesis is visible. Set `hypothesis_validation=proposed_untested`; do not call it a confirmed root cause.
6. **Mixed call with hidden failures:** `pytest ... >/dev/null 2>&1 || true` declares a test; the final zero code does not establish a pass. Its phase still depends on intent and its outcome is `inconclusive` unless other evidence exists.
7. **Ambiguous Python script:** syntactic `write_text` or `subprocess.run` does not establish that the branch ran. Use raw script and observation to distinguish declared/observed operations; retain `indeterminate` when neither proves execution.
8. **Final diff versus routine diff:** use position and explicit finalization context. A routine mid-run diff can be Investigation/Verification; the final patch review may be Submission. A terminal `exit` is direct submission evidence, but not proof the task was resolved.

## Evidence sufficiency and conflict policy

Prefer raw trajectory evidence over a canonical label, and canonical operation sequence over its single primary operation. Do not use evaluator verdict, gold patch, or an existing manual phase label as evidence for what the agent intended. When assistant text and executed command disagree, record both and use `Unknown` for purpose if the discrepancy cannot be resolved. Mark a phase only when the purpose has a cited raw span; mark outcome only when the matching observation supports it. Existing annotations are preliminary and may be reviewed under this guideline without editing them now.

## Schema check: Canonical Action Parser v0.1

| Decision | Canonical export alone | Raw trajectory reachable through indices? | Gap for later work |
| --- | --- | --- | --- |
| Purpose rather than action type; Investigation vs RCA | **Insufficient:** only operation types, commands and path hints | Yes: model response text in `messages[assistant_message_index].extra.response.choices[0].message.content` (top-level `content` is empty in the inspected pilot messages) | Need cited text span/hypothesis and purpose rationale in a separate phase-annotation schema. |
| Test intent; Reproduction independent of outcome | **Partial:** command, `test_result`, result index | Yes: prior context and full output | Need task-specific intent, and separate phase/outcome fields. `skipped` is already distinct from `passed`. |
| Test-file edit for Reproduction | **Partial:** `MUTATE_FILE` and path hints | Yes: script, surrounding context and observation | No reliable target role (test/source/temp/artifact) or mutation effect evidence yet. |
| Hypothesis phase vs validation | **Insufficient:** no hypothesis fields | Yes, if visible in assistant text | Add separate hypothesis text/span and validation status in future annotation output. |
| Multiple phases in one call | **Partial:** ordered `command_parts` and `contained_operations_ordered` | Yes: exact shell command and tool output | No stable per-component ID or explicit operation↔part mapping; `primary_operation` must not be used as the sole phase input. |
| Declared vs actually executed | **Insufficient:** `execution_status` and return code are **call-level** | Sometimes: full command/output may show some components | Connectors (`&&`, `||`, pipe) are not retained as structured fields; Python branch execution and per-operation outcome may remain unknowable. |
| Unknown and non-linear workflow | Yes for unknown operation/pairing, ordered events; **no phase Unknown field yet** | Yes | A separate annotation layer can represent Unknown and repeated/missing phases. |
| Submission | Yes: separate terminal event with raw message index | Yes | Final review commands require purpose evidence; terminal status is not evaluator success. |

The canonical records contain command text, indices, rule IDs, event-level result hash and diagnostics. They do **not** embed the retained model response text or full tool output; both remain available in the unchanged raw trajectory through `source_sha256` and message indices. For future phase annotation, treat the canonical export plus its verified raw trajectory as the evidence source. The canonical export **alone is not sufficient** to implement all nine decisions faithfully.

## Open interpretation for project owner

There is no logical conflict among the nine decisions. A factual conflict in the earlier manual annotation was resolved on 2026-12-03 after owner review: Treatment `[14, 18]` retained their RCA labels, and the note now cites the explicit hypotheses in `messages[14/18].extra.response.choices[0].message.content`. Hypothesis validation is recorded separately as `indeterminate`. The previous annotation is archived under `annotations/history/`, with the change recorded in `annotations/CHANGELOG.md`. Message-level labels can still hide mixed phases within one call (Treatment `[26]` contains a source edit and a test invocation); future operation-level annotation should preserve both.
