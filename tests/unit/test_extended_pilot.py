"""Offline compatibility checks for the reviewed runner extension."""
import ast
from pathlib import Path
import json
from jinja2 import Template

ROOT = Path(__file__).resolve().parents[2]


def test_single_skill_injection_is_byte_identical_to_old_block():
    old = (ROOT / "artifacts/pilot/pair_001_retry1/code_snapshot/runner_swebench_single.py").read_text()
    new = (ROOT / "src/pilot/runner_swebench_single.multiskill.py").read_text()
    start = old.index('    if package:\n        config["agent"]["system_template"]')
    end = old.index('    env = get_sb_environment', start)
    assert old[start:end] in new
    ast.parse(new)
    assert 'extra.provision(env)' in new
    assert 'audit_skill(agent.serialize(), extra, checks)' in new


def test_two_package_templates_expose_full_documents_in_order():
    config = json.loads((ROOT / "artifacts/pilot/extended_preflight/sd_tdd.config.json").read_text())
    variables = {p["template_variable"]: (Path(p["path"]) / "SKILL.md").read_text(encoding="utf-8") for p in config["skill_packages"]}
    rendered = Template(config["agent"]["system_template"]).render(**variables)
    documents = list(variables.values())
    assert all(rendered.count(document) == 1 for document in documents)
    assert rendered.index(documents[0]) < rendered.index(documents[1])
    assert [Path(p["path"]).name for p in config["skill_packages"]] == ["systematic-debugging", "test-driven-development"]
