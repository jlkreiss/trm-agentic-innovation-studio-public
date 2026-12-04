# SPDX-License-Identifier: AGPL-3.0-only
"""One-shot approval for an exact, fictional workshop action; no real side effects."""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from json import dumps
from threading import Lock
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
    """In-memory example: claim approval before side effects; absent after restart."""

    def __init__(self, *, assigned_reviewer: str) -> None:
        # Bind this to trusted configuration and the actor to an authenticated identity.
        if not assigned_reviewer.strip():
            raise ApprovalError("A designated reviewer is required")
        self._assigned_reviewer = assigned_reviewer
        self._approvals: dict[str, tuple[Approval, str]] = {}
        self._lock = Lock()

    def approve(
        self, action: Action, *, reviewer: str,
        now: datetime, expires_at: datetime
    ) -> Approval:
        _aware(now)
        _aware(expires_at)
        if reviewer != self._assigned_reviewer:
            raise ApprovalError("This reviewer is not authorized")
        if expires_at <= now:
            raise ApprovalError("Expiration must be in the future")
        approval = Approval(str(uuid4()), action, reviewer, expires_at)
        with self._lock:
            self._approvals[approval.approval_id] = (approval, "READY")
        return approval

    def execute(
        self, approval: Approval | None, *, current_action: Action, now: datetime,
        perform: Callable[[Action, str], bool],
    ) -> str:
        """perform uses approval_id as a request key and returns True only if verified."""
        _aware(now)
        if approval is None:
            raise ApprovalError("Draft only: no approval")
        with self._lock:
            record = self._approvals.get(approval.approval_id)
            if record is None or record[0] != approval:
                raise ApprovalError("No matching recorded approval")
            if record[1] != "READY":
                raise ApprovalError(f"Approval unavailable ({record[1]}); do not retry")
            if approval.action != current_action:
                self._approvals[approval.approval_id] = (approval, "INVALIDATED")
                raise ApprovalError("Action changed; request fresh approval")
            if now >= approval.expires_at:
                raise ApprovalError("Approval expired")
            self._approvals[approval.approval_id] = (approval, "IN_FLIGHT")

        result = "UNKNOWN"
        try:
            if perform(current_action, approval.approval_id) is True:
                result = "VERIFIED"
        except TimeoutError:
            pass  # The operation may have succeeded. Reconcile from the source.
        finally:
            with self._lock:
                self._approvals[approval.approval_id] = (approval, result)
        return result


def demo() -> list[dict[str, str]]:
    """Run on paper only: `python action_permission.py`."""
    now = datetime(2026, 12, 14, 14, tzinfo=timezone.utc)
    gate = PermissionGate(assigned_reviewer="coordinator")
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


if __name__ == "__main__":
    print(dumps(demo(), indent=2))
