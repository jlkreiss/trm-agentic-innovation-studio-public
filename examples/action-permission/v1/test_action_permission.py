# SPDX-License-Identifier: AGPL-3.0-only
import unittest
from dataclasses import replace
from datetime import datetime, timedelta, timezone

from action_permission import Action, ApprovalError, PermissionGate, demo


class TestPermissionGate(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 14, 14, tzinfo=timezone.utc)
        self.expiry = self.now + timedelta(minutes=5)
        self.gate = PermissionGate(assigned_reviewer="coordinator")
        self.send = Action("SEND", "W-104", "2026-12-14T14:00+01:00",
                           "person@example.invalid", "Booking released.")
        self.effects = []

    def approve(self, **kwargs):
        options = dict(reviewer="coordinator",
                       now=self.now, expires_at=self.expiry)
        return self.gate.approve(self.send, **(options | kwargs))

    def effect(self, action, key):
        self.effects.append((action, key))
        return True

    def execute(self, approval, *, action=None, now=None, perform=None):
        return self.gate.execute(
            approval, current_action=action or self.send, now=now or self.now,
            perform=perform or self.effect,
        )

    def test_only_draft(self):
        with self.assertRaisesRegex(ApprovalError, "no approval"):
            self.execute(None)
        self.assertEqual(self.effects, [])

    def test_wrong_approver(self):
        with self.assertRaisesRegex(ApprovalError, "not authorized"):
            self.approve(reviewer="another reviewer")

    def test_altered_message_session_recipient_or_target(self):
        for changes in (dict(message="Other text"), dict(session="Different session"),
                        dict(recipient="other@example.invalid"), dict(booking="W-999")):
            with self.subTest(changes=changes):
                approval = self.approve()
                with self.assertRaisesRegex(ApprovalError, "Action changed"):
                    self.execute(approval, action=replace(self.send, **changes))
                with self.assertRaisesRegex(ApprovalError, "INVALIDATED"):
                    self.execute(approval)
        self.assertEqual(self.effects, [])

    def test_expiry_boundary(self):
        with self.assertRaisesRegex(ApprovalError, "expired"):
            self.execute(self.approve(), now=self.expiry)
        self.assertEqual(self.effects, [])

    def test_timezone_required_for_freshness(self):
        with self.assertRaisesRegex(ApprovalError, "timezone-aware"):
            self.approve(now=self.now.replace(tzinfo=None))

    def test_send_approval_cannot_release(self):
        approval = self.approve()
        release = Action("RELEASE", self.send.booking, self.send.session, "", "")
        with self.assertRaisesRegex(ApprovalError, "Action changed"):
            self.execute(approval, action=release)
        self.assertEqual(self.effects, [])

    def test_forged_approval_is_rejected(self):
        with self.assertRaisesRegex(ApprovalError, "No matching recorded approval"):
            self.execute(replace(self.approve(), approved_by="someone else"))

    def test_retry_reuses_no_approval_and_never_resends(self):
        approval = self.approve()
        self.assertEqual(self.execute(approval), "VERIFIED")
        with self.assertRaisesRegex(ApprovalError, "VERIFIED"):
            self.execute(approval)
        self.assertEqual(self.effects, [(self.send, approval.approval_id)])

    def test_timeout_remains_unknown_and_must_not_resend(self):
        def simulate_timeout(action, key):
            self.effects.append((action, key))
            raise TimeoutError

        approval = self.approve()
        self.assertEqual(self.execute(approval, perform=simulate_timeout), "UNKNOWN")
        with self.assertRaisesRegex(ApprovalError, "UNKNOWN"):
            self.execute(approval)
        self.assertEqual(len(self.effects), 1)

    def test_user_entrypoint_trace(self):
        self.assertEqual(demo()[-1]["result"], "RELEASE")


if __name__ == "__main__":
    unittest.main()
