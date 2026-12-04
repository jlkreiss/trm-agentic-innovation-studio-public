# A Human Handoff Brief for AI Agents

[Download this card (ZIP, v1.1)](https://8a7ee474-fbbd-47c5-98e1-612cc2700a8f.usrfiles.com/archives/ff6583_1be4af483e5f4683b533e454b10fa09b.zip) · [Read the full Python source](../examples/human-handoff/v1/human_handoff.py) · [Read the tests](../examples/human-handoff/v1/test_human_handoff.py) · [Run instructions](../examples/human-handoff/v1/README.md)

```sh
python human_handoff.py
python -m unittest -v test_human_handoff
```

“W‑104: the booking page and the confirmation email show different times. No booking or notification has been changed. The workshop coordinator must confirm the correct session from the booking record. The agent stays paused until the coordinator records the time and approves any necessary correction.”

![A workshop booking ticket in a folder is passed from one person to another.](https://static.wixstatic.com/media/ff6583_a1d56d145061475fbb27c11da0cdfd9a~mv2.png)

Use it when the agent lacks authority, the records conflict, or a person asks for review. Hand over the decision the human needs to make, not the entire chat.

## Copyable template

Trigger and state: What caused the handoff, and what is currently confirmed?

Evidence: Which minimum records should the reviewer see? Mark assumptions separately.

Actions: What has already happened, and what is paused or has not been done?

Decision needed: Who owns it, what are their options, and is there a real deadline?

Closure: How will the person affected learn the outcome? What must happen before the agent resumes?

## Check before shipping

Can the reviewer continue without asking the person to start over? Does the brief distinguish conflicting records from facts, and avoid sending unrelated personal data?

## Reuse and attribution

The Python source and tests are licensed under [AGPL-3.0-only](../LICENSE-AGPL-3.0.txt). The Creative Commons notice below applies to editorial material, not code.

The text, template and original illustration are available under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Credit Jacques-Louis Kreiss / Agentic Innovation Studio, link to the original and indicate any changes.

[Original publication on The Rebel Marketer](https://therebelmarketer00.wixsite.com/the-rebel-marketer/post/a-human-handoff-brief-for-ai-agents) · [Decision Receipt](decision-receipt-for-ai-agents.md)
