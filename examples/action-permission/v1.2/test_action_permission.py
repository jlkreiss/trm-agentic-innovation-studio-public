# SPDX-License-Identifier: AGPL-3.0-only
import unittest, subprocess, sys, textwrap
from tempfile import TemporaryDirectory
from pathlib import Path
from dataclasses import replace
from datetime import datetime, timedelta, timezone

from action_permission import Action, ApprovalError, PermissionGate, demo


class TestPermissionGate(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 14, 14, tzinfo=timezone.utc)
        self.expiry = self.now + timedelta(minutes=5)
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db_path = Path(tmp.name) / "gate.sqlite3"
        self.gate = PermissionGate(assigned_reviewer="coordinator", db_path=self.db_path)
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
        self.assertEqual(self.effects, [(self.send, self.gate._operation_id(self.send))])

    def test_timeout_remains_unknown_and_must_not_resend(self):
        def simulate_timeout(action, key):
            self.effects.append((action, key))
            raise TimeoutError

        approval = self.approve()
        self.assertEqual(self.execute(approval, perform=simulate_timeout), "UNKNOWN")
        with self.assertRaisesRegex(ApprovalError, "UNKNOWN"):
            self.execute(approval)
        self.assertEqual(len(self.effects), 1)

    def test_unknown_blocks_fresh_approval_after_restart_even_if_payload_changes(self):
        def timeout(action, key):
            self.effects.append((action, key))
            raise TimeoutError
        self.assertEqual(self.execute(self.approve(), perform=timeout), "UNKNOWN")
        self.gate = PermissionGate(assigned_reviewer="coordinator", db_path=self.db_path)
        with self.assertRaisesRegex(ApprovalError, r"already claimed \(UNKNOWN\)"):
            self.execute(self.approve())
        revised = replace(self.send, message="Revised text.", recipient="changed@example.invalid")
        other = self.gate.approve(revised, reviewer="coordinator", now=self.now,
                                  expires_at=self.expiry)
        with self.assertRaisesRegex(ApprovalError, r"already claimed \(UNKNOWN\)"):
            self.execute(other, action=revised)
        self.assertEqual(len(self.effects), 1)

    def test_independent_approvals_share_one_in_flight_claim(self):
        other = PermissionGate(assigned_reviewer="coordinator", db_path=self.db_path)
        second = other.approve(self.send, reviewer="coordinator", now=self.now,
                               expires_at=self.expiry)
        def dispatch(action, key):
            with self.assertRaisesRegex(ApprovalError, r"already claimed \(IN_FLIGHT\)"):
                other.execute(second, current_action=action, now=self.now, perform=self.effect)
            return self.effect(action, key)
        self.assertEqual(self.execute(self.approve(), perform=dispatch), "VERIFIED")
        with self.assertRaisesRegex(ApprovalError, r"already claimed \(VERIFIED\)"):
            self.execute(second)
        self.assertEqual(len(self.effects), 1)

    def test_abrupt_exit_leaves_durable_in_flight_claim(self):
        program = textwrap.dedent("""
            import os, sys
            from action_permission import Action, PermissionGate
            from datetime import datetime, timedelta, timezone
            g = PermissionGate(assigned_reviewer="coordinator", db_path=sys.argv[1])
            t = datetime(2026, 12, 14, 14, tzinfo=timezone.utc)
            a = Action("SEND", "W-104", "2026-12-14T14:00+01:00",
                       "person@example.invalid", "Booking released.")
            ap = g.approve(a, reviewer="coordinator", now=t, expires_at=t+timedelta(minutes=5))
            g.execute(ap, current_action=a, now=t, perform=lambda action, key: os._exit(73))
        """)
        p = subprocess.run([sys.executable, "-c", program, str(self.db_path)], timeout=15)
        self.assertEqual(p.returncode, 73)
        with self.assertRaisesRegex(ApprovalError, r"already claimed \(IN_FLIGHT\)"):
            self.execute(self.approve())
        self.assertEqual(self.effects, [])

    def test_distinct_booking_gets_distinct_key(self):
        self.assertEqual(self.execute(self.approve()), "VERIFIED")
        other = replace(self.send, booking="W-105")
        fresh = self.gate.approve(other, reviewer="coordinator", now=self.now,
                                  expires_at=self.expiry)
        self.assertEqual(self.execute(fresh, action=other), "VERIFIED")
        self.assertNotEqual(self.effects[0][1], self.effects[1][1])

    def test_user_entrypoint_trace(self):
        self.assertEqual(demo()[-1]["result"], "RELEASE")


if __name__ == "__main__":
    unittest.main()
