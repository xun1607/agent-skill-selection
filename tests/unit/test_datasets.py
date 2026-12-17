from skill_selection.datasets.local_skills import load_skill_dir


def test_local_skill_dir(tmp_path):
    (tmp_path / "a").mkdir()
    (tmp_path / "a" / "SKILL.md").write_text(
        "---\nname: suggest-fix\ndescription: Suggest a fix\ncategory: python/debugging\nlevel: atomic\n"
        "constraints:\n  safety:\n    fs_access: read-only\n---\n\n## Instructions\nDo it.\n", encoding="utf-8")
    (tmp_path / "plain").mkdir()
    (tmp_path / "plain" / "SKILL.md").write_text("Just text", encoding="utf-8")
    skills = {s.id: s for s in load_skill_dir(tmp_path, source="local")}
    assert skills["suggest-fix"].category == "python/debugging"
    assert skills["suggest-fix"].metadata["fs_access"] == "read-only"
    assert skills["suggest-fix"].body.startswith("## Instructions")
    assert skills["plain"].body == "Just text"
