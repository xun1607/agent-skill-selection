"""Checks the research view against retained pilot evidence when available."""

import json

import pytest

from skill_selection.console import pilot_experiments as pilot


@pytest.mark.skipif(not pilot.PILOT.is_dir(), reason="retained local pilot artifacts unavailable")
def test_pilot_detail_matches_raw_trajectories_and_summary():
    detail = pilot.experiment_detail(pilot.PILOT_ID)
    summary = json.loads((pilot.PILOT / "analysis_summary.json").read_text(encoding="utf-8"))
    assert detail["instanceId"] == summary["instance_id"]
    assert detail["nonSkillConfigEqual"] is True
    for arm in ("control", "treatment"):
        raw = json.loads((pilot.PILOT / f"{arm}.traj.json").read_text(encoding="utf-8"))
        shown = detail["runs"][arm]
        assert shown["metrics"] == summary["arms"][arm]
        assert shown["messageCount"] == len(raw["messages"])
        assert [message["index"] for message in shown["messages"]] == list(range(len(raw["messages"])))
        assert shown["skillEvidence"]["provided"] == (arm == "treatment")
        for segment in detail["annotations"]["phases"][arm]:
            assert all(0 <= index < len(raw["messages"]) for index in segment["messageIndices"])
    assert len(detail["instructionCatalog"]) == len(detail["annotations"]["instructionAssessments"]) == 18
    assert detail["annotations"]["controlInstructionAssessments"] is None


def test_artifact_key_is_allowlisted():
    with pytest.raises(FileNotFoundError):
        pilot.artifact_content("../secrets")
