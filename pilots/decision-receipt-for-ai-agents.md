# A Decision Receipt for AI Agents

[Download this card (ZIP, v1.1)](https://8a7ee474-fbbd-47c5-98e1-612cc2700a8f.usrfiles.com/archives/ff6583_24a5532a3849465db54c2f8a99157482.zip) · [Read the full Python source](../examples/decision-receipt/v1/decision_receipt.py) · [Read the tests](../examples/decision-receipt/v1/test_decision_receipt.py) · [Run instructions](../examples/decision-receipt/v1/README.md)

```sh
python decision_receipt.py
python -m unittest -v test_decision_receipt
```

When an AI agent makes or recommends a decision that affects someone, give that person a short record they can save and use. Explain what happened without exposing other people’s data or pretending to know what the system cannot explain.

## Copyable template

Decision: What was decided, and is this final or a recommendation?

Reason: What information and rules actually mattered? If the reason is not known, say so.

Uncertainty: What was missing or could change the decision?

Review: Who can reconsider it, how can the person contact them, and is there a deadline?

Reference: When was the decision made, and what reference can the person quote?

## Example

“Your request to change a workshop date was put on the waiting list. No seats were available when we checked this morning. Availability may change. If the date is wrong or you need another option, contact the workshop team and quote W-104. A person can review your request.”

## Check before shipping

Can the person tell what happened, correct a mistaken input and reach someone who can reconsider the decision? Do not expose private information, make up a reason or promise a review channel that does not exist.

## Reuse and attribution

The Python source and tests are licensed under [AGPL-3.0-only](../LICENSE-AGPL-3.0.txt). The Creative Commons notice below applies to editorial material, not code.

The text and template are available under [Creative Commons Attribution–ShareAlike 4.0 International (CC BY-SA 4.0)](https://creativecommons.org/licenses/by-sa/4.0/). You may reuse and adapt them, including commercially, with attribution. If you share an adaptation, use the same licence and indicate what you changed.

Suggested credit: “A Decision Receipt for AI Agents”, by Jacques-Louis Kreiss / Agentic Innovation Studio, originally published on The Rebel Marketer. Link back to this page.

[Original publication on The Rebel Marketer](https://therebelmarketer00.wixsite.com/the-rebel-marketer/post/a-decision-receipt-for-ai-agents)

[The Rebel Marketer](https://therebelmarketer00.wixsite.com/the-rebel-marketer) · [Licence notice](../LICENSE.md)
