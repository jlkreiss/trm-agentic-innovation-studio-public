# Agentic Innovation Studio: Workshop W-104

Four runnable Python reference examples for an agent that needs to explain a decision, obtain permission, transfer a decision to a person, or recover from a mistake. Each example uses a fictional workshop booking and runs independently. No packages, accounts, API keys or network access are needed.

## Run it

Requires Python 3.10 or later. Extract the archive, open a terminal in this folder, and run:

```sh
python -m unittest discover -v
python run_all.py
```

On systems where Python 3 is named `python3`, replace `python` with `python3`. To inspect just one example, run its file directly:

| Example | Command | What to look for |
| --- | --- | --- |
| Decision Receipt | `python decision_receipt.py` | Someone can identify the decision, distinguish a missing reason from a known one, and follow a real review route when configured. |
| Action Permission Card | `python action_permission.py` | The approved scope stays narrow. A draft is not a send. Changed inputs invalidate approval and uncertain effects are not blindly retried. |
| Human Handoff Brief | `python human_handoff.py` | Two records disagree. Only W-104 is paused, the reviewer gets the minimum evidence, and a decision isn't permission to send. |
| Recovery Card | `python recovery_card.py` | A seat that has been reassigned isn't taken from someone else, and a repaired booking isn't confused with a delivered correction. |

`run_all.py` prints a single JSON object with the four independent traces. Save it if you want to compare outputs:

```sh
python run_all.py > workshop-traces.json
```

## Adapt it safely

Start with the included tests rather than the demo output. Swap the fictional booking evidence for fixtures drawn from your own workflow, excluding identities and sensitive details. Set expected outcomes for approval expiry, conflicting records, changes between review and execution, and lost acknowledgments. Run the tests without live credentials first.

The examples intentionally use in-memory state. They illustrate business rules, not a production permission boundary. Before connecting them to live services, establish trusted reviewer identity outside the model, store decisions and audit records durably, enforce an atomic claim on permissions, check record versions at write time, and reconcile uncertain effects across systems. Sending a cancellation notice should additionally require evidence that the underlying booking change succeeded. The examples do not grant rights, promise a review channel that has not been configured, or establish legal compliance.

See [the collection publication standard](PUBLICATION-STANDARD.md) for what each article and release must include.

## Reuse and attribution

This reference kit is offered under [Creative Commons Attribution–ShareAlike 4.0 International](https://creativecommons.org/licenses/by-sa/4.0/). Credit Jacques-Louis Kreiss / Agentic Innovation Studio and indicate changes. See [the Studio repository](https://github.com/jlkreiss/trm-agentic-innovation-studio-public) for the published cards.
