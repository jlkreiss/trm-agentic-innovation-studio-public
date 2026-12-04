# SPDX-License-Identifier: AGPL-3.0-only
"""Executable checks for the Recovery Card example."""

from dataclasses import replace
import unittest

from recovery_card import (
    Approval, NoticeReceipt, OriginalReceipt, RecoveryService, ReviewRequired, Seat,
    SimulatedBookingStore, demo,
)


class RecoveryCardTests(unittest.TestCase):
    def setUp(self):
        self.original = OriginalReceipt("W-104:cancellation:7", "W-104", "cancelled_in_error", "sent")
        self.store = SimulatedBookingStore()
        self.sent = []
        self.service = self.make_service(self.commit_notice)

    def commit_notice(self, operation):
        self.sent.append(operation)
        return NoticeReceipt(operation, "provider-123", "committed")

    def make_service(self, mail, lookup=None):
        return RecoveryService(
            original=self.original, participant="attendee-A", coordinator="coordinator",
            store=self.store, send_notice=mail, lookup_notice=lookup,
        )

    @staticmethod
    def approval(plan, allow_notice=True):
        return Approval("coordinator", plan, True, allow_notice)

    def test_incomplete_or_different_original_evidence_does_not_create_plan(self):
        for action, notice in [("cancelled_intentionally", "sent"),
                               ("cancelled_in_error", "unknown"),
                               ("cancelled_in_error", "not_sent")]:
            with self.subTest(action=action, notice=notice):
                self.original = replace(self.original, action=action, notice=notice)
                with self.assertRaises(ReviewRequired):
                    self.make_service(self.commit_notice).prepare()
        self.assertEqual(self.store.read(), Seat(7, None))
        self.assertEqual(self.sent, [])

    def test_requires_fresh_approval_for_exact_plan(self):
        plan = self.service.prepare()
        for bad in (None, replace(self.approval(plan), approver="wrong"),
                    self.approval(replace(plan, participant="wrong"))):
            with self.subTest(approval=bad), self.assertRaises(ReviewRequired):
                self.service.execute(plan, bad)
        self.assertIsNone(self.store.read().occupant)
        self.assertEqual(self.sent, [])

    def test_repair_does_not_overwrite_receipt(self):
        plan = self.service.prepare()
        result = self.service.execute(plan, self.approval(plan))
        self.assertEqual((result.booking_status, result.notice_status), ("restored", "confirmed"))
        self.assertEqual(result.original_reference, self.original.reference)
        self.assertEqual(self.service.original.notice, "sent")
        self.assertEqual(self.store.read().occupant, "attendee-A")
        self.assertEqual(len(self.sent), 1)

    def test_seat_reassigned_before_execution_is_not_displaced(self):
        old = self.service.prepare()
        self.store.assign(self.store.read(), "attendee-B")
        for plan in (old, self.service.prepare()):
            with self.subTest(plan=plan), self.assertRaises(ReviewRequired):
                self.service.execute(plan, self.approval(plan))
        self.assertEqual(self.store.read().occupant, "attendee-B")
        self.assertEqual(self.sent, [])

    def test_booking_verified_then_notice_requires_separate_permission(self):
        plan = self.service.prepare()
        result = self.service.execute(plan, self.approval(plan, allow_notice=False))
        self.assertEqual((result.booking_status, result.notice_status), ("restored", "not_authorized"))
        self.assertEqual(self.sent, [])

    def test_after_write_readback_is_required_before_sending(self):
        class MismatchingReadback(SimulatedBookingStore):
            committed = False

            def assign(self, expected, participant):
                result = super().assign(expected, participant)
                self.committed = True
                return result

            def read(self):
                return Seat(9, "unexpected") if self.committed else super().read()

        self.store = MismatchingReadback()
        service = self.make_service(lambda *args: self.sent.append(args))
        plan = service.prepare()
        result = service.execute(plan, self.approval(plan))
        self.assertEqual((result.booking_status, result.notice_status), ("unverified", "not_sent"))
        self.assertEqual(self.sent, [])

    def test_timeout_keeps_uncertain_notice_and_does_not_resend(self):
        def mail(*args):
            self.sent.append(args)
            raise TimeoutError

        service = self.make_service(mail)
        plan = service.prepare()
        result = service.execute(plan, self.approval(plan))
        self.assertEqual((result.booking_status, result.notice_status), ("restored", "unknown"))
        self.assertEqual(service.execute(plan, self.approval(plan)), result)
        self.assertEqual(len(self.sent), 1)

    def test_positive_typed_matching_proof_is_required(self):
        for variant in ("noop", "wrong_id", "wrong_recipient", "wrong_message",
                        "wrong_kind", "accepted_only", "blank_reference", "untyped"):
            with self.subTest(variant=variant):
                self.setUp()

                def mail(operation):
                    if variant == "noop":
                        return None
                    if variant == "untyped":
                        return {"operation": operation, "status": "committed"}
                    changes = {
                        "wrong_id": {"event_id": "other"},
                        "wrong_recipient": {"recipient": "other"},
                        "wrong_message": {"message": "other"},
                        "wrong_kind": {"kind": "other"},
                    }.get(variant, {})
                    return NoticeReceipt(replace(operation, **changes),
                                         " " if variant == "blank_reference" else "provider-123",
                                         "accepted" if variant == "accepted_only" else "committed")

                service = self.make_service(mail)
                plan = service.prepare()
                result = service.execute(plan, self.approval(plan))
                self.assertEqual((result.booking_status, result.notice_status), ("restored", "unknown"))
                self.assertIsNone(result.notice_provider_reference)

    def test_late_proof_reconciles_without_resending_or_booking_again(self):
        lookups = []

        def send(operation):
            self.sent.append(operation)
            raise TimeoutError

        def lookup(operation):
            lookups.append(operation)
            if len(lookups) == 1:
                return NoticeReceipt(replace(operation, recipient="other"), "provider-1", "committed")
            return NoticeReceipt(operation, "provider-2", "committed")

        service = self.make_service(send, lookup)
        plan = service.prepare()
        self.assertEqual(service.execute(plan, self.approval(plan)).notice_status, "unknown")
        state = self.store.read()
        self.assertEqual(service.reconcile_notice(plan).notice_status, "unknown")
        result = service.reconcile_notice(plan)
        self.assertEqual(result.notice_status, "confirmed")
        self.assertEqual(result.notice_provider_reference, "provider-2")
        self.assertEqual(service.reconcile_notice(plan), result)
        self.assertEqual(service.execute(plan, self.approval(plan)), result)
        self.assertEqual(self.store.read(), state)
        self.assertEqual(len(self.sent), 1)
        self.assertEqual(len(lookups), 2)

    def test_reconcile_requires_record_and_does_not_lookup_unauthorized_notice(self):
        seen = []
        service = self.make_service(self.commit_notice, seen.append)
        plan = service.prepare()
        with self.assertRaises(ReviewRequired):
            service.reconcile_notice(plan)
        result = service.execute(plan, self.approval(plan, allow_notice=False))
        self.assertEqual(service.reconcile_notice(plan), result)
        self.assertEqual(seen, [])

    def test_demo_is_an_explicitly_partial_recovery(self):
        trace = demo()
        self.assertEqual(trace["original_receipt"]["booking"], "W-104")
        self.assertEqual(trace["verified_result"]["notice_status"], "unknown")


if __name__ == "__main__":
    unittest.main()
