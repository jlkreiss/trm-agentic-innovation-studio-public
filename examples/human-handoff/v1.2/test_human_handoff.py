# SPDX-License-Identifier: AGPL-3.0-only
from concurrent.futures import ThreadPoolExecutor
import json
from threading import Barrier
import unittest
from datetime import datetime, timedelta

from human_handoff import HandoffDesk, NoticeApproval, demo


class HandoffTests(unittest.TestCase):
    def setUp(self):
        self.desk = HandoffDesk()
        self.due = datetime.fromisoformat("2026-12-14T12:00:00+01:00")
        self.brief = self.desk.open_conflict(
            "W-104",
            [
                {"source": "booking", "reference": "booking-1", "time": "14:00"},
                {"source": "email", "reference": "email-2", "time": "16:00",
                 "participant_email": "private@example.invalid",
                 "unrelated_body": "DO NOT COPY"},
            ],
            reviewer="coordinator", fallback="lead", reminder_due=self.due,
        )

    def test_only_affected_case_pauses_and_private_fields_do_not_leave_record(self):
        self.assertTrue(self.desk.notice_is_paused("W-104"))
        self.assertFalse(self.desk.notice_is_paused("W-105"))
        summary = json.dumps(self.brief.summary())
        self.assertNotIn("private@example.invalid", summary)
        self.assertNotIn("DO NOT COPY", summary)
        self.assertEqual(self.brief.summary()["state"], "HUMAN_REVIEW")
        self.assertEqual(self.desk.outbox, [])

    def test_fallback_is_assigned_once_and_only_when_due(self):
        self.assertIsNone(self.desk.check_deadline("W-104", self.due - timedelta(seconds=1)))
        with self.assertRaises(PermissionError):
            self.desk.confirm_time("W-104", reviewer="lead", time="14:00",
                                   source_reference="booking-1")
        self.assertEqual(self.desk.check_deadline("W-104", self.due), "lead")
        self.assertIsNone(self.desk.check_deadline("W-104", self.due + timedelta(hours=1)))
        self.desk.confirm_time("W-104", reviewer="lead", time="14:00",
                               source_reference="booking-1")
        self.assertEqual(self.desk.get_brief("W-104").summary()["confirmed_time"], "14:00")

    def test_time_requires_evidence_and_confirmation_does_not_authorize_send(self):
        with self.assertRaises(ValueError):
            self.desk.confirm_time("W-104", reviewer="coordinator", time="14:00",
                                   source_reference="email-2")
        self.desk.confirm_time("W-104", reviewer="coordinator", time="14:00",
                               source_reference="booking-1")
        self.assertTrue(self.desk.notice_is_paused("W-104"))
        self.assertEqual(self.desk.outbox, [])
        self.assertIsNone(self.desk.check_deadline("W-104", self.due))
        with self.assertRaises(PermissionError):
            self.desk.simulate_notice(None)
        with self.assertRaises(PermissionError):
            self.desk.simulate_notice(NoticeApproval("W-104", "16:00", "coordinator", "unissued"))
        with self.assertRaises(PermissionError):
            self.desk.approve_notice("W-104", coordinator="lead")
        valid = self.desk.approve_notice("W-104", coordinator="coordinator")
        with self.assertRaises(PermissionError):
            self.desk.simulate_notice(
                NoticeApproval("W-104", "14:00", "coordinator", "unissued")
            )
        self.assertEqual(self.desk.outbox, [])
        self.assertEqual(self.desk.simulate_notice(valid)["delivery"], "SIMULATED_ONLY")
        self.assertFalse(self.desk.notice_is_paused("W-104"))
        with self.assertRaises(ValueError):
            self.desk.simulate_notice(valid)
        self.assertEqual(len(self.desk.outbox), 1)

    def _approve(self):
        self.desk.confirm_time("W-104", reviewer="coordinator", time="14:00",
                               source_reference="booking-1")
        return self.desk.approve_notice("W-104", coordinator="coordinator")

    def test_one_of_two_concurrent_consumers_claims_the_notice(self):
        approval = self._approve()
        ready = Barrier(2, timeout=5)

        def consume():
            ready.wait()
            try:
                return self.desk.simulate_notice(approval)["delivery"]
            except ValueError as exc:
                return str(exc)

        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(lambda _: consume(), range(2)))
        self.assertCountEqual(outcomes, ["SIMULATED_ONLY", "notice already simulated"])
        self.assertEqual(len(self.desk.outbox), 1)

    def test_detached_brief_outbox_and_notice_cannot_change_private_state(self):
        self.brief.review_time = "16:00"
        self.brief.notice_sent = True
        all_briefs = self.desk.briefs
        all_briefs["W-104"].review_time = "16:00"
        all_briefs.clear()
        evidence_snapshot = self.desk.get_brief("W-104")
        object.__setattr__(evidence_snapshot.evidence[0], "time", "17:00")
        self.assertIsNone(self.desk.get_brief("W-104").review_time)
        self.assertEqual(self.desk.get_brief("W-104").evidence[0].time, "14:00")
        self.assertTrue(self.desk.notice_is_paused("W-104"))
        with self.assertRaises(PermissionError):
            self.desk.approve_notice("W-104", coordinator="coordinator")

        approval = self._approve()
        sent = self.desk.simulate_notice(approval)
        sent["confirmed_time"] = "16:00"
        outbox = self.desk.outbox
        outbox[0]["delivery"] = "REAL"
        outbox.append({})
        self.assertEqual(self.desk.outbox, [{
            "case_id": "W-104", "confirmed_time": "14:00", "delivery": "SIMULATED_ONLY"
        }])

    def test_demo_captures_intermediate_state(self):
        trace = demo()
        self.assertFalse(trace["reviewed_before_notice_approval"]["notice_sent"])
        self.assertEqual(trace["simulated_outbox"][0]["case_id"], "W-104")
        self.assertTrue(trace["closed"]["notice_sent"])


if __name__ == "__main__":
    unittest.main()
