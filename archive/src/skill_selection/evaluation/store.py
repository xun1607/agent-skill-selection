"""P1 write-once bookkeeping for a private trusted-host store, not a sandbox.

Construction is read-only; only reserve/finalize write. Existing files are never
replaced or deleted. Failed writes remain partial evidence. No raw capture in P1.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
import os
from pathlib import Path, PureWindowsPath
import re
import uuid

from .contracts import ContractError, check_no_links, content_hash


def _write_new(path: Path, record: dict) -> None:
    check_no_links(path)
    data = (json.dumps(record, ensure_ascii=False, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, flags, 0o600)
    with os.fdopen(fd, "wb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())


def _now():
    return datetime.now(timezone.utc).isoformat()  # host bookkeeping, never event time


@dataclass(frozen=True)
class Reservation:
    run_id: str
    owner_id: str
    reservation_hash: str


class RunStore:
    def __init__(self, root: Path):
        self.root = Path(root).absolute()
        check_no_links(self.root)

    def _path(self, run_id):
        if not isinstance(run_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,159}", run_id) or run_id.endswith(".") or PureWindowsPath(run_id).is_reserved():
            raise ContractError("INVALID_RUN_ID")
        path = self.root / run_id
        check_no_links(path)
        return path

    def reserve(self, run_id: str, metadata: dict) -> Reservation:
        path = self._path(run_id)
        allowed = {"task_id", "task_version", "task_family_id", "variant_id", "agent", "model_requested",
                   "auth_mode", "phase", "config_hash", "task_hash", "environment_hash", "harness_version"}
        if not isinstance(metadata, dict) or set(metadata) - allowed:
            raise ContractError("UNSAFE_METADATA_FIELDS")
        for value in metadata.values():
            if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_.:/+-]{1,200}", value) or value.startswith(("sk-", "Bearer")):
                raise ContractError("UNSAFE_METADATA_VALUE")
        owner = uuid.uuid4().hex  # local ownership ID; not an API credential
        record = {"schema_version": "gr2.reservation.v0.1", "run_id": run_id,
                  "owner_id": owner, "state": "RESERVED", "recorded_at": _now(),
                  "metadata": dict(metadata), "execution_allowed": False}
        # The parent is user-selected private storage. POSIX modes are not a Windows ACL proof.
        check_no_links(self.root)
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        check_no_links(self.root)
        path.mkdir(mode=0o700)  # exclusive, never merge a foreign/previous attempt
        _write_new(path / "reservation.json", record)
        return Reservation(run_id, owner, content_hash(record))

    def finalize(self, reservation: Reservation, *, state: str) -> Path:
        if state not in {"COMPLETE", "PARTIAL"}:
            raise ContractError("INVALID_FINALIZATION_STATE")
        path = self._path(reservation.run_id)
        record_path = path / "reservation.json"
        check_no_links(record_path)
        try:
            record = json.loads(record_path.read_text(encoding="utf-8"))
            if not isinstance(record, dict):
                raise ValueError("not a reservation record")
            observed_hash = content_hash(record)
        except (OSError, ValueError):
            raise ContractError("INVALID_RESERVATION") from None
        if record.get("owner_id") != reservation.owner_id or observed_hash != reservation.reservation_hash:
            raise ContractError("RESERVATION_OWNERSHIP_OR_HASH_MISMATCH")
        target = path / "finalization.json"
        _write_new(target, {"schema_version": "gr2.finalization.v0.1", "run_id": reservation.run_id,
                           "reservation_hash": reservation.reservation_hash, "state": state,
                           "recorded_at": _now(), "scope": "P1_BOOKKEEPING_ONLY",
                           "execution_allowed": False})
        return target
