# SPDX-License-Identifier: AGPL-3.0-only
"""Executable checks for the Recovery Card example."""

from dataclasses import replace
import unittest

from recovery_card import (
    Approval, OriginalReceipt, RecoveryService, ReviewRequired, Seat,
    SimulatedBookingStore, demo,
)


class RecoveryCardTests(unittest.TestCase):
    def setUp(self):
        self.original = OriginalReceipt("W-104:cancellation:7", "W-104", "cancelled_in_error", "sent")
        self.store = SimulatedBookingStore()
        self.sent = []
        self.service = self.make_service(lambda *args: self.sent.append(args))

    def make_service(self, mail):
        return RecoveryService(
            original=self.original, participant="attendee-A", coordinator="coordinator",
            store=self.store, send_notice=mail,
        )

    @staticmethod
    def approval(plan, allow_notice=True):
        return Approval("coordinator", plan, True, allow_notice)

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

    def test_demo_is_an_explicitly_partial_recovery(self):
        trace = demo()
        self.assertEqual(trace["original_receipt"]["booking"], "W-104")
        self.assertEqual(trace["verified_result"]["notice_status"], "unknown")


if __name__ == "__main__":
    unittest.main()
