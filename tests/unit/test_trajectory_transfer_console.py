"""The read-only UI adapter must report the frozen parser output faithfully."""

import pytest

from skill_selection.console import trajectory_transfer as transfer


@pytest.mark.skipif(not transfer.ARTIFACTS.is_dir(), reason="local transfer artifacts unavailable")
def test_selected_runs_match_frozen_exports():
    index = transfer.list_transfer_runs()
    assert index["parsedCount"] == 3
    assert index["inventoryCount"] >= index["parsedCount"]
    assert len(index["inventory"]) == index["inventoryCount"]
    assert sum(row["status"] == "parsed" for row in index["inventory"]) == 3
    assert sum(row["status"] == "held_out" for row in index["inventory"]) == index["heldOutCompatibleCount"]
    for row in index["runs"]:
        detail = transfer.transfer_run_detail(row["id"])
        calls = [event for event in detail["events"] if event["event_kind"] == "tool_call"]
        assert len(calls) == row["toolCalls"]
        assert len({event["event_id"] for event in detail["events"]}) == len(detail["events"])
        assert sum(event["pairing_status"] == "paired" for event in calls) == row["paired"]
        if detail["rawStatus"] == "sha256_verified":
            assert all(event["observation"] for event in calls)
            assert any("action was not executed" in event["observation"] for event in calls)
    flask = transfer.transfer_run_detail("flask_4045_skill")
    assert flask["phaseTrialStatus"].startswith("AI-assisted")
    assert flask["phaseTrialReasoning"][0]["phase"] == "RCA"
    assert flask["events"][0]["assistantText"]


def test_transfer_detail_rejects_unknown_run():
    with pytest.raises(FileNotFoundError):
        transfer.transfer_run_detail("../../secrets")


@pytest.mark.skipif(not transfer.ARTIFACTS.is_dir(), reason="local transfer artifacts unavailable")
def test_canonical_records_remain_visible_without_external_raw(monkeypatch):
    original = transfer._inventory()
    changed = [dict(row, absolute_path="Z:/missing-trajectory.json") if row.get("relative_path", "").endswith("flask_skill.traj.json") else row for row in original]
    monkeypatch.setattr(transfer, "_inventory", lambda: changed)
    detail = transfer.transfer_run_detail("flask_4045_skill")
    assert detail["rawStatus"] == "unavailable"
    assert len([event for event in detail["events"] if event["event_kind"] == "tool_call"]) == 9
    assert detail["events"][0]["assistantText"] == ""
