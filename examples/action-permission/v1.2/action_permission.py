# SPDX-License-Identifier: AGPL-3.0-only
"""One-shot approval for an exact, fictional workshop action; no real side effects."""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from json import dumps
from contextlib import closing
from pathlib import Path
from sqlite3 import connect
from tempfile import TemporaryDirectory
from typing import Callable
from uuid import uuid4


class ApprovalError(ValueError):
    """The operation must not run."""


@dataclass(frozen=True)
class Action:
    kind: str
    booking: str
    session: str
    recipient: str
    message: str

    def __post_init__(self) -> None:
        if self.kind not in {"RELEASE", "SEND"}:
            raise ApprovalError("Only RELEASE or SEND may be proposed")
        if not self.booking.strip() or not self.session.strip():
            raise ApprovalError("Booking and session are required")
        if self.kind == "SEND" and (not self.recipient.strip() or not self.message.strip()):
            raise ApprovalError("SEND requires the exact recipient and message")
        if self.kind == "RELEASE" and (self.recipient or self.message):
            raise ApprovalError("RELEASE cannot implicitly authorize a message")


@dataclass(frozen=True)
class Approval:
    approval_id: str
    action: Action
    approved_by: str
    expires_at: datetime


def _aware(when: datetime) -> None:
    if when.utcoffset() is None:
        raise ApprovalError("Use a timezone-aware timestamp")


class PermissionGate:
    """One local, durable dispatch claim per canonical workshop action."""

    def __init__(self, *, assigned_reviewer: str, db_path: str | Path) -> None:
        if not assigned_reviewer.strip():
            raise ApprovalError("A designated reviewer is required")
        if not str(db_path).strip() or str(db_path) == ":memory:":
            raise ApprovalError("A persistent database path is required")
        self._assigned_reviewer = assigned_reviewer
        self._path = db_path
        with self._db() as db, db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS approvals (
                    id TEXT PRIMARY KEY, payload TEXT NOT NULL, reviewer TEXT NOT NULL,
                    expires TEXT NOT NULL, state TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS claims (
                    operation_id TEXT PRIMARY KEY, approval_id TEXT NOT NULL,
                    state TEXT NOT NULL
                );
            """)

    def _db(self):
        db = connect(self._path, timeout=10)
        db.execute("PRAGMA synchronous=FULL")
        return closing(db)

    @staticmethod
    def _operation_id(action: Action) -> str:
        # This demo allows one SEND and one RELEASE per canonical workshop slot.
        return dumps(["workshop-v1", action.kind, action.booking, action.session],
                     separators=(",", ":"))

    @staticmethod
    def _payload(action: Action) -> str:
        return dumps([action.kind, action.booking, action.session,
                      action.recipient, action.message], separators=(",", ":"))

    def approve(self, action: Action, *, reviewer: str, now: datetime,
                expires_at: datetime) -> Approval:
        _aware(now)
        _aware(expires_at)
        if reviewer != self._assigned_reviewer:
            raise ApprovalError("This reviewer is not authorized")
        if expires_at <= now:
            raise ApprovalError("Expiration must be in the future")
        approval = Approval(str(uuid4()), action, reviewer, expires_at)
        with self._db() as db, db:
            db.execute("INSERT INTO approvals VALUES (?, ?, ?, ?, 'READY')",
                       (approval.approval_id, self._payload(action), reviewer,
                        expires_at.astimezone(timezone.utc).isoformat()))
        return approval

    def execute(self, approval: Approval | None, *, current_action: Action,
                now: datetime, perform: Callable[[Action, str], bool]) -> str:
        """Only the committed claim winner may invoke the local mock adapter."""
        _aware(now)
        if approval is None:
            raise ApprovalError("Draft only: no approval")
        _aware(approval.expires_at)
        key = self._operation_id(current_action)
        changed = False
        with self._db() as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT payload, reviewer, expires, state FROM approvals WHERE id = ?",
                             (approval.approval_id,)).fetchone()
            expected = (self._payload(approval.action), approval.approved_by,
                        approval.expires_at.astimezone(timezone.utc).isoformat())
            if row is None or row[:3] != expected or approval.approved_by != self._assigned_reviewer:
                raise ApprovalError("No matching recorded approval")
            if row[3] != "READY":
                raise ApprovalError(f"Approval unavailable ({row[3]}); do not retry")
            if approval.action != current_action:
                db.execute("UPDATE approvals SET state = 'INVALIDATED' WHERE id = ?",
                           (approval.approval_id,))
                changed = True
            else:
                if now >= approval.expires_at:
                    raise ApprovalError("Approval expired")
                prior = db.execute("SELECT state FROM claims WHERE operation_id = ?",
                                   (key,)).fetchone()
                if prior is not None:
                    raise ApprovalError(f"Operation already claimed ({prior[0]}); do not retry")
                db.execute("INSERT INTO claims VALUES (?, ?, 'IN_FLIGHT')",
                           (key, approval.approval_id))
                db.execute("UPDATE approvals SET state = 'IN_FLIGHT' WHERE id = ?",
                           (approval.approval_id,))
        if changed:
            raise ApprovalError("Action changed; request fresh approval")

        result = "UNKNOWN"
        try:
            if perform(current_action, key) is True:
                result = "VERIFIED"
        except (TimeoutError, ConnectionError):
            pass
        finally:
            with self._db() as db, db:
                db.execute("UPDATE claims SET state = ? WHERE operation_id = ?", (result, key))
                db.execute("UPDATE approvals SET state = ? WHERE id = ?",
                           (result, approval.approval_id))
        return result


def _demo(db_path: Path) -> list[dict[str, str]]:
    """Run on paper only: `python action_permission.py`."""
    now = datetime(2026, 12, 14, 14, tzinfo=timezone.utc)
    gate = PermissionGate(assigned_reviewer="coordinator", db_path=db_path)
    release = Action("RELEASE", "W-104", "2026-12-14T14:00+01:00", "", "")
    outbound = Action(
        "SEND", "W-104", release.session, "participant@example.invalid",
        "Your workshop reservation was cancelled.",
    )
    trace: list[dict[str, str]] = []
    effects: list[str] = []

    def fake_effect(action: Action, _key: str) -> bool:
        effects.append(action.kind)
        return True

    for stage, attempt in (
        ("Prepared email", lambda: gate.execute(
            None, current_action=outbound, now=now, perform=fake_effect
        )),
        ("Release only", lambda: gate.execute(
            gate.approve(release, reviewer="coordinator",
                         now=now, expires_at=now + timedelta(hours=2)),
            current_action=release, now=now, perform=fake_effect
        )),
        ("Email still unapproved", lambda: gate.execute(
            None, current_action=outbound, now=now, perform=fake_effect
        )),
    ):
        try:
            trace.append({"stage": stage, "result": attempt()})
        except ApprovalError as exc:
            trace.append({"stage": stage, "result": str(exc)})
    trace.append({"stage": "Simulation only", "result": ", ".join(effects)})
    return trace


def demo():
    with TemporaryDirectory() as tmp:
        return _demo(Path(tmp) / "approval.sqlite3")


if __name__ == "__main__":
    print(dumps(demo(), indent=2))
