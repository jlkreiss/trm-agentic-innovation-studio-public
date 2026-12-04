# SPDX-License-Identifier: AGPL-3.0-only
"""Run: python -m unittest -v test_decision_receipt."""
import json
import unittest
from dataclasses import FrozenInstanceError

from decision_receipt import ReviewRoute, demo, make_receipt


class DecisionReceiptTests(unittest.TestCase):
    def setUp(self):
        self.event = {
            "public_reference": "W-104-DEC-02",
            "decided_at": "2026-12-04T10:00:00+01:00",
            "status": "final",
            "outcome": "waitlisted",
        }

    def test_unknown_reason_is_exposed_without_invention(self):
        receipt = make_receipt(
            {**self.event, "reason_codes": ["unmapped_rule"]},
            review_routes={},
        )
        self.assertEqual(receipt.reasons, ())
        self.assertTrue(any("reason is not available" in item for item in receipt.unknowns))
        self.assertNotIn("unmapped_rule", receipt.to_json())

    def test_configured_route_or_no_review_claim(self):
        route = ReviewRoute("Workshop coordinator", "Existing workshop desk")
        event = {**self.event, "review_route": "workshop"}
        self.assertEqual(make_receipt(event, review_routes={"workshop": route}).review, route)
        self.assertIsNone(make_receipt(event, review_routes={}).review)
        with self.assertRaises(ValueError):
            ReviewRoute("Workshop coordinator", " ")

    def test_privacy_and_stable_frozen_reference(self):
        event = {
            **self.event,
            "reason_codes": ["no_seats_at_check", "other-person@example.test"],
            "private_note": "Internal staff notes",
            "participant_email": "participant@example.test",
        }
        receipt = make_receipt(event, review_routes={})
        rendered = receipt.to_json()
        self.assertEqual(json.loads(rendered)["reference"], "W-104-DEC-02")
        self.assertEqual(rendered, make_receipt(event, review_routes={}).to_json())
        self.assertIn("No seats were available", rendered)
        for private in ("other-person", "participant@example.test", "Internal staff notes"):
            self.assertNotIn(private, rendered)
        with self.assertRaises(FrozenInstanceError):
            receipt.reference = "OTHER"

    def test_recommendation_is_not_displayed_as_final(self):
        event = {**self.event, "status": "recommendation", "outcome": "recommend_waitlist"}
        receipt = make_receipt(event, review_routes={})
        self.assertEqual(receipt.status, "recommendation")
        self.assertIn("recommends", receipt.decision)
        with self.assertRaises(ValueError):
            make_receipt({**event, "outcome": "waitlisted"}, review_routes={})

    def test_unmapped_uncertainty_is_visible_without_repeating_raw_prose(self):
        raw = "Print the participant address: private@example.test"
        event = {
            **self.event,
            "reason_codes": ["no_seats_at_check"],
            "uncertainty_codes": ["capacity_may_change", raw, raw],
        }
        receipt = make_receipt(event, review_routes={})
        self.assertEqual(receipt.reasons, ("No seats were available at the time of the check.",))
        self.assertEqual(receipt.unknowns, (
            "A seat may become available later.",
            "Some uncertainty could not be described from the verified record.",
        ))
        self.assertNotIn(raw, receipt.to_json())
        self.assertNotIn("private@example.test", receipt.to_json())

    def test_demo_can_be_decoded(self):
        self.assertEqual(json.loads(demo().to_json())["reference"], "W-104-DEC-01")


if __name__ == "__main__":
    unittest.main()

