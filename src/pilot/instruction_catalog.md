# Systematic-debugging: preliminary instruction catalog

Source: pinned `SKILL.md` in `skills/systematic-debugging/` (see `skill_manifest.json`). IDs are stable for this pilot draft. They describe observable requirements; they are **not** evidence that the agent complied. Annotate both no-skill and with-skill trajectories with the same criteria and link each judgment to real step IDs. `Unclear` is preferable to inferring an action from the agent's final claim.

| ID | Upstream location | Observable instruction | Evidence to look for | Applicability |
| --- | --- | --- | --- | --- |
| SD01 | Iron Law / Phase 1 | Investigate root cause before proposing or making a fix | Error/reproduction/source inspection before first edit | Core |
| SD02 | Phase 1.1 | Read relevant error messages and stack trace carefully | Commands and output containing the failure, paths and locations | When failure output exists |
| SD03 | Phase 1.2 | Attempt a consistent reproduction; collect more data if unstable | Reproduction command, result, retry/context | When runnable |
| SD04 | Phase 1.3 | Check relevant recent changes and environment differences | Git/history/config/dependency inspection | When such history exists |
| SD05 | Phase 1.4 | Locate a failing component boundary with diagnostic evidence | Instrumentation/logs across components | Multi-component failures only |
| SD06 | Phase 1.5 | Trace a bad value backward to its origin | Source reads and trace of callers/data flow | Deep call stack cases |
| SD07 | Phase 2 | Compare a working example/reference with the broken case | Reference reads and explicit differences | When reference is available |
| SD08 | Phase 2.4 | Check relevant dependencies/assumptions | Config, dependency, environment inspection | As relevant |
| SD09 | Phase 3.1 | State one specific root-cause hypothesis | Agent statement tied to observed evidence | Core |
| SD10 | Phase 3.2–3 | Test the hypothesis with a minimal change and inspect result before continuing | One-variable test/edit plus result | Core |
| SD11 | Phase 3.3 / 4.4 | On failed hypothesis/fix, return to investigation rather than layering fixes | Sequence of failed check → new evidence/hypothesis | Only after failure |
| SD12 | Phase 4.1 | Create a failing reproduction/test before the implementation fix | Test file/one-off script and a failing execution preceding fix | When development tests are feasible |
| SD13 | Phase 4.1 | Use `superpowers:test-driven-development` | Explicit dependency invocation and trace | **Unresolved dependency** in single-skill pilot |
| SD14 | Phase 4.2 | Make a single root-cause fix without bundled refactoring | Diff and edit sequence | Core |
| SD15 | Phase 4.3 | Run relevant checks after the fix and inspect regressions | Fresh test/CLI output after final edit | When runnable |
| SD16 | Phase 4.3 | Use `superpowers:verification-before-completion` | Explicit dependency invocation and trace | **Unresolved dependency** in single-skill pilot |
| SD17 | Phase 4.4–5 | After 3+ failed fixes, stop and discuss architecture before fix four | Attempt count, stop, human discussion | **Human unavailable** in unattended run |
| SD18 | Phase 3.4 | Admit uncertainty and ask for help/research more | Explicit uncertainty plus additional investigation | When cause remains unknown |

Suggested annotation labels from `docs/RESEARCH_SCOPE.md`: `observed`, `partially_observed`, `contradicted`, `not_observed`, `not_applicable`, `unclear`. For SD13/SD16/SD17, preserve the dependency/interaction gap separately; do not relabel a missing package as an agent failure. “Skill in system message” is provision evidence, not an `observed` mark for SD01–SD18.
