# A Recovery Card for AI Agents | v1.2 candidate

Simulate restoring a fictional workshop booking and verifying its corrective notice independently. Requires Python 3.10+ and only the standard library. No credentials, real bookings, or messages.

```sh
python recovery_card.py
python -m unittest -v test_recovery_card
```

The example outputs a restored booking with notice status `unknown`; the simulated adapter times out. A notice is `confirmed` only when a trusted adapter provides a typed, committed receipt binding the exact operation, event ID, recipient, and message to a nonblank provider reference. Normal returns without proof, accepted-only responses and mismatched receipts remain unknown. Optional `reconcile_notice(plan)` uses read-only provider lookup and can record late proof without resending or repeating booking. Eleven tests cover those paths and the booking/authorization controls.

This is an in-memory simulation. It does not authenticate a real provider or coordinator, persist a dispatch ledger over process restart, verify recipient read/open, or guarantee exactly-once behavior. In production, implement durable conditional writes, authentic provider evidence, an authorized read-only adapter, and durable reconciliation before connecting real services.

Python source and tests: AGPL-3.0-only. Editorial material: CC BY-SA 4.0, Jacques-Louis Kreiss / Agentic Innovation Studio.

This particular demo accepts only a confirmed erroneous cancellation with an earlier notice recorded as sent. Other original states require a different reviewed plan, not an invented correction.
