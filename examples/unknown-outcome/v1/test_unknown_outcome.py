# SPDX-License-Identifier: AGPL-3.0-only
import json, subprocess, sys, tempfile, unittest
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from threading import Barrier, Lock
from unknown_outcome import Intent, Evidence, Protocol, WorkshopProvider, Conflict

class Cases(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.remote = WorkshopProvider(self.root / "provider.sqlite")
        self.local = Protocol(self.root / "agent.sqlite", self.remote)
        self.intent = Intent("W104-01", "W-104", "example-participant")

    def cli(self, *args):
        return subprocess.run([sys.executable, str(Path(__file__).with_name("unknown_outcome.py")),
                               "--state", str(self.root), *args],
                              capture_output=True, text=True, timeout=10)

    def test_confirmation_and_replay(self):
        a = self.local.execute(self.intent)
        self.assertEqual(a["state"], "CONFIRMED")
        self.assertEqual(self.local.execute(self.intent), a)
        self.assertEqual(self.remote.count(), 1)

    def test_timeout_after_commit(self):
        self.assertEqual(self.local.execute(self.intent, fault="timeout-after-effect")["state"], "UNKNOWN")
        self.assertEqual(self.remote.count(), 1)
        self.assertEqual(self.local.execute(self.intent)["state"], "UNKNOWN")
        self.assertEqual(self.local.reconcile(self.intent)["state"], "CONFIRMED")

    def test_real_crash_after_commit(self):
        self.assertEqual(self.cli("execute", "--fault", "crash-after-effect").returncode, 72)
        self.assertEqual(json.loads(self.cli("execute").stdout)["state"], "UNKNOWN")
        self.assertEqual(json.loads(self.cli("verify").stdout)["state"], "CONFIRMED")
        self.assertEqual(self.remote.count(), 1)

    def test_real_crash_before_call(self):
        self.assertEqual(self.cli("execute", "--fault", "crash-before-send").returncode, 71)
        for mode in ("verify", "execute", "verify"):
            self.assertEqual(json.loads(self.cli(mode).stdout)["state"], "UNKNOWN")
        self.assertEqual(self.remote.count(), 0)

    def test_mutated_payload_same_key(self):
        self.local.execute(self.intent)
        changed = replace(self.intent, participant="different")
        for f in (self.local.execute, self.local.reconcile, self.remote.reserve):
            with self.assertRaises(Conflict):
                f(changed)
        self.assertEqual(self.remote.count(), 1)

    def test_wrong_receipt_fields(self):
        self.local.execute(self.intent, fault="timeout-after-effect")
        evidence = self.remote.lookup(self.intent.action_id)
        for changes in ({"digest": "wrong"}, {"scope": "wrong"}, {"action_id": "wrong"}, {"receipt": ""},
                        {"receipt": "   "}, {"receipt": 123}, {"receipt": b"token"}):
            with self.subTest(changes=changes):
                self.local.provider = type("Fake", (), {"lookup": lambda _, __: replace(evidence, **changes)})()
                self.assertEqual(self.local.reconcile(self.intent)["state"], "UNKNOWN")
        self.local.provider = self.remote
        self.assertEqual(self.local.reconcile(self.intent)["state"], "CONFIRMED")

    def test_cli_fails_closed_on_missing_agent_ledger(self):
        (self.root / "agent.sqlite").unlink()
        result = self.cli("execute")
        self.assertEqual(result.returncode, 4)
        self.assertFalse((self.root / "agent.sqlite").exists())
        self.assertEqual(self.remote.count(), 0)

    def test_confirmation_not_downgraded(self):
        initial = self.local.execute(self.intent)
        self.local.provider = object()
        self.assertEqual(self.local.reconcile(self.intent), initial)

    def test_positive_evidence_can_arrive_late(self):
        self.assertEqual(self.cli("execute", "--fault", "crash-before-send").returncode, 71)
        self.assertEqual(self.local.reconcile(self.intent)["state"], "UNKNOWN")
        self.remote.reserve(self.intent)  # Simulate a late successful provider record.
        self.assertEqual(self.local.reconcile(self.intent)["state"], "CONFIRMED")

    def test_unknown_action_never_accepts_provider_evidence(self):
        self.remote.reserve(self.intent)
        self.assertEqual(self.local.reconcile(self.intent)["state"], "UNCLAIMED")

    def test_concurrent_invocations_make_one_provider_call(self):
        barrier, lock = Barrier(8), Lock()
        touched = []
        backend = self.remote

        class CountingProvider:
            def reserve(self, intent):
                with lock:
                    touched.append(intent)
                return backend.reserve(intent)

        self.local.provider = CountingProvider()
        def invoke(_):
            barrier.wait(timeout=5)
            return self.local.execute(self.intent)["state"]
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(invoke, range(8)))
        self.assertEqual(len(touched), 1)
        self.assertIn("CONFIRMED", results)
        self.assertEqual(self.remote.count(), 1)

    def test_new_action_id_not_magic_business_deduplication(self):
        self.local.execute(self.intent)
        self.local.execute(replace(self.intent, action_id="W104-02"))
        self.assertEqual(self.remote.count(), 2)

    def test_conflicting_receipt_never_overwrites_committed_reference(self):
        first = self.local.execute(self.intent)
        other = Evidence(self.intent.action_id, self.intent.scope, self.intent.digest, "other")
        self.assertEqual(self.local._confirm(self.intent, other)["warning"], "CONFLICTING_PROVIDER_RECEIPT")
        self.assertEqual(self.local.reconcile(self.intent), first)

if __name__ == "__main__":
    unittest.main()
