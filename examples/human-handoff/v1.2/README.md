# A Human Handoff Brief for AI Agents

Inspect how a disagreement pauses only the affected case and requires separate permission for a notice. This standalone example uses the fictional workshop W-104. No account, API key, network or third-party package is needed.

## Run
Requires Python 3.10 or later. Extract this ZIP, open a terminal in the extracted folder, and run:

```sh
python human_handoff.py
python -m unittest -v test_human_handoff
```

If your Python 3 executable is named `python3`, use that command instead. The demo prints JSON; `example-trace.json` is an example of what you should see. The test module covers 6 cases. Source: `human_handoff.py`.

## Changes in v1.2
One in-process lock serializes review, approval, fallback and outbox changes. With two simultaneous consumers of the same approval, only one can create a simulated notice. Returned briefs, approvals and outbox data cannot mutate the desk’s internal state. Briefs are snapshots: call `get_brief(case_id)` to read the current state. This is not a cross-process or restart guarantee.

## Adapt
Use synthetic or redacted records for local validation. These examples simulate the workflow in memory. Before connecting a live service, authenticate reviewers outside the model, enforce durable access and audit records, and reconcile uncertain side effects. These examples establish no production, legal or compliance guarantee.

## Licences

Python source and tests: **AGPL-3.0-only**. Editorial material: **CC BY-SA 4.0**. See [LICENCES.md](LICENCES.md).

Fallback assignment changes eligibility in the simulation. It is not proof that the host sent an alert or that the reviewer acknowledged it.
