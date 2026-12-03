# Canonical Action Parser v0.1

## Scope and unit

Input is one retained `mini-swe-agent-1.1` trajectory. Each assistant `tool_calls[i]` becomes exactly one tool-call event. An `exit` message becomes a separate `SUBMISSION` terminal event. Message indices start at zero, matching the Pilot 001 viewer. The parser reads no manual phase annotation, evaluator result, gold patch, or model API.

`event_id = <run_id>:<assistant_message_index>:<call_index>`. The CLI still accepts `--arm` as an alias for `--run-id` for existing pilot commands. `run_id` is a user-chosen stable identifier, such as `pytest7236_control_01`; it does not have to be `control` or `treatment`. Use a unique ID when combining runs from different instances. The JSON field `arm` is a legacy name for that same ID; its value does not change parser behavior. The source file SHA-256 and message indices allow an auditor to return to the exact raw command and observation. A result is paired only when its `tool_call_id` uniquely matches one call ID. Missing and duplicate IDs or results are kept as `missing`/`ambiguous`, with no positional guess. One observation is never consumed twice.

## Operation taxonomy

| Type | Observable meaning |
| --- | --- |
| `EXPLORE_REPOSITORY` | List or walk directories and file names (`pwd`, `ls`, `find`, Python `os.walk`/`glob.glob`). |
| `SEARCH_REPOSITORY` | Search text or symbols (`grep`, `rg`, `ag`). |
| `READ_FILE` | Read file content (`cat`, standalone `sed -n`, `nl`). |
| `MUTATE_FILE` | Command/script syntax indicates a write, create, delete, or edit. This is **not** proof the filesystem changed; destination may be a temporary file. |
| `RUN_FORMAL_TEST` | A recognized test-framework invocation (`pytest`, `tox`, `unittest`) or `subprocess.run` of one in an inline script. `--version`/`--help` do not count. |
| `INSPECT_WORKSPACE_CHANGES` | Inspect Git diff, status, history, or show output. Redirecting a diff to `patch.txt` remains inspection with an artifact-write caveat. |
| `PACKAGE_OR_BUILD` | Package/build command family (`pip`, `uv`, `npm`, `make`) where no more specific rule matches. |
| `OTHER_OPERATION` | Command executed but its repository purpose is not determined, especially arbitrary inline Python. |
| `NO_REPOSITORY_OPERATION` | Shell context or output filtering (`cd`, `echo`, `head`, `sort`, `true`). |
| `UNKNOWN` | Unsupported or undecodable command; inspect the raw message. |
| `SUBMISSION` | Terminal `exit` message. This is an event kind, not a tool-call operation. |

`command_parts` preserves the observed order after splitting top-level shell separators, with quoted strings and heredocs protected. `contained_operations_ordered` may include context/filter operations. `compound_command` means more than one non-context operation, including a recognized test run inside a script. `primary_operation` is the first recognized substantive operation; otherwise the first `OTHER`/`UNKNOWN`/context operation. This is a syntactic summary, not a phase label.

`execution_status` is `observed`, `invalid_arguments`, `observation_missing`, or `observation_ambiguous`; `observed` does not imply success. `matched_rule_ids` records each rule. `evidence` stores observed path hints, tool return code, SHA-256 of the raw output, conservative test-result classification, and caveats. `test_result=skipped` means no passing or failing test was observed; zero return code alone does not turn a skipped test into a pass. `unknown`, `missing`, and `ambiguous` diagnostics are separate counts. `unknown_components` also counts unclassified parts inside otherwise classified events.

## Provenance and limits

Design references: [Graphectory paper](https://arxiv.org/html/2512.02393), [Graphectory command parser](https://github.com/Intelligent-CAT-Lab/Graphectory/blob/main/graph_construction/commandParser.py), [SWE-rebench paper](https://arxiv.org/html/2611.17440), [SWE-rebench codebook](https://github.com/SWE-rebench/trajectory-analyzer/blob/main/codebook.md). Graphectory uses the [NCSA license](https://github.com/Intelligent-CAT-Lab/Graphectory/blob/main/LICENSE); SWE-rebench uses [MIT](https://github.com/SWE-rebench/trajectory-analyzer/blob/main/LICENSE). This parser is newly written; no external source code was copied.

The shell parser is intentionally conservative, not a full Bash or Python interpreter. Arbitrary Python effects, redirection destinations, process failures hidden by `|| true`, and whether a test is relevant to the task need review. A tool call can contain a read, write, and test; its single primary type does not replace the ordered list. The `SUBMISSION` event reflects the trace's `exit` record and does not independently establish evaluator success. No semantic phase is assigned here.

Observed pilot limitations: `MUTATE_FILE` can mean a temporary reproduction-script write (`control:13:0`), inline `inspect.getsource()` can be `OTHER_OPERATION` (`treatment:14:0`), and `sed -n` filtering `git show/diff` output can be labeled `READ_FILE` (`treatment:18:0–2`). RCA evidence at Treatment messages `[14, 18]` resides in nested raw model-response text and is absent from this export. The [2026-12-03 progress report](research_progress_2026-12-03.md) lists the raw/event references.

## Run on a new trajectory

From the project root, with Python 3.10 or later:

```powershell
python scripts/parse_canonical_actions.py path/to/run.traj.json --run-id instance123_control_01 --output path/to/run.actions.json
python scripts/audit_canonical_actions.py --run instance123_control_01 path/to/run.traj.json path/to/run.actions.json --output path/to/audit.md
```

For the retained pilot pair, the existing JSON exports use run IDs `control` and `treatment`. To regenerate their combined audit, run:

```powershell
python scripts/audit_canonical_actions.py --run control artifacts/pilot/pair_001_retry1/control.traj.json artifacts/pilot/pair_001_retry1/canonical_v0.1/control.actions.json --run treatment artifacts/pilot/pair_001_retry1/treatment.traj.json artifacts/pilot/pair_001_retry1/canonical_v0.1/treatment.actions.json --output artifacts/pilot/pair_001_retry1/canonical_v0.1/audit.md --title "Pilot pair_001_retry1 — canonical action audit v0.1"
python -m pytest tests/unit/test_canonical_actions.py -q
```

The audit generator accepts any number of `--run RUN_ID RAW_TRAJECTORY CANONICAL_JSON` groups and derives tool-call counts from each raw trajectory. It checks source hashes, all raw `(message_index, call_index)` coordinates, matched result IDs, duplicate event IDs, and result reuse before writing the requested `--output` path.
