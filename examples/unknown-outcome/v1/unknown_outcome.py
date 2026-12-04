# SPDX-License-Identifier: AGPL-3.0-only
"""A conservative external-action protocol. All effects are simulated locally."""
import argparse, hashlib, json, os, sqlite3
from contextlib import closing
from dataclasses import asdict, dataclass
from pathlib import Path

@dataclass(frozen=True)
class Intent:
    action_id: str
    workshop: str
    participant: str
    scope: str = "local-workshops/v1"

    def __post_init__(self):
        values = asdict(self)
        if any(not isinstance(x, str) or not x.strip() or len(x) > 200
               for x in values.values()):
            raise ValueError("Expected nonempty bounded text fields")
        if self.scope != "local-workshops/v1":
            raise ValueError("Unknown provider scope")

    @property
    def digest(self):
        raw = json.dumps({"operation": "reserve", **asdict(self)},
                         sort_keys=True, ensure_ascii=True, separators=(",", ":"))
        return hashlib.sha256(raw.encode("ascii")).hexdigest()

@dataclass(frozen=True)
class Evidence:
    action_id: str
    scope: str
    digest: str
    receipt: str

class Conflict(ValueError):
    pass

def connect(path):
    db = sqlite3.connect(path, timeout=5)
    db.execute("PRAGMA synchronous=FULL")
    return db

class WorkshopProvider:
    def __init__(self, path):
        self.path = path
        with closing(connect(path)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS bookings (
              action_id TEXT PRIMARY KEY, scope TEXT NOT NULL, digest TEXT NOT NULL,
              receipt TEXT NOT NULL, workshop TEXT NOT NULL, participant TEXT NOT NULL)""")

    def lookup(self, action_id):
        with closing(connect(self.path)) as db:
            r = db.execute("SELECT action_id,scope,digest,receipt FROM bookings "
                           "WHERE action_id=?", (action_id,)).fetchone()
        return Evidence(*r) if r else None

    def reserve(self, intent):
        # In the live system this would be the remote service, not a shared transaction.
        with closing(connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("INSERT INTO bookings VALUES (?,?,?,?,?,?) "
                       "ON CONFLICT(action_id) DO NOTHING",
                       (intent.action_id, intent.scope, intent.digest,
                        "booking-" + intent.digest[:20], intent.workshop, intent.participant))
            row = db.execute("SELECT action_id,scope,digest,receipt FROM bookings "
                             "WHERE action_id=?", (intent.action_id,)).fetchone()
            if row[1:3] != (intent.scope, intent.digest):
                raise Conflict("Provider key already binds a different intent")
        return Evidence(*row)

    def count(self):
        with closing(connect(self.path)) as db:
            return db.execute("SELECT count(*) FROM bookings").fetchone()[0]

class Protocol:
    def __init__(self, path, provider):
        self.path, self.provider = path, provider
        with closing(connect(path)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS actions (
              action_id TEXT PRIMARY KEY, scope TEXT NOT NULL, digest TEXT NOT NULL,
              receipt TEXT)""")

    def _read(self, db, intent):
        row = db.execute("SELECT scope,digest,receipt FROM actions WHERE action_id=?",
                         (intent.action_id,)).fetchone()
        if row and row[:2] != (intent.scope, intent.digest):
            raise Conflict("Existing action ID is bound to a different intent")
        return row

    @staticmethod
    def _result(row, reason=None):
        if row and row[2]:
            return {"state": "CONFIRMED", "receipt": row[2]}
        if row:
            return {"state": "UNKNOWN", "reason": reason or "NO_POSITIVE_EVIDENCE",
                    "next": "VERIFY_WITH_PROVIDER_OR_ESCALATE; DO_NOT_RESEND"}
        return {"state": "UNCLAIMED"}

    def _confirm(self, intent, evidence):
        if (not isinstance(evidence, Evidence) or
            (evidence.action_id, evidence.scope, evidence.digest) !=
            (intent.action_id, intent.scope, intent.digest) or
            not isinstance(evidence.receipt, str) or not evidence.receipt.strip()):
            with closing(connect(self.path)) as db:
                return self._result(self._read(db, intent), "MISSING_OR_MISMATCHED_EVIDENCE")
        with closing(connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = self._read(db, intent)
            if row and row[2] and row[2] != evidence.receipt:
                return {**self._result(row), "warning": "CONFLICTING_PROVIDER_RECEIPT"}
            if row and not row[2]:
                db.execute("UPDATE actions SET receipt=? WHERE action_id=? AND receipt IS NULL",
                           (evidence.receipt, intent.action_id))
            return self._result(self._read(db, intent))

    def execute(self, intent, *, fault=None):
        with closing(connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = self._read(db, intent)
            if row:
                return self._result(row)
            db.execute("INSERT INTO actions VALUES (?,?,?,NULL)",
                       (intent.action_id, intent.scope, intent.digest))
        if fault == "crash-before-send":
            os._exit(71)  # Real abrupt termination, demo CLI only.
        try:
            evidence = self.provider.reserve(intent)
            if fault == "crash-after-effect":
                os._exit(72)
            if fault == "timeout-after-effect":
                raise TimeoutError("Simulated lost response")
        except (TimeoutError, OSError, Conflict, sqlite3.Error):
            with closing(connect(self.path)) as db:
                return self._result(self._read(db, intent), "PROVIDER_OUTCOME_UNCERTAIN")
        return self._confirm(intent, evidence)

    def reconcile(self, intent):
        with closing(connect(self.path)) as db:
            row = self._read(db, intent)
            if not row or row[2]:
                return self._result(row)
        try:
            evidence = self.provider.lookup(intent.action_id)
        except (OSError, sqlite3.Error, Conflict):
            evidence = None
        return self._confirm(intent, evidence)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--state", type=Path, required=True)
    p.add_argument("--action-id", default="W104-01")
    p.add_argument("--participant", default="example-participant")
    p.add_argument("command", choices=["execute", "verify", "count"])
    p.add_argument("--fault", choices=["crash-before-send", "crash-after-effect",
                                      "timeout-after-effect"])
    a = p.parse_args()
    agent_file = a.state / "agent.sqlite"
    provider_file = a.state / "provider.sqlite"
    if agent_file.exists() != provider_file.exists():
        p.exit(4, "Incomplete state: do not recreate a missing ledger.\n")
    if a.command == "count" and not provider_file.exists():
        p.exit(4, "No existing state to inspect.\n")
    a.state.mkdir(parents=True, exist_ok=True)
    provider = WorkshopProvider(a.state / "provider.sqlite")
    if a.command == "count":
        result = {"provider_bookings": provider.count()}
    else:
        protocol = Protocol(a.state / "agent.sqlite", provider)
        i = Intent(a.action_id, "W-104", a.participant)
        try:
            result = protocol.execute(i, fault=a.fault) if a.command == "execute" else protocol.reconcile(i)
        except Conflict as e:
            print(json.dumps({"state": "CONFLICT", "reason": str(e)}))
            return 3
    print(json.dumps(result, sort_keys=True))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
