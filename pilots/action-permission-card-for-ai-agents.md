# An Action Permission Card for AI Agents

[Download this card (ZIP, v1.1)](https://8a7ee474-fbbd-47c5-98e1-612cc2700a8f.usrfiles.com/archives/ff6583_d07d9dabb7b84f94b6328b622343ebc4.zip) · [Read the full Python source](../examples/action-permission/v1/action_permission.py) · [Read the tests](../examples/action-permission/v1/test_action_permission.py) · [Run instructions](../examples/action-permission/v1/README.md)

```sh
python action_permission.py
python -m unittest -v test_action_permission
```

A workshop coordinator asks an agent to prepare a notice about releasing a reserved seat. The agent drafts the notice. It does not release the seat or send the message. Before either step, it shows the precise booking, the recipient and what cannot be undone. Only an explicit yes to that exact action lets it proceed.

![An envelope and a workshop ticket wait before a violet line, with an empty seat beyond it.](https://static.wixstatic.com/media/ff6583_bde9f557cde846b780c4e23856ea02fd~mv2.png)

Use it before an agent sends, publishes, cancels, spends, or changes something that affects someone. The person approving should see the exact action and its consequences. Permission to prepare is not permission to execute.

## Copyable template

Action and target: What exactly will happen, to which record, and who will be affected?

Limits: When may it happen? What may be shared or spent? What is explicitly out of scope?

Reversibility: What can be undone and what cannot?

Approval: Who can authorize this exact action, for how long, and how is the choice recorded?

Default: If approval is missing, expired, or the target or terms change, stop and request a new decision.

## Example

“Workshop W‑104: release one seat from the 14 December session and notify this participant only. No refunds or other booking changes are authorized. The seat may be taken by someone else, and the notice cannot be recalled. Approval applies to this action only and expires at 17:00.”

## Check before shipping

Could the approver detect a wrong booking or recipient before saying yes? If the draft, recipient, or consequence changes after approval, does execution stop?

## Reuse and attribution

The Python source and tests are licensed under [AGPL-3.0-only](../LICENSE-AGPL-3.0.txt). The Creative Commons notice below applies to editorial material, not code.

The text, template and original illustration are available under [Creative Commons Attribution–ShareAlike 4.0 International (CC BY-SA 4.0)](https://creativecommons.org/licenses/by-sa/4.0/). Credit Jacques-Louis Kreiss / Agentic Innovation Studio, link to the original, and indicate any changes.

[Original publication on The Rebel Marketer](https://therebelmarketer00.wixsite.com/the-rebel-marketer/post/an-action-permission-card-for-ai-agents) · [Companion pilot: A Decision Receipt for AI Agents](decision-receipt-for-ai-agents.md)
