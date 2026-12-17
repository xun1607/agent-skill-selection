"""Write-once bookkeeping in pytest-owned temp dirs only; no live run storage."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import json
from pathlib import Path

import pytest

from skill_selection.evaluation.contracts import ContractError
from skill_selection.evaluation.store import RunStore


def test_constructor_is_read_only_and_reservation_is_not_execution(tmp_path):
    root = tmp_path / "runs"
    store = RunStore(root)
    assert not root.exists()
    handle = store.reserve("trial-1", {"task_id": "csv", "auth_mode": "chatgpt"})
    record = json.loads((root / handle.run_id / "reservation.json").read_text())
    assert record["state"] == "RESERVED" and not record["execution_allowed"]
    assert sorted(p.name for p in (root / handle.run_id).iterdir()) == ["reservation.json"]


def test_reserve_and_finalize_never_overwrite(tmp_path):
    store = RunStore(tmp_path)
    handle = store.reserve("trial-1", {})
    original = (tmp_path / "trial-1/reservation.json").read_bytes()
    with pytest.raises(FileExistsError):
        store.reserve("trial-1", {})
    target = store.finalize(handle, state="PARTIAL")
    final = target.read_bytes()
    with pytest.raises(FileExistsError):
        store.finalize(handle, state="COMPLETE")
    assert target.read_bytes() == final
    assert (tmp_path / "trial-1/reservation.json").read_bytes() == original
    assert json.loads(final)["scope"] == "P1_BOOKKEEPING_ONLY"


def test_reservation_race_has_exactly_one_owner(tmp_path):
    store = RunStore(tmp_path)
    def reserve(_):
        try:
            return store.reserve("same-id", {})
        except FileExistsError:
            return None
    with ThreadPoolExecutor(max_workers=4) as pool:
        handles = list(pool.map(reserve, range(8)))
    assert sum(h is not None for h in handles) == 1
    assert len(list(tmp_path.iterdir())) == 1


def test_ownership_and_hash_guard_leave_tampered_data_intact(tmp_path):
    store = RunStore(tmp_path)
    handle = store.reserve("trial-1", {})
    with pytest.raises(ContractError):
        store.finalize(replace(handle, owner_id="not-owner"), state="COMPLETE")
    record = tmp_path / "trial-1/reservation.json"
    record.write_text('{}', encoding="utf-8")
    with pytest.raises(ContractError):
        store.finalize(handle, state="PARTIAL")
    assert record.read_text() == '{}'
    assert not (record.parent / "finalization.json").exists()


def test_complete_is_only_bookkeeping_and_malformed_reservation_is_refused(tmp_path):
    store = RunStore(tmp_path)
    handle = store.reserve("complete-1", {})
    record = json.loads(store.finalize(handle, state="COMPLETE").read_text())
    assert record["scope"] == "P1_BOOKKEEPING_ONLY" and not record["execution_allowed"]
    broken = store.reserve("broken-1", {})
    (tmp_path / "broken-1/reservation.json").write_text('[]', encoding="utf-8")
    with pytest.raises(ContractError, match="INVALID_RESERVATION"):
        store.finalize(broken, state="PARTIAL")


@pytest.mark.parametrize("run_id", ["../escape", "/absolute", "C:drive", "a/b", "a\\b", "..", "NUL", "trailing."])
def test_unsafe_run_id_never_creates_directory(tmp_path, run_id):
    store = RunStore(tmp_path / "runs")
    with pytest.raises(ContractError):
        store.reserve(run_id, {})
    assert not store.root.exists()


@pytest.mark.parametrize("metadata", [{"api_key": "CANARY"}, {"task_id": "sk-CANARY"}, {"task_id": {"secret": "CANARY"}}])
def test_metadata_only_store_rejects_credentials_and_arbitrary_payloads(tmp_path, metadata):
    store = RunStore(tmp_path / "runs")
    with pytest.raises(ContractError):
        store.reserve("trial-1", metadata)
    assert not store.root.exists()


def test_failed_finalize_retains_partial_record_and_refuses_retry_overwrite(tmp_path, monkeypatch):
    import skill_selection.evaluation.store as module
    store = RunStore(tmp_path)
    handle = store.reserve("trial-1", {})
    def interrupted(_):
        raise OSError("synthetic fsync interruption")
    monkeypatch.setattr(module.os, "fsync", interrupted)
    with pytest.raises(OSError):
        store.finalize(handle, state="PARTIAL")
    assert (tmp_path / "trial-1/reservation.json").exists()
    assert (tmp_path / "trial-1/finalization.json").exists()
    with pytest.raises(FileExistsError):
        store.finalize(handle, state="COMPLETE")
