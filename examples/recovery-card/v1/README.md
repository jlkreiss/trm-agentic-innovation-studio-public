# A Recovery Card for AI Agents

Inspect a verified repair, an unchanged third-party reservation, and an uncertain notice delivery. This standalone example uses the fictional workshop W-104. No account, API key, network or third-party package is needed.

## Run
Requires Python 3.10 or later. Extract this ZIP, open a terminal in the extracted folder, and run:

```sh
python recovery_card.py
python -m unittest -v test_recovery_card
```

If your Python 3 executable is named `python3`, use that command instead. The demo prints JSON; `example-trace.json` is an example of what you should see. The test module covers 7 cases. Source: `recovery_card.py`.

## Adapt
Use synthetic or redacted records for local validation. These examples simulate the workflow in memory. Before connecting a live service, authenticate reviewers outside the model, enforce durable access and audit records, and reconcile uncertain side effects. These examples establish no production, legal or compliance guarantee.

## Licences

Python source and tests: **AGPL-3.0-only**. Editorial material: **CC BY-SA 4.0**. See [LICENCES.md](../../../LICENSE.md). Release 1.1 changes licence notices only.
