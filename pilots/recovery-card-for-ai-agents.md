# A Recovery Card for AI Agents

**Agentic Innovation Studio · Field pattern 04 · Editorial revision 2 · Runnable example v1.2**

An agent cancels the wrong booking and the booking system confirms it. The correction is not “undo”: if the seat has since gone to someone else, restoring the old record creates a new mistake. Even when the seat is reinstated, the original cancellation may be the last message the participant has read.

**[Download the ZIP · v1.2](https://8a7ee474-fbbd-47c5-98e1-612cc2700a8f.usrfiles.com/archives/ff6583_a79d5dcbe567409e934724211566fd0e.zip)**

[Source](https://github.com/jlkreiss/trm-agentic-innovation-studio-public/blob/main/examples/recovery-card/v1.2/recovery_card.py) · [Tests](https://github.com/jlkreiss/trm-agentic-innovation-studio-public/blob/main/examples/recovery-card/v1.2/test_recovery_card.py) · [Instructions](https://github.com/jlkreiss/trm-agentic-innovation-studio-public/blob/main/examples/recovery-card/v1.2/README.md) · [Illustrated article on The Rebel Marketer](https://therebelmarketer00.wixsite.com/the-rebel-marketer/post/a-recovery-card-for-ai-agents)

![A torn workshop ticket is joined by a visible violet repair, beside a spare ticket.](https://static.wixstatic.com/media/ff6583_8aa414da439f408cbc25e5b96993174f~mv2.png)

## The rule

a repair is a newly authorised action against current state. Preserve the original receipt. Require a conditional write on the expected revision and verify the result with a read-back. Record booking and notification as separate effects. If the original effect itself is unknown, do not compensate blindly; start with the Unknown Outcome Protocol.

## Copy the template

```text
Incident and original receipt:
Confirmed effects and evidence:
Unknown effects:
Current authoritative state and revision:
Smallest viable repair:
Preconditions and stop rule:
New approval and separate notification permission:
Read-back by effect:
Owner and next verification:
```

### Worked example · W-104

- wrong cancellation confirmed
- Seat empty at revision 7
- Reinstate A only while it is still empty at revision 7; stop if reassigned or stale
- Coordinator approves restoration and explicitly approves the corrective notice
- Read-back confirms A at revision 8
- Notice request times out; delivery unknown
- Coordinator reconciles reference W-104:cancellation:7:repair:8 without resending blindly.

## Run the example

Python 3.10+ · Standard library only

```sh
python3 recovery_card.py
python3 -m unittest -v test_recovery_card
```

The default trace returns booking_status restored and notice_status unknown. The eleven tests include a reassigned seat, mismatching read-back, lack of authority to notify, and suppression of a repeat notice after timeout.

If restoration cannot be verified, the demo does not send a notice. Suppression is in-memory and does not survive restart. In production use a durable conditional write, trusted read-back, separate notification tracking and a documented provider contract. A provider’s acceptance is not evidence that the recipient read the correction.

## What v1.2 demonstrates

The example declines unsupported original evidence. For an authorized corrective notice, only an exact, typed, committed provider receipt confirms the notice; late matching evidence can be read without another booking or send.

Eleven tests, including an intentional or unverified original cancellation, empty and mismatched proof, and read-only reconciliation after a timeout. The example trusts its simulated adapter, is not restart-durable, and cannot establish that the recipient read a notice.

[Previous standalone ZIP v1.1](https://8a7ee474-fbbd-47c5-98e1-612cc2700a8f.usrfiles.com/archives/ff6583_3923cf86964b42bb9181a6dac6f337dd.zip) · [Previous source v1.1](https://github.com/jlkreiss/trm-agentic-innovation-studio-public/tree/main/examples/recovery-card/v1)

## Primary sources

Microsoft’s Compensating Transaction pattern, [Official reference](https://learn.microsoft.com/en-us/azure/architecture/patterns/compensating-transaction) ; AWS’s Transactional Outbox pattern, [Official reference](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html) . Neither source makes this in-memory demonstration a production transaction.

## Where this fits in the collection

Permission asks whether we may act. Unknown Outcome asks whether an attempted action happened. Decision Receipt explains the recorded decision. Handoff transfers an unresolved decision. Recovery corrects an established effect.

- [A Decision Receipt for AI Agents](https://therebelmarketer00.wixsite.com/the-rebel-marketer/post/a-decision-receipt-for-ai-agents)
- [An Action Permission Card for AI Agents](https://therebelmarketer00.wixsite.com/the-rebel-marketer/post/an-action-permission-card-for-ai-agents)
- [A Human Handoff Brief for AI Agents](https://therebelmarketer00.wixsite.com/the-rebel-marketer/post/a-human-handoff-brief-for-ai-agents)
- [The Agent Has No Reply. Did It Book the Seat?](https://therebelmarketer00.wixsite.com/the-rebel-marketer/post/the-agent-has-no-reply-did-it-book-the-seat)

**Reuse.** Editorial text, non-software template and designated illustration: [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Attribute Jacques-Louis Kreiss / Agentic Innovation Studio / The Rebel Marketer and indicate changes. Python and tests: [AGPL-3.0-only](https://github.com/jlkreiss/trm-agentic-innovation-studio-public/blob/main/LICENSE-AGPL-3.0.txt).
