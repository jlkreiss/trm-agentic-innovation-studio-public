# SPDX-License-Identifier: AGPL-3.0-only
"""Runnable human-handoff pattern using fictional bookings; no external effects."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime
import json
from secrets import token_urlsafe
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
    fallback_notified: bool = False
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


class HandoffDesk:
    """In-memory example: identity is supplied by the caller, not authenticated here."""

    def __init__(self) -> None:
        self.briefs: dict[str, Brief] = {}
        self.outbox: list[dict] = []
        self._approvals: dict[str, NoticeApproval] = {}

    def open_conflict(
        self, case_id: str, records: list[Mapping[str, str]], *,
        reviewer: str, fallback: str, reminder_due: datetime,
    ) -> Brief:
        _aware(reminder_due)
        if case_id in self.briefs:
            raise ValueError("case already has a handoff")
        if not reviewer or not fallback or reviewer == fallback:
            raise ValueError("assign distinct reviewer and fallback")
        evidence = tuple(Evidence.from_record(record) for record in records)
        if len({item.time for item in evidence}) < 2:
            raise ValueError("a conflict requires different observed times")
        brief = Brief(case_id, evidence, reviewer, fallback, reminder_due)
        self.briefs[case_id] = brief
        return brief

    def notice_is_paused(self, case_id: str) -> bool:
        brief = self.briefs.get(case_id)
        return bool(brief and not brief.notice_sent)

    def check_deadline(self, case_id: str, now: datetime) -> str | None:
        """Return the fallback to notify once; do not send anything."""
        _aware(now)
        brief = self.briefs[case_id]
        if (brief.review_time is None and now >= brief.reminder_due
                and not brief.fallback_notified):
            brief.fallback_notified = True
            return brief.fallback
        return None

    def confirm_time(self, case_id: str, *, reviewer: str, time: str,
                     source_reference: str) -> None:
        brief = self.briefs[case_id]
        eligible = {brief.reviewer}
        if brief.fallback_notified:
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

    def approve_notice(self, case_id: str, *, coordinator: str) -> NoticeApproval:
        """Trusted host calls this only after a distinct, authenticated approval."""
        brief = self.briefs[case_id]
        if coordinator != brief.reviewer or brief.review_time is None:
            raise PermissionError("assigned coordinator must approve after time review")
        if brief.notice_sent or case_id in self._approvals:
            raise ValueError("the notice already has an approval")
        approval = NoticeApproval(case_id, brief.review_time, coordinator, token_urlsafe(24))
        self._approvals[case_id] = approval
        return approval

    def simulate_notice(self, approval: NoticeApproval | None) -> dict:
        """Record a simulated send only after separately approved, matching review."""
        if approval is None or self._approvals.get(approval.case_id) != approval:
            raise PermissionError("separate notice approval is required")
        brief = self.briefs[approval.case_id]
        if (brief.review_time is None
                or approval.confirmed_time != brief.review_time
                or approval.approver != brief.reviewer):
            raise PermissionError("approval must match the reviewed case and time")
        if brief.notice_sent:
            raise ValueError("notice already simulated")
        notice = {"case_id": brief.case_id, "confirmed_time": brief.review_time,
                  "delivery": "SIMULATED_ONLY"}
        self.outbox.append(notice)
        brief.notice_sent = True
        return notice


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
    reviewed = brief.summary()
    desk.simulate_notice(desk.approve_notice("W-104", coordinator="workshop coordinator"))
    return {"opened": opened, "fallback_to_notify": fallback_alert,
            "unrelated_W-105_paused": desk.notice_is_paused("W-105"),
            "reviewed_before_notice_approval": reviewed,
            "simulated_outbox": desk.outbox, "closed": brief.summary()}


if __name__ == "__main__":
    print(json.dumps(demo(), indent=2))
