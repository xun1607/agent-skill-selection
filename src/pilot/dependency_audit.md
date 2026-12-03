# Systematic-debugging dependency audit

Scope: the byte-identical Superpowers package in `skills/systematic-debugging/`, pinned to commit `b739a8af570e10a95898f2bdf6cec97467fa6c12`. Evidence for all 11 files and their hashes is in `skill_manifest.json`. This audits the package and the existing mini-SWE-agent integration; it does not claim that a pilot run has already exercised it.

## Direct file references

| Reference | Source in `SKILL.md` | Present in package? | How the agent can find it |
| --- | --- | --- | --- |
| `root-cause-tracing.md` | Phase 1; Supporting Techniques | Yes | `SKILL.md` says “in this directory”; after provisioning: `.agent_skills/systematic-debugging/root-cause-tracing.md` |
| `defense-in-depth.md` | Supporting Techniques | Yes | Same package directory |
| `condition-based-waiting.md` | Supporting Techniques | Yes | Same package directory |

Transitive references: `root-cause-tracing.md` names `find-polluter.sh`; `condition-based-waiting.md` names `condition-based-waiting-example.ts`. Both exist in the package. `CREATION-LOG.md` and four `test-*.md` files are also present in the upstream package but are not needed to follow the task instructions. The restored 11-file directory matches the pinned source byte for byte. The MIT license is saved separately as `UPSTREAM-LICENSE.txt`, so it does not change the package hash.

**Access is conditional on the chosen injection actually running.** The existing mini-SWE-agent `SkillPackage.provision()` copies every file to `.agent_skills/systematic-debugging/` inside the task environment and checks each SHA-256. `swebench_single.py` places the complete `SKILL.md` and the package path in the initial system message. Thus the agent has a known relative path and shell access under that runner design. The current console adapter still rejects `fixed-skill`, and no pilot run has yet verified provision/read events for this snapshot. A successful provision proves availability, not that the agent read a reference or followed its instruction.

## Other skill dependencies

`SKILL.md` explicitly calls `superpowers:test-driven-development` when writing a failing test (Phase 4.1) and `superpowers:verification-before-completion` before claiming success (Phase 4.3). Neither skill is part of this single-skill package. They must **not** be assumed loaded just because their names appear. Adding them only to the with-skill arm would change the intervention from one skill to three skills. For this pilot they remain unresolved instructions, to be recorded as such during annotation. If full adherence to the upstream skill is required, the researcher must first approve a different intervention design and snapshot both dependencies.

## Tools, runtime, and human interaction

The core four-phase process needs repository and test access plus a shell. It names no proprietary API. Examples mention `git`, `npm`, `grep`, `security`, `codesign`, and a TypeScript polling helper; these illustrate particular debugging situations and are not universal prerequisites. The optional `find-polluter.sh` needs Bash, POSIX `find`/`sort`/`wc`/`tr`, and `npm test`; it is relevant to JS test pollution, not a general Python SWE-bench task. `condition-based-waiting-example.ts` is an example, not a runtime library required by the agent. Do not execute helper scripts merely because they are packaged.

Human interaction is explicit after three failed fixes: the skill says to discuss the architecture with a human before trying fix four. It also says to ask for help when the cause is not understood. An unattended SWE-bench run cannot satisfy a live discussion; record this as a stop/termination or unmet instruction, and do not claim the agent completed that step.

## SWE-bench applicability

| Instruction or example | Pilot assessment |
| --- | --- |
| Reproduce the bug, inspect errors/recent changes, form and test a hypothesis | Generally feasible when the task environment has a runnable reproduction; if absent, record `not_applicable` or `unclear` with evidence. |
| Create a failing test before fixing | Feasible only if task time, dependencies, and writable development tests permit it. The independent SWE-bench grader is not an agent-editable test. |
| Read a working reference completely | Conditional on an accessible reference in the task checkout; external network material is not assumed available. |
| Use the two named Superpowers skills | Not feasible under the selected single-package intervention as currently provisioned. |
| Discuss architecture with a human after 3+ failed fixes | Not feasible during an unattended run. |
| Run macOS signing commands or the JS polluter script | Illustrative/conditional; not applicable to ordinary Linux/Python SWE-bench bug tasks. |

## Injection decision for the pilot

Use the existing runner's **`--fixed-skill-package`** path with the exact 11-file snapshot, and keep the ordinary agent loop in both arms. The no-skill arm receives no package; the with-skill arm receives only this package. Keep task, prompt, model, runner config, environment, tool access and budgets identical. Capture the package snapshot/hash, initial system message, raw trajectory, `skill_evidence.json`, patch and evaluator result. The runner reports `provided` and `exposed_in_initial_system_message`; manual trajectory review decides instruction utilization. Do not use the legacy `--skill-mode enforced` wrapper because its gates would introduce another behavioral intervention.

This is a design choice, **not an executable command from the current console**: `src/skill_selection/console/launch.py::validate_request` currently rejects `fixed-skill`, and `agent_command()` does not append `--fixed-skill-package`. Task/model/budget selection and a live provision check are still outstanding.
