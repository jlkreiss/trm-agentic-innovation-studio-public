# SPDX-License-Identifier: AGPL-3.0-only
"""Public-facing decision receipts. Run: python decision_receipt.py.

The workshop, dates, and receipt below are fictional. No account or network
is used. In a real deployment, resolve the review route from a verified,
authorized registry, never from an agent's generated decision text.
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Literal, Mapping

DecisionStatus = Literal["recommendation", "final"]
_OUTCOMES = {
    "waitlisted": "Your workshop date-change request was put on the waiting list.",
    "recommend_waitlist": "The agent recommends putting your date-change request on the waiting list.",
}
_REASONS = {
    "no_seats_at_check": "No seats were available at the time of the check.",
}
_UNCERTAINTIES = {
    "capacity_may_change": "A seat may become available later.",
}


def _reference(value: object, *, field: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[A-Z][A-Z0-9-]{1,39}", value):
        raise ValueError(f"{field} must be an opaque uppercase public reference")
    return value


def _aware_timestamp(value: str) -> str:
    if datetime.fromisoformat(value.replace("Z", "+00:00")).utcoffset() is None:
        raise ValueError("decided_at must include a time zone")
    return value


@dataclass(frozen=True)
class ReviewRoute:
    """A route loaded from a trusted registry, already checked by the host."""

    owner: str
    channel: str
    deadline: str | None = None

    def __post_init__(self) -> None:
        if not self.owner.strip() or not self.channel.strip():
            raise ValueError("review requires a real owner and a reachable channel")
        if self.deadline is not None:
            _aware_timestamp(self.deadline)


@dataclass(frozen=True)
class DecisionReceipt:
    reference: str
    decided_at: str
    status: DecisionStatus
    decision: str
    reasons: tuple[str, ...]
    unknowns: tuple[str, ...]
    review: ReviewRoute | None

    def to_json(self) -> str:
        # The receipt is frozen; serialization itself never mutates the record.
        return json.dumps(asdict(self), ensure_ascii=False, indent=2)


def make_receipt(
    event: Mapping[str, object],
    *,
    review_routes: Mapping[str, ReviewRoute],
) -> DecisionReceipt:
    """Build from a trusted event, without echoing arbitrary internal fields.

    Only allowlisted outcomes and evidence codes produce public prose.
    The host supplies a persistent opaque event reference for each distinct
    decision; repeated rendering of the same event preserves its reference.
    Do not put an internal record ID, email, or name in the public reference.
    """
    event_ref = _reference(event.get("public_reference"), field="public_reference")
    status = event["status"]
    if status not in ("recommendation", "final"):
        raise ValueError("status must be recommendation or final")
    outcome = event["outcome"]
    match = {"recommend_waitlist": "recommendation", "waitlisted": "final"}
    if not isinstance(outcome, str) or match.get(outcome) != status:
        raise ValueError("outcome and decision status do not match")

    timestamp = event["decided_at"]
    if not isinstance(timestamp, str):
        raise ValueError("decided_at must be an ISO 8601 timestamp")

    def codes(field: str) -> tuple[str, ...]:
        items = event.get(field, ())
        if not isinstance(items, (tuple, list)) or not all(isinstance(item, str) for item in items):
            raise ValueError(f"{field} must be a list of strings")
        return tuple(dict.fromkeys(items))

    reason_codes = codes("reason_codes")
    reasons = tuple(_REASONS[code] for code in reason_codes if code in _REASONS)
    uncertainty_codes = codes("uncertainty_codes")
    unknowns = tuple(_UNCERTAINTIES[code] for code in uncertainty_codes
                     if code in _UNCERTAINTIES)
    if not reasons or any(code not in _REASONS for code in reason_codes):
        unknowns += ("The full reason is not available in the verified record.",)

    if any(code not in _UNCERTAINTIES for code in uncertainty_codes):
        unknowns += ("Some uncertainty could not be described from the verified record.",)

    route_key = event.get("review_route")
    review = review_routes.get(route_key) if isinstance(route_key, str) else None

    return DecisionReceipt(
        reference=event_ref,
        decided_at=_aware_timestamp(timestamp),
        status=status,
        decision=_OUTCOMES[outcome],
        reasons=reasons,
        unknowns=unknowns,
        review=review,
    )


def demo() -> DecisionReceipt:
    # Fictional route: a real deployment must supply its own verified route.
    demo_routes = {
        "workshop": ReviewRoute(
            owner="Workshop coordinator (fictional demo)",
            channel="Workshop booking help desk (fictional demo)",
            deadline="2026-12-13T17:00:00+01:00",
        )
    }
    return make_receipt(
        {
            "public_reference": "W-104-DEC-01",
            "decided_at": "2026-12-04T10:00:00+01:00",
            "status": "final",
            "outcome": "waitlisted",
            "reason_codes": ["no_seats_at_check"],
            "uncertainty_codes": ["capacity_may_change"],
            "review_route": "workshop",
        },
        review_routes=demo_routes,
    )


if __name__ == "__main__":
    print(demo().to_json())

