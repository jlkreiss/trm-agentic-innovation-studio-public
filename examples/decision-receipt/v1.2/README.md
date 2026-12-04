# A Decision Receipt for AI Agents

Inspect a fictional recommendation and its cited reasons, unknowns, and real review route when configured. This standalone example uses the fictional workshop W-104. No account, API key, network or third-party package is needed.

## Run
Requires Python 3.10 or later. Extract this ZIP, open a terminal in the extracted folder, and run:

```sh
python decision_receipt.py
python -m unittest -v test_decision_receipt
```

If your Python 3 executable is named `python3`, use that command instead. The demo prints JSON; `example-trace.json` is an example of what you should see. The test module covers 6 cases. Source: `decision_receipt.py`.

In v1.2, unmapped uncertainty codes produce one generic notice, without printing raw codes or model-supplied prose. Mapped reasons and uncertainties remain visible.

## Adapt
Use synthetic or redacted records for local validation. These examples simulate the workflow in memory. Before connecting a live service, authenticate reviewers outside the model, enforce durable access and audit records, and reconcile uncertain side effects. These examples establish no production, legal or compliance guarantee.

## Licences

Python source and tests: **AGPL-3.0-only**. Editorial material: **CC BY-SA 4.0**. See [LICENCES.md](LICENCES.md).

