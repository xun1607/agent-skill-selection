"""Read-only command and observation helpers shared by the BR and historical checkers."""
from __future__ import annotations

import posixpath
import re
from collections import Counter
from typing import Any

_TEST = re.compile(r"(?:^|\s)(?:python(?:\d+(?:\.\d+)?)?\s+-m\s+pytest|pytest|py\.test|tox)(?=\s|$)", re.I)
_SCRIPT_TEST = re.compile(r"\bsubprocess\.(?:run|call|check_call|check_output)\s*\(.*?['\"]pytest['\"]", re.S)
_PY_SCRIPT = re.compile(r"(?:^|\s)python(?:\d+(?:\.\d+)?)?\s+(?:\S*/)?(?:repro|test)_\w+\.py\b", re.I)
_SOURCE_PATH = re.compile(r"(?:Path\s*\(\s*|['\"])(['\"])?((?:/testbed/)?(?:src|settlement)/[\w./-]+\.py)['\"]", re.I)
_BARE_SOURCE_PATH = re.compile(r"(?<![\w./-])((?:/testbed/)?(?:src|settlement)/[\w./-]+\.py)\b", re.I)
_PATH_LITERAL = re.compile(r"(?:pathlib\.)?Path\s*\(\s*['\"]([^'\"]+\.py)['\"]\s*\)")
_PY_FILE = re.compile(r"(?<![\w.-])((?:/tmp/|\.?/?[\w./-]*/)?[\w-]+\.py)\b")
_SUMMARY = re.compile(r"\b(\d+)\s+(passed|failed|error|errors|skipped)\b", re.I)


def _observation(message: dict[str, Any] | None) -> tuple[int | None, str | None, bool]:
    if message is None:
        return None, None, False
    extra = message.get("extra") or {}
    content = str(message.get("content") or "")
    output = extra.get("raw_output")
    if not isinstance(output, str):
        match = re.search(r"<output>(.*?)</output>", content, re.S)
        output = match.group(1) if match else content
    code = extra.get("returncode")
    if not isinstance(code, int):
        match = re.search(r"<returncode>\s*(-?\d+)\s*</returncode>", content)
        code = int(match.group(1)) if match else None
    executed = "action was not executed" not in content.lower()
    return code, output, executed


def _outcome(output: str | None, executed: bool) -> tuple[str, bool | None]:
    if not executed:
        return "NOT_EXECUTED", False
    if output is None or not output.strip():
        return "UNKNOWN", None
    counts: Counter[str] = Counter()
    for number, kind in _SUMMARY.findall(output):
        counts[kind.lower().rstrip("s")] += int(number)
    if counts["error"]:
        # An error may occur during collection, setup, teardown, or inside the
        # test body. Aggregate output alone cannot establish body execution.
        return "ERROR", None
    if counts["failed"]:
        return "FAIL", True
    if counts["passed"]:
        return "PASS", True
    if counts["skipped"]:
        return "SKIPPED", False
    if re.search(r"\b(?:SyntaxError|ImportError|ModuleNotFoundError|internal error|collection error|connection refused|timed out|no tests collected)\b", output, re.I):
        return "ERROR", False
    return "UNKNOWN", None


def _normalize_target(path: str) -> str:
    return posixpath.normpath(path.replace("\\", "/"))


def _test_target(part: str) -> str | None:
    # A Python subprocess may use str(p); resolve its local Path literal.
    path = _PATH_LITERAL.search(part)
    if _SCRIPT_TEST.search(part) and path:
        return _normalize_target(path.group(1))
    if _TEST.search(part) or _PY_SCRIPT.search(part):
        # Prefer the last .py token, which is usually pytest's explicit target.
        files = _PY_FILE.findall(part.split("<<", 1)[0])
        if files:
            return _normalize_target(files[-1])
        if path:
            return _normalize_target(path.group(1))
    return None


def _test_invoked(part: str) -> bool:
    if re.match(r"\s*(?:echo|printf|cat)\b", part):
        return False
    if re.search(r"(?:--version|--help|\s-h\b)", part):
        return False
    return bool(_TEST.search(part) or _SCRIPT_TEST.search(part) or _PY_SCRIPT.search(part))


def _source_edit(part: str) -> list[str]:
    if not re.search(r"\.write_(?:text|bytes)\s*\(|\bopen\s*\([^\n]+,['\"]\s*[wax]|\bsed\s+-i\b|\bgit\s+apply\b|>\s*(?:/testbed/)?(?:src|settlement)/", part):
        return []
    # Read-only uses of Path('src/...') are not edits. An arbitrary git apply
    # without a recoverable target remains outside the directly checked set.
    paths = [m.group(2).removeprefix("/testbed/") for m in _SOURCE_PATH.finditer(part)]
    if re.match(r"\s*sed\s+-i\b", part):
        paths.extend(m.group(1).removeprefix("/testbed/") for m in _BARE_SOURCE_PATH.finditer(part))
    if re.search(r">\s*(?:/testbed/)?(?:src|settlement)/", part):
        paths.extend(m.group(1).removeprefix("/testbed/") for m in _BARE_SOURCE_PATH.finditer(part))
    return list(dict.fromkeys(paths))


def _unresolved_source_edit(part: str) -> bool:
    return bool(re.search(r"\bgit\s+apply\b|\bpatch\s+-p\d*\b|\bperl\s+-pi\b", part))
