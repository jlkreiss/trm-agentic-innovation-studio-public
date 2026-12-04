# SPDX-License-Identifier: AGPL-3.0-only
"""Runnable human-handoff pattern using fictional bookings; no external effects."""
from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict, dataclass
from datetime import datetime
from functools import wraps
import json
from secrets import token_urlsafe
from threading import RLock
from typing import Mapping


def _aware(instant: datetime) -> None:
    if instant.utcoffset() is None:
        raise ValueError("use timezone-aware datetimes")


@dataclass(frozen=True)
class Evidence:
    source: str
    reference: str
    time: str

    @classmethod
    def from_record(cls, record: Mapping[str, str]) -> Evidence:
        """Project the safe evidence fields, not the rest of the source record."""
        return cls(record["source"], record["reference"], record["time"])


@dataclass
class Brief:
    case_id: str
    evidence: tuple[Evidence, ...]
    reviewer: str
    fallback: str
    reminder_due: datetime
    review_time: str | None = None
    review_source: str | None = None
    reviewed_by: str | None = None
    fallback_assigned: bool = False
    notice_sent: bool = False

    def summary(self) -> dict:
        return {
            "case_id": self.case_id,
            "state": "HUMAN_REVIEW" if self.review_time is None else "TIME_CONFIRMED",
            "observed": [asdict(item) for item in self.evidence],
            "unknown": ("Which time the organizer approved"
                        if self.review_time is None else None),
            "paused_action": "session notice" if not self.notice_sent else None,
            "reviewer": self.reviewer,
            "fallback": self.fallback,
            "deadline": self.reminder_due.isoformat(),
            "confirmed_time": self.review_time,
            "reviewed_by": self.reviewed_by,
            "review_source": self.review_source,
            "notice_sent": self.notice_sent,
        }


@dataclass(frozen=True)
class NoticeApproval:
    case_id: str
    confirmed_time: str
    approver: str
    token: str


def _atomic(method):
    @wraps(method)
    def locked(self, *args, **kwargs):
        with self._lock:
            return method(self, *args, **kwargs)
    return locked


class HandoffDesk:
    """In-memory example: identity is supplied by the caller, not authenticated here."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._briefs: dict[str, Brief] = {}
        self._outbox: list[dict] = []
        self._approvals: dict[str, NoticeApproval] = {}

    @property
    @_atomic
    def briefs(self) -> dict[str, Brief]:
        """Detached snapshot of all cases."""
        return deepcopy(self._briefs)

    @_atomic
    def get_brief(self, case_id: str) -> Brief:
        """Detached point-in-time snapshot of one case."""
        return deepcopy(self._briefs[case_id])

    @property
    @_atomic
    def outbox(self) -> list[dict]:
        """Detached snapshot of the simulated outbox."""
        return deepcopy(self._outbox)

    @_atomic
    def open_conflict(
        self, case_id: str, records: list[Mapping[str, str]], *,
        reviewer: str, fallback: str, reminder_due: datetime,
    ) -> Brief:
        _aware(reminder_due)
        if case_id in self._briefs:
            raise ValueError("case already has a handoff")
        if not reviewer or not fallback or reviewer == fallback:
            raise ValueError("assign distinct reviewer and fallback")
        evidence = tuple(Evidence.from_record(record) for record in records)
        if len({item.time for item in evidence}) < 2:
            raise ValueError("a conflict requires different observed times")
        brief = Brief(case_id, evidence, reviewer, fallback, reminder_due)
        self._briefs[case_id] = deepcopy(brief)
        return brief

    @_atomic
    def notice_is_paused(self, case_id: str) -> bool:
        brief = self._briefs.get(case_id)
        return bool(brief and not brief.notice_sent)

    @_atomic
    def check_deadline(self, case_id: str, now: datetime) -> str | None:
        """Assign the fallback once and return the owner to notify; do not send."""
        _aware(now)
        brief = self._briefs[case_id]
        if (brief.review_time is None and now >= brief.reminder_due
                and not brief.fallback_assigned):
            brief.fallback_assigned = True
            return brief.fallback
        return None

    @_atomic
    def confirm_time(self, case_id: str, *, reviewer: str, time: str,
                     source_reference: str) -> None:
        brief = self._briefs[case_id]
        eligible = {brief.reviewer}
        if brief.fallback_assigned:
            eligible.add(brief.fallback)
        if reviewer not in eligible:
            raise PermissionError("only an assigned reviewer may confirm the time")
        if brief.review_time is not None:
            raise ValueError("time already confirmed; review any new conflict separately")
        if not any(item.reference == source_reference and item.time == time
                   for item in brief.evidence):
            raise ValueError("cite evidence supporting the confirmed time")
        brief.review_time = time
        brief.review_source = source_reference
        brief.reviewed_by = reviewer

    @_atomic
    def approve_notice(self, case_id: str, *, coordinator: str) -> NoticeApproval:
        """Trusted host calls this only after a distinct, authenticated approval."""
        brief = self._briefs[case_id]
        if coordinator != brief.reviewer or brief.review_time is None:
            raise PermissionError("assigned coordinator must approve after time review")
        if brief.notice_sent or case_id in self._approvals:
            raise ValueError("the notice already has an approval")
        approval = NoticeApproval(case_id, brief.review_time, coordinator, token_urlsafe(24))
        self._approvals[case_id] = deepcopy(approval)
        return approval

    @_atomic
    def simulate_notice(self, approval: NoticeApproval | None) -> dict:
        """Record a simulated send only after separately approved, matching review."""
        if approval is None or self._approvals.get(approval.case_id) != approval:
            raise PermissionError("separate notice approval is required")
        brief = self._briefs[approval.case_id]
        if (brief.review_time is None
                or approval.confirmed_time != brief.review_time
                or approval.approver != brief.reviewer):
            raise PermissionError("approval must match the reviewed case and time")
        if brief.notice_sent:
            raise ValueError("notice already simulated")
        notice = {"case_id": brief.case_id, "confirmed_time": brief.review_time,
                  "delivery": "SIMULATED_ONLY"}
        self._outbox.append(notice)
        brief.notice_sent = True
        return dict(notice)


def demo() -> dict:
    desk = HandoffDesk()
    due = datetime.fromisoformat("2026-12-14T12:00:00+01:00")
    brief = desk.open_conflict(
        "W-104",
        [
            {"source": "booking record", "reference": "record-W-104", "time": "14:00"},
            {"source": "confirmation email", "reference": "email-W-104", "time": "16:00",
             "unrelated_body": "excluded", "participant_email": "omitted@example.invalid"},
        ],
        reviewer="workshop coordinator", fallback="workshop lead", reminder_due=due,
    )
    opened = brief.summary()
    fallback_alert = desk.check_deadline("W-104", due)
    desk.confirm_time("W-104", reviewer="workshop lead", time="14:00",
                      source_reference="record-W-104")
    reviewed = desk.get_brief("W-104").summary()
    desk.simulate_notice(desk.approve_notice("W-104", coordinator="workshop coordinator"))
    return {"opened": opened, "fallback_to_notify": fallback_alert,
            "unrelated_W-105_paused": desk.notice_is_paused("W-105"),
            "reviewed_before_notice_approval": reviewed,
            "simulated_outbox": desk.outbox, "closed": desk.get_brief("W-104").summary()}


if __name__ == "__main__":
    print(json.dumps(demo(), indent=2))
