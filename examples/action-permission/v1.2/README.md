# An Action Permission Card for AI Agents | v1.2 candidate

Python 3.10+ and its standard library only. Nothing here sends email or changes a real booking.

Run `python3 action_permission.py` and `python3 -m unittest -v test_action_permission`.
The CLI ends with RELEASE as its only simulated effect; see example-trace.json. The 14 tests include independent approvals, an edited payload, timeouts, an actual abrupt child-process exit, and a distinct booking.

The application assigns a canonical business identity: one RELEASE and one SEND per booking/session in this demo. SQLite stores the exact approval and commits a unique claim before dispatch. A fresh approval or a changed message does not bypass an UNKNOWN or IN_FLIGHT claim for the same business action. A crash before dispatch may permanently leave this action unresolved: stop and reconcile with a real provider before considering any new action. There is no automatic replay or reconciliation API in this example.

The boundary requires the retained ledger and canonical IDs. Introducing a new database file or inventing a new session key bypasses it. A trusted host owns those inputs, authenticates the reviewer and securely stores the database; the sample does none of these. VERIFIED means a local fake adapter returned the literal boolean True; a real adapter needs exact committed evidence. This is not a general exactly-once or delivery guarantee.

Source and tests: AGPL-3.0-only. Editorial documentation: CC BY-SA 4.0, Jacques-Louis Kreiss / Agentic Innovation Studio / The Rebel Marketer. See LICENCES.md.
