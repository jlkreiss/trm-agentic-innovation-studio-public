# SPDX-License-Identifier: AGPL-3.0-only
"""Recovery Card reference demo: Python 3.10+, simulated records and mail only."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from threading import RLock
from typing import Callable, Literal


class ReviewRequired(RuntimeError):
    """Stop: a fresh decision is needed before making another change."""


@dataclass(frozen=True)
class OriginalReceipt:
    reference: str
    booking: str
    action: str
    notice: str


@dataclass(frozen=True)
class Seat:
    revision: int
    occupant: str | None


class SimulatedBookingStore:
    """Compare-and-set is atomic here; use a transaction in a real adapter."""

    def __init__(self) -> None:
        self._seat = Seat(revision=7, occupant=None)
        self._lock = RLock()

    def read(self) -> Seat:
        with self._lock:
            return self._seat

    def assign(self, expected: Seat, participant: str) -> Seat:
        with self._lock:
            if self._seat != expected or self._seat.occupant is not None:
                raise ReviewRequired("Seat is occupied or the booking revision changed.")
            self._seat = Seat(revision=self._seat.revision + 1, occupant=participant)
            return self._seat


@dataclass(frozen=True)
class RecoveryPlan:
    original_reference: str
    booking: str
    expected_seat: Seat
    participant: str
    action: Literal["reinstate", "offer_alternative"]
    correction: str


@dataclass(frozen=True)
class Approval:
    # Construct only from a separately recorded human decision in a real system.
    approver: str
    plan: RecoveryPlan
    allow_reinstatement: bool
    allow_notice: bool


@dataclass(frozen=True)
class RecoveryResult:
    original_reference: str
    booking_status: str
    notice_status: str
    event_id: str


class RecoveryService:
    def __init__(
        self,
        *,
        original: OriginalReceipt,
        participant: str,
        coordinator: str,
        store: SimulatedBookingStore,
        send_notice: Callable[[str, str, str], None],
    ) -> None:
        self.original = original
        self.participant = participant
        self.coordinator = coordinator
        self.store = store
        self.send_notice = send_notice
        self._results: dict[RecoveryPlan, RecoveryResult] = {}
        self._lock = RLock()

    def prepare(self) -> RecoveryPlan:
        seat = self.store.read()
        if seat.occupant is not None:
            action, correction = "offer_alternative", ""
        else:
            action = "reinstate"
            correction = (
                f"Your workshop booking {self.original.booking} is restored. "
                "The earlier cancellation notice was sent in error."
            )
        return RecoveryPlan(
            self.original.reference, self.original.booking, seat,
            self.participant, action, correction,
        )

    def execute(self, plan: RecoveryPlan, approval: Approval | None) -> RecoveryResult:
        with self._lock:
            if (
                approval is None or approval.approver != self.coordinator
                or approval.plan != plan or not approval.allow_reinstatement
            ):
                raise ReviewRequired("A new coordinator approval for this exact plan is required.")
            if plan.action != "reinstate":
                raise ReviewRequired("Seat already taken; take no action and review alternatives.")
            if plan in self._results:
                return self._results[plan]  # No repeat booking or resend.
            if plan != self.prepare():
                raise ReviewRequired("The plan is stale or does not match the booking; review again.")
            committed = self.store.assign(plan.expected_seat, plan.participant)
            event_id = f"{plan.original_reference}:repair:{committed.revision}"
            if self.store.read() != committed:
                result = RecoveryResult(plan.original_reference, "unverified", "not_sent", event_id)
                self._results[plan] = result
                return result

            # Record unknown before invoking a separately authorized external effect.
            # In production the record needs to survive restarts (durable outbox).
            result = RecoveryResult(plan.original_reference, "restored", "not_authorized", event_id)
            if approval.allow_notice:
                result = RecoveryResult(plan.original_reference, "restored", "unknown", event_id)
                self._results[plan] = result
                try:
                    self.send_notice(plan.participant, plan.correction, event_id)
                except (TimeoutError, ConnectionError):
                    return result  # It might have arrived; reconcile, never blindly resend.
                result = RecoveryResult(plan.original_reference, "restored", "confirmed", event_id)
            self._results[plan] = result
            return result


def demo() -> dict[str, object]:
    def uncertain_mail(recipient: str, message: str, event_id: str) -> None:
        raise TimeoutError("Simulated ambiguous mail delivery")

    original = OriginalReceipt("W-104:cancellation:7", "W-104", "cancelled_in_error", "sent")
    service = RecoveryService(
        original=original,
        participant="fictional-attendee-A",
        coordinator="fictional-coordinator",
        store=SimulatedBookingStore(),
        send_notice=uncertain_mail,
    )
    plan = service.prepare()
    result = service.execute(plan, Approval("fictional-coordinator", plan, True, True))
    return {
        "original_receipt": asdict(original),
        "recovery_plan": asdict(plan),
        "verified_result": asdict(result),
        "remaining_action": "Reconcile delivery before attempting any resend.",
    }


if __name__ == "__main__":
    print(json.dumps(demo(), indent=2))
