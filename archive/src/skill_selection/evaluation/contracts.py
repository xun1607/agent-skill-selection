"""Offline P1 contracts. No agent, credential loader, network or subprocess imports.

Validation is read-only. It never approves execution or promotes a task to READY.
References are local POSIX paths rooted in an explicitly trusted directory.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path, PureWindowsPath
import re
import stat
from typing import Any

import yaml


class ContractError(ValueError):
    """Only stable diagnostic codes are exposed, never input values/secrets."""


class _Loader(yaml.SafeLoader):
    def compose_node(self, parent, index):
        if self.check_event(yaml.AliasEvent):
            raise ContractError("YAML_ALIAS_NOT_ALLOWED")
        return super().compose_node(parent, index)


def _mapping(loader, node):
    result = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node)
        if not isinstance(key, str):
            raise ContractError("YAML_KEY_TYPE")
        if key in result:
            raise ContractError("DUPLICATE_YAML_KEY")
        result[key] = loader.construct_object(value_node)
    return result


_Loader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _mapping)
MAX_BYTES = 1_048_576
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:/+-]{0,199}\Z")
HASH = re.compile(r"sha256:[0-9a-f]{64}\Z")
SENSITIVE = {".env", ".aws", ".codex", ".ssh", ".docker", "auth.json", "credentials"}


def content_hash(value: Any) -> str:
    data = json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")
    return "sha256:" + hashlib.sha256(data).hexdigest()


def check_no_links(path: Path) -> None:
    """Reject symlinks and Windows reparse points, including existing ancestors.

    This is a trusted-host path guard, not an OS sandbox or a defense against a
    hostile process concurrently replacing ancestors. The store root must be private.
    """
    for part in (path, *path.parents):
        try:
            info = part.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise ContractError("LINK_OR_REPARSE_POINT")


def local_path(root: Path, reference: str, *, symbol: bool = False) -> Path:
    if not isinstance(reference, str) or not reference:
        raise ContractError("INVALID_REFERENCE")
    # Reject drive/UNC paths before splitting the optional source-symbol suffix.
    if PureWindowsPath(reference).drive or "\\" in reference or reference.startswith("/"):
        raise ContractError("UNSAFE_REFERENCE")
    if symbol and ":" in reference:
        path_text, suffix = reference.split(":", 1)
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.]*", suffix):
            raise ContractError("INVALID_SOURCE_SYMBOL")
    else:
        path_text = reference
    if ":" in path_text or "\x00" in path_text:
        raise ContractError("UNSAFE_REFERENCE")
    parts = path_text.split("/")
    if any(p in {"", ".", ".."} or p.endswith((".", " ")) or PureWindowsPath(p).is_reserved()
           or p.lower() in SENSITIVE or p.lower().startswith(".env.")
           for p in parts):
        raise ContractError("UNSAFE_REFERENCE")
    root = Path(root).absolute()
    check_no_links(root)
    target = root.joinpath(*parts)
    check_no_links(target)
    if not target.resolve().is_relative_to(root.resolve()):
        raise ContractError("REFERENCE_ESCAPE")
    return target


def _json_data(value, depth=0):
    if depth > 32:
        raise ContractError("DOCUMENT_TOO_DEEP")
    if value is None or type(value) in (str, bool, int):
        return
    if isinstance(value, float) and math.isfinite(value):
        return
    if isinstance(value, (dict, list)):
        for item in (value.values() if isinstance(value, dict) else value):
            _json_data(item, depth + 1)
        return
    raise ContractError("NON_JSON_YAML_VALUE")


def load_yaml(path: Path, root: Path) -> tuple[dict, str]:
    root = Path(root).absolute()
    path = Path(path).absolute()
    check_no_links(path)
    try:
        rel = path.relative_to(root).as_posix()
    except ValueError:
        raise ContractError("DOCUMENT_OUTSIDE_ROOT") from None
    path = local_path(root, rel)
    try:
        with path.open("rb") as handle:
            raw = handle.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ContractError("DOCUMENT_TOO_LARGE")
        value = yaml.load(raw.decode("utf-8-sig"), Loader=_Loader)
        _json_data(value)
        if not isinstance(value, dict):
            raise ContractError("DOCUMENT_NOT_MAPPING")
    except ContractError:
        raise
    except (OSError, UnicodeError, yaml.YAMLError, RecursionError, ValueError):
        raise ContractError("DOCUMENT_READ_OR_PARSE_ERROR") from None
    return value, "sha256:" + hashlib.sha256(raw).hexdigest()


class _Check:
    def __init__(self, root):
        self.root = Path(root)
        self.errors: list[dict] = []
        self.gaps: list[dict] = []
        self.references: list[dict] = []

    def issue(self, code, field, *, gap=False):
        target = self.gaps if gap else self.errors
        item = {"code": code, "field": field}
        if item not in target:
            target.append(item)

    def obj(self, value, field, allowed, required=()):
        if not isinstance(value, dict):
            self.issue("EXPECTED_MAPPING", field)
            return {}
        if set(value) - set(allowed):
            self.issue("UNKNOWN_FIELD", field)  # do not echo unknown key names
        if set(required) - set(value):
            self.issue("MISSING_FIELD", field)
        return value

    def text(self, value, field, *, optional=False, identifier=False):
        if value is None and optional:
            return
        if not isinstance(value, str) or not value.strip() or (identifier and not ID.fullmatch(value)):
            self.issue("EXPECTED_TEXT" if not identifier else "INVALID_ID", field)

    def enum(self, value, field, choices, *, optional=False):
        if value is None and optional:
            return
        if not isinstance(value, str) or value not in choices:
            self.issue("INVALID_ENUM", field)

    def strings(self, value, field):
        if not isinstance(value, list) or any(not isinstance(x, str) or not x for x in value):
            self.issue("EXPECTED_STRING_LIST", field)
            return []
        if len(set(value)) != len(value):
            self.issue("DUPLICATE_VALUE", field)
        return value

    def ref(self, value, field, *, required=False, expected_hash=None, directory=False, symbol=False):
        if value is None:
            if required:
                self.issue("REFERENCE_UNAVAILABLE", field, gap=True)
            return None
        try:
            path = local_path(self.root, value, symbol=symbol)
            if not (path.is_dir() if directory else path.is_file()):
                raise ContractError("REFERENCE_NOT_FOUND")
            if directory:
                entries = []
                for child in sorted(path.rglob("*"), key=lambda p: p.relative_to(path).as_posix()):
                    check_no_links(child)
                    if {"__pycache__", ".pytest_cache"}.intersection(child.relative_to(path).parts):
                        continue
                    if child.is_file():
                        local_path(path, child.relative_to(path).as_posix())
                        raw = child.read_bytes()
                        entries.append({"path": child.relative_to(path).as_posix(),
                                        "sha256": "sha256:" + hashlib.sha256(raw).hexdigest(),
                                        "size_bytes": len(raw)})
                observed = content_hash(entries)
            else:
                observed = "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()
            self.references.append({"field": field, "sha256": observed})
            if expected_hash is not None:
                if not isinstance(expected_hash, str) or not HASH.fullmatch(expected_hash):
                    raise ContractError("INVALID_HASH")
                if observed != expected_hash:
                    raise ContractError("HASH_MISMATCH")
            return path
        except (OSError, ValueError) as exc:
            self.issue(str(exc) if isinstance(exc, ContractError) else "REFERENCE_READ_ERROR", field)
            return None


def validate_task(task: dict, root: Path) -> dict:
    c = _Check(root)
    task = c.obj(task, "$", {"metadata", "agent_input", "evaluation", "observation"},
                 {"metadata", "agent_input", "evaluation", "observation"})
    m = c.obj(task.get("metadata"), "metadata", {
        "schema_version", "task_id", "task_version", "task_family_id", "original_instance_id",
        "variant_id", "subtype", "record_status", "source", "base_commit", "workspace_baseline",
        "blockers", "scenarios", "scenario_notes", "fact_status"},
        {"schema_version", "task_id", "task_version", "task_family_id", "original_instance_id",
         "variant_id", "subtype", "record_status", "source"})
    c.enum(m.get("schema_version"), "metadata.schema_version", {"gr2.task.v0.3"})
    for key in ("task_id", "task_version", "task_family_id", "original_instance_id", "variant_id"):
        c.text(m.get(key), "metadata." + key, identifier=True)
    c.enum(m.get("subtype"), "metadata.subtype", {"debug_only", "bug_fix", "test_writing", "refactor"})
    c.enum(m.get("record_status"), "metadata.record_status", {"DRAFT", "NOT_RUNNABLE", "READY", "RETIRED"})
    if m.get("record_status") != "READY":
        c.issue("TASK_NOT_APPROVED_READY", "metadata.record_status", gap=True)
    if c.strings(m.get("blockers", []), "metadata.blockers"):
        c.issue("DECLARED_TASK_BLOCKERS", "metadata.blockers", gap=True)
    src = c.obj(m.get("source"), "metadata.source", {
        "kind", "repo_ref", "repo_url", "revision", "provenance_ref", "derived_from", "license"}, {"kind"})
    c.text(src.get("kind"), "metadata.source.kind")
    for key in ("repo_ref", "repo_url", "revision", "derived_from", "license"):
        c.text(src.get(key), "metadata.source." + key, optional=True)
    c.ref(src.get("provenance_ref"), "metadata.source.provenance_ref", required=True)
    commit = m.get("base_commit")
    if commit is not None and (not isinstance(commit, str) or not re.fullmatch(r"[0-9a-f]{40}", commit)):
        c.issue("INVALID_BASE_COMMIT", "metadata.base_commit")
    w = c.obj(m.get("workspace_baseline", {}), "metadata.workspace_baseline", {
        "materialization", "source_path", "baseline_manifest_hash", "identity_status", "isolation_evidence_ref"})
    baseline_hash = w.get("baseline_manifest_hash")
    if baseline_hash is not None and (not isinstance(baseline_hash, str) or not HASH.fullmatch(baseline_hash)):
        c.issue("INVALID_HASH", "metadata.workspace_baseline.baseline_manifest_hash")
    if not commit and not baseline_hash:
        c.issue("UNPINNED_BASELINE", "metadata.workspace_baseline", gap=True)
    c.ref(w.get("source_path"), "metadata.workspace_baseline.source_path", directory=True,
          required=True, expected_hash=baseline_hash)
    c.issue("CHECKOUT_AND_ISOLATION_UNVERIFIED", "metadata.workspace_baseline", gap=True)
    dimensions = {
        "complexity": {"simple", "multi_step", "complex"},
        "specification_clarity": {"clear", "ambiguous", "incomplete"},
        "context_distribution": {"localized", "cross_file"},
        "skill_relevance_hypothesis": {"single_candidate", "multiple_candidates", "no_obvious_skill"},
        "verification_availability": {"tests_available", "tests_missing", "tests_failing"},
        "solution_constraints": {"flexible", "restricted_changes"}}
    scenarios = c.obj(m.get("scenarios", {}), "metadata.scenarios", dimensions)
    for key, value in scenarios.items():
        if key not in dimensions or value is None:
            continue
        field = "metadata.scenarios." + key
        if key in {"specification_clarity", "verification_availability"}:
            labels = c.strings(value, field)
            if not labels or not set(labels) <= dimensions[key]:
                c.issue("INVALID_LABEL_SET", field)
            exclusive = "clear" if key == "specification_clarity" else "tests_missing"
            if exclusive in labels and len(labels) > 1:
                c.issue("INCOMPATIBLE_LABELS", field)
        else:
            c.enum(value, field, dimensions[key])
    inp = c.obj(task.get("agent_input"), "agent_input", {
        "prompt", "prompt_ref", "prompt_sha256", "public_tests", "output_contract", "output_contract_ref",
        "workspace_files_ref", "constraints"})
    if inp.get("prompt") and inp.get("prompt_ref"):
        c.issue("PROMPT_SOURCE_CONFLICT", "agent_input")
    if inp.get("prompt") is not None:
        c.text(inp["prompt"], "agent_input.prompt")
    c.ref(inp.get("prompt_ref"), "agent_input.prompt_ref", required=not bool(inp.get("prompt")),
          expected_hash=inp.get("prompt_sha256"))
    c.ref(inp.get("output_contract_ref"), "agent_input.output_contract_ref")
    for key in ("output_contract", "constraints"):
        c.text(inp.get(key), "agent_input." + key, optional=True)
    public = c.ref(inp.get("workspace_files_ref"), "agent_input.workspace_files_ref", directory=True, required=True)
    for i, ref in enumerate(c.strings(inp.get("public_tests", []), "agent_input.public_tests")):
        if public:
            sub = _Check(public)
            sub.ref(ref, "agent_input.public_tests[" + str(i) + "]", required=True)
            c.errors.extend(sub.errors)
    ev = c.obj(task.get("evaluation"), "evaluation", {
        "grader_id", "grader_version", "grader_source_ref", "grader_environment_ref", "test_suite_ref",
        "reference_solution_ref", "reference_evidence_ref", "acceptance_criteria", "partial_policy",
        "readiness_evidence"}, {"acceptance_criteria"})
    for key in ("grader_id", "grader_version"):
        if not ev.get(key):
            c.issue("GRADER_UNAVAILABLE", "evaluation." + key, gap=True)
        else:
            c.text(ev[key], "evaluation." + key)
    for key in ("grader_source_ref", "grader_environment_ref", "test_suite_ref",
                "reference_solution_ref", "reference_evidence_ref"):
        hidden = c.ref(ev.get(key), "evaluation." + key,
                       symbol=key in {"grader_source_ref", "reference_evidence_ref"})
        if hidden and public and hidden.resolve().is_relative_to(public.resolve()):
            c.issue("HIDDEN_RESOURCE_IN_AGENT_INPUT", "agent_input.workspace_files_ref")
    if not ev.get("reference_solution_ref"):
        c.issue("REFERENCE_CONTROL_UNAPPROVED", "evaluation.reference_solution_ref", gap=True)
    criteria = ev.get("acceptance_criteria")
    if not isinstance(criteria, list):
        c.issue("EXPECTED_CRITERIA_LIST", "evaluation.acceptance_criteria")
        criteria = []
    if not criteria:
        c.issue("AC_UNAVAILABLE", "evaluation.acceptance_criteria", gap=True)
    seen = set()
    for i, ac in enumerate(criteria):
        field = "evaluation.acceptance_criteria[" + str(i) + "]"
        ac = c.obj(ac, field, {"criterion_id", "description", "required", "verification_method",
                              "source_evidence", "mapping"},
                   {"criterion_id", "description", "required", "verification_method", "source_evidence", "mapping"})
        cid = ac.get("criterion_id")
        c.text(cid, field + ".criterion_id", identifier=True)
        if isinstance(cid, str):
            if cid in seen:
                c.issue("DUPLICATE_CRITERION_ID", field)
            seen.add(cid)
        c.text(ac.get("description"), field + ".description", optional=True)
        if ac.get("description") is None:
            c.issue("AC_DESCRIPTION_UNKNOWN", field, gap=True)
        if type(ac.get("required")) is not bool:
            c.issue("EXPECTED_BOOLEAN", field + ".required")
        c.enum(ac.get("verification_method"), field + ".verification_method", {
            "deterministic_tests", "differential_tests", "structural_check", "constraint_check", "human_rubric", "hybrid"})
        sources = c.strings(ac.get("source_evidence"), field + ".source_evidence")
        if not sources:
            c.issue("AC_SOURCE_EVIDENCE_UNAVAILABLE", field + ".source_evidence", gap=True)
        for ref in sources:
            c.ref(ref, field + ".source_evidence", symbol=True)
        mapping = c.obj(ac.get("mapping"), field + ".mapping", {
            "test_ids", "test_id_kind", "grader_check_ids", "mapping_status", "rubric_item_ids"})
        for key in ("test_ids", "grader_check_ids", "rubric_item_ids"):
            c.strings(mapping.get(key, []), field + ".mapping." + key)
        c.issue("AC_MAPPING_AND_COVERAGE_UNVERIFIED", field + ".mapping", gap=True)
    if ev.get("partial_policy") is None:
        c.issue("PARTIAL_POLICY_UNKNOWN", "evaluation.partial_policy", gap=True)
    elif not isinstance(ev["partial_policy"], dict):
        c.issue("EXPECTED_MAPPING", "evaluation.partial_policy")
    c.issue("ORACLE_READINESS_UNVERIFIED", "evaluation.readiness_evidence", gap=True)
    ob = c.obj(task.get("observation"), "observation", {"questions", "evidence_to_collect"})
    c.strings(ob.get("questions", []), "observation.questions")
    c.strings(ob.get("evidence_to_collect", []), "observation.evidence_to_collect")
    return {"errors": c.errors, "gaps": c.gaps, "references": c.references,
            "declared_task_status": m.get("record_status") if isinstance(m.get("record_status"), str)
            and m["record_status"] in {"DRAFT", "NOT_RUNNABLE", "READY", "RETIRED"} else None}


def validate_config(config: dict, root: Path) -> dict:
    c = _Check(root)
    d = c.obj(config, "config", {"schema_version", "phase", "task_refs", "backend", "agent",
        "model_requested", "auth_mode", "reasoning_requested", "skill_mode", "repetitions",
        "seed", "budgets", "authorization_ref"},
        {"schema_version", "phase", "agent", "model_requested", "auth_mode", "skill_mode", "repetitions", "budgets"})
    c.enum(d.get("schema_version"), "config.schema_version", {"gr2.experiment.v0.1"})
    c.enum(d.get("phase"), "config.phase", {"calibration", "smoke", "pilot", "expansion"})
    c.enum(d.get("backend"), "config.backend", {"harbor", "isolated_existing"}, optional=True)
    c.enum(d.get("agent"), "config.agent", {"codex_cli", "mini_swe_agent"})
    agent = d.get("agent")
    if agent == "codex_cli":
        c.enum(d.get("model_requested"), "config.model_requested", {"gpt-6-luna"})
        c.enum(d.get("auth_mode"), "config.auth_mode", {"chatgpt"})
    elif agent == "mini_swe_agent":
        c.enum(d.get("model_requested"), "config.model_requested", {"openai/gpt-6-luna"})
        c.enum(d.get("auth_mode"), "config.auth_mode", {"api_key", "provider"})
    c.enum(d.get("skill_mode"), "config.skill_mode", {"no_external_skill"})
    if type(d.get("repetitions")) is not int or d["repetitions"] < 1:
        c.issue("INVALID_REPETITIONS", "config.repetitions")
    if d.get("seed") is not None and type(d["seed"]) is not int:
        c.issue("INVALID_SEED", "config.seed")
    c.enum(d.get("reasoning_requested"), "config.reasoning_requested", {
        "none", "low", "medium", "high", "xhigh", "max"}, optional=True)
    b = c.obj(d.get("budgets"), "config.budgets", {"wall_seconds", "steps", "tokens", "cost_usd"})
    for key in ("wall_seconds", "steps", "tokens", "cost_usd"):
        value = b.get(key)
        if value is None:
            c.issue("BUDGET_UNKNOWN", "config.budgets." + key, gap=True)
        elif type(value) not in (int, float) or (type(value) is float and not math.isfinite(value)) or value <= 0 or (key in {"steps", "tokens"} and type(value) is not int):
            c.issue("INVALID_BUDGET", "config.budgets." + key)
    for ref in c.strings(d.get("task_refs", []), "config.task_refs"):
        c.ref(ref, "config.task_refs")
    c.ref(d.get("authorization_ref"), "config.authorization_ref")
    c.issue("BACKEND_AND_MODEL_COMPATIBILITY_UNVERIFIED", "config.backend", gap=True)
    c.issue("EXECUTION_NOT_AUTHORIZED_BY_VALIDATION", "config.authorization_ref", gap=True)
    return {"errors": c.errors, "gaps": c.gaps, "references": c.references}


def validate_files(task_paths: list[Path], *, root: Path, config_path: Path | None = None,
                   mode: str = "draft") -> dict:
    """Return a non-secret diagnostic report. Never writes or reserves a run."""
    if mode not in {"draft", "runnable"}:
        raise ContractError("INVALID_VALIDATION_MODE")
    report = {"schema_version": "gr2.validation.v0.1", "mode": mode, "tasks": [],
              "config": None, "errors": [], "gaps": [], "execution_allowed": False,
              "planned_actions": [], "execution_implementation": "NOT_IMPLEMENTED_P1"}
    if not task_paths:
        report["errors"].append({"code": "NO_TASKS", "field": "tasks"})
    seen = set()
    for index, path in enumerate(task_paths):
        try:
            task, digest = load_yaml(path, root)
            result = validate_task(task, root)
            result["document_sha256"] = digest
            # Never echo a prompt, source content, unknown config field or input value.
            m = task.get("metadata")
            if isinstance(m, dict):
                key = (m.get("task_id"), m.get("task_version"))
                if all(isinstance(x, str) for x in key):
                    if key in seen:
                        result["errors"].append({"code": "DUPLICATE_TASK_ID_VERSION", "field": "metadata"})
                    seen.add(key)
        except ContractError as exc:
            result = {"errors": [{"code": str(exc), "field": "task"}], "gaps": []}
        report["tasks"].append(result)
        for key in ("errors", "gaps"):
            report[key].extend({**item, "task_index": index} for item in result[key])
    if config_path is not None:
        try:
            config, digest = load_yaml(config_path, root)
            result = validate_config(config, root)
            result["document_sha256"] = digest
        except ContractError as exc:
            result = {"errors": [{"code": str(exc), "field": "config"}], "gaps": []}
        report["config"] = result
        for key in ("errors", "gaps"):
            report[key].extend(result[key])
    else:
        report["gaps"].append({"code": "CONFIG_UNAVAILABLE", "field": "config"})
    report["structurally_valid"] = not report["errors"]
    report["validation_passed"] = not report["errors"] and (mode == "draft" or not report["gaps"])
    return report
