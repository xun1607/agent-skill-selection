"""Narrow, offline recognizers for inline Python probes. Never run logged code."""
import re

from .br_protocol import FLASK, SQLFLUFF


def probe(task, part):
    if not re.match(r"python[\d.]*\s+-\s*<<", part):
        return False
    if task == FLASK:
        return bool(re.search(r"""Blueprint\s*\(\s*(?:name\s*=\s*)?['"][^'"]*\.[^'"]*['"]""", part))
    if task == SQLFLUFF:
        return ".lint_string(" in part and bool(re.search(r"""dialect\s*=\s*['"]tsql['"]""", part, re.I))
    return False


def _alias_query(line):
    return (re.search(r"\bSELECT\b.*\bFROM\s+\S+\s+AS\s+\w+", line, re.I)
            and not re.search(r"\bJOIN\b", line, re.I))


def _lint_results(part, output):
    # Bind result lines to their own SELECT. Never pool rule codes across queries.
    blocks = re.split(r"(?im)^(?=(?:SQL:\s*)?SELECT\b)", output.strip())
    tagged = [b for b in blocks if re.match(r"(?i)^(SQL:\s*)?SELECT\b", b)]
    if tagged:
        for block in tagged:
            query, _, result = block.replace(" => ", "\n", 1).partition("\n")
            if _alias_query(query):
                yield result.strip()
    elif len(re.findall(r"\bSELECT\b", part, re.I)) == 1 and _alias_query(part.replace("\n", " ")):
        yield output.strip()


def inspect_probe(task, part, output, before):
    """Return execution, goal, explanation. A missed symptom is not proof of a fix."""
    if not output or not output.strip() or "output_tail" in output:
        return "UNKNOWN", "UNKNOWN", "Missing or truncated output"
    if re.search(r"(?m)^(?:ModuleNotFoundError|ImportError|SyntaxError):|^TypeError: .*unexpected keyword", output):
        return "NO", "NO", "Setup or invocation error blocked the target scenario"
    if task == FLASK:
        if re.search(r"(?im)^\w*Error[: ]+.*(?:name|blueprint).*(?:dot|period|'\.')", output):
            return "YES", "NO" if before else "YES", "Dotted Blueprint name explicitly rejected"
        if re.search(r"""(?m)^\s*print\(\w+\.name\)""", part):
            match = re.search(r"""(\w+)\s*=\s*Blueprint\(\s*['"]([^'"]+\.[^'"]+)['"]""", part)
            if match and f"print({match[1]}.name)" in part and match[2] in output.splitlines():
                return "YES", "YES" if before else "NO", "Constructed Blueprint exposes the dotted name"
    elif task == SQLFLUFF:
        results = list(_lint_results(part, output))
        flagged = any(re.search(r"\bL031\b", result) for result in results)
        cleared = any(re.fullmatch(r"\[[^\n]*\]", r) and not re.search(r"\bL031\b", r)
                      for r in results)
        if flagged and cleared:
            return "YES", "UNKNOWN", "Conflicting lint evidence across no-JOIN alias queries"
        if flagged:
            return "YES", "YES" if before else "NO", "L031 reported for an aliased SELECT without JOIN"
        if results and all(re.fullmatch(r"\[[^\n]*\]", r) for r in results) and (
            "check_tuples()" in part or "rule_code()" in part
        ):
            return "YES", "NO" if before else "YES", "Explicit rule list for aliased SELECT excludes L031"
    return "UNKNOWN", "UNKNOWN", "Could not bind a decisive output to the target input"
