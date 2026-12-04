# SPDX-License-Identifier: AGPL-3.0-only
"""Recovery Card reference demo: Python 3.10+, simulated records and mail only."""

from __future__ import annotations

import json
from dataclasses import replace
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
class NoticeOperation:
    event_id: str
    recipient: str
    message: str
    kind: str = "send_booking_correction"


@dataclass(frozen=True)
class NoticeReceipt:
    operation: NoticeOperation
    provider_reference: str
    status: Literal["committed", "accepted"]


@dataclass(frozen=True)
class RecoveryResult:
    original_reference: str
    booking_status: str
    notice_status: str
    event_id: str
    notice_provider_reference: str | None = None


class RecoveryService:
    def __init__(
        self,
        *,
        original: OriginalReceipt,
        participant: str,
        coordinator: str,
        store: SimulatedBookingStore,
        send_notice: Callable[[NoticeOperation], NoticeReceipt | None],
        lookup_notice: Callable[[NoticeOperation], NoticeReceipt | None] | None = None,
    ) -> None:
        self.original = original
        self.participant = participant
        self.coordinator = coordinator
        self.store = store
        self.send_notice = send_notice
        self.lookup_notice = lookup_notice
        self._results: dict[RecoveryPlan, RecoveryResult] = {}
        self._lock = RLock()

    def prepare(self) -> RecoveryPlan:
        # This specific pattern repairs a confirmed erroneous cancellation
        # and a confirmed earlier notice, not an arbitrary reversal.
        if (self.original.action, self.original.notice) != ("cancelled_in_error", "sent"):
            raise ReviewRequired("This recovery requires a confirmed erroneous cancellation and confirmed earlier notice.")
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
                    receipt = self.send_notice(self._operation(plan, result))
                except (TimeoutError, ConnectionError):
                    return result  # It might have arrived; reconcile, never blindly resend.
                result = self._confirm(plan, result, receipt)
            self._results[plan] = result
            return result

    @staticmethod
    def _operation(plan: RecoveryPlan, result: RecoveryResult) -> NoticeOperation:
        return NoticeOperation(result.event_id, plan.participant, plan.correction)

    @classmethod
    def _confirm(cls, plan: RecoveryPlan, result: RecoveryResult, receipt: object) -> RecoveryResult:
        if (
            isinstance(receipt, NoticeReceipt)
            and receipt.status == "committed"
            and receipt.operation == cls._operation(plan, result)
            and isinstance(receipt.provider_reference, str)
            and receipt.provider_reference.strip()
        ):
            return replace(result, notice_status="confirmed",
                           notice_provider_reference=receipt.provider_reference)
        return result

    def reconcile_notice(self, plan: RecoveryPlan) -> RecoveryResult:
        """Use provider lookup only. No booking write or notice replay."""
        with self._lock:
            if plan not in self._results:
                raise ReviewRequired("No recorded recovery for this plan.")
            result = self._results[plan]
            if result.notice_status != "unknown" or self.lookup_notice is None:
                return result
            try:
                receipt = self.lookup_notice(self._operation(plan, result))
            except (TimeoutError, ConnectionError):
                return result
            result = self._confirm(plan, result, receipt)
            self._results[plan] = result
            return result


def demo() -> dict[str, object]:
    def uncertain_mail(operation: NoticeOperation) -> None:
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
