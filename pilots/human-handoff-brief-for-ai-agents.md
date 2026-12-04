# A Human Handoff Brief for AI Agents

**Agentic Innovation Studio · Field pattern 03 · Editorial revision 2 · Runnable example v1.2**

The booking record says 14:00. The confirmation email says 16:00. Both refer to W-104. Picking the newer-looking record could send people to the wrong session. Pausing the whole queue would unnecessarily delay other workshops. Pause only the W-104 notice. Ask a named reviewer one question: Which time did the organiser approve, and what supports it?

**[Download the ZIP · v1.2](https://8a7ee474-fbbd-47c5-98e1-612cc2700a8f.usrfiles.com/archives/ff6583_f4dd53e7dfcf4ca6adb1c35c4d6d6111.zip)**

[Source](https://github.com/jlkreiss/trm-agentic-innovation-studio-public/blob/main/examples/human-handoff/v1.2/human_handoff.py) · [Tests](https://github.com/jlkreiss/trm-agentic-innovation-studio-public/blob/main/examples/human-handoff/v1.2/test_human_handoff.py) · [Instructions](https://github.com/jlkreiss/trm-agentic-innovation-studio-public/blob/main/examples/human-handoff/v1.2/README.md) · [Illustrated article on The Rebel Marketer](https://therebelmarketer00.wixsite.com/the-rebel-marketer/post/a-human-handoff-brief-for-ai-agents)

![A workshop booking ticket in a folder is passed from one person to another.](https://static.wixstatic.com/media/ff6583_a1d56d145061475fbb27c11da0cdfd9a~mv2.png)

## The rule

a handoff transfers a bounded question and relevant evidence, not blanket authority. The deadline determines who to ask next, not which source is true. Confirmation of a time and permission to send are separate. The user can hear “I’ve paused this notice while we verify the schedule”; the agent cannot claim it verified the correct time or notified attendees until the relevant event is actually established.

## Copy the template

```text
Case:
Decision requested:
Observations and references:
Unknowns:
Exact operation paused and unrelated work allowed:
Reviewer, fallback and time zone:
Required evidence:
Authority for next action:
Closure proof:
```

### Worked example · W-104

- record-W-104 says 14:00 and email-W-104 says 16:00
- Actual organiser decision unresolved
- Pause the W-104 notice; W-105 continues
- Coordinator, then workshop lead at the defined deadline
- Lead confirms 14:00 citing record-W-104
- Coordinator separately approves the W-104 14:00 notice
- Demo stores one SIMULATED_ONLY outbox item, not a delivery receipt.

## Run the example

Python 3.10+ · Standard library only

```sh
python3 human_handoff.py
python3 -m unittest -v test_human_handoff
```

Look for HUMAN_REVIEW, workshop lead as fallback and W-105 not paused. The six tests cover scope and omission of unrelated fields, one fallback, mismatched evidence, fabricated or unauthorized approval, replay and the visible intermediate state.

The code assigns a fallback and returns who to notify; it does not send an alert or verify receipt. The policy that makes a reviewer eligible to decide is separate from authentication and from proof that the supplied source is authentic. In production authenticate roles, preserve the case durably, and bind the eventual send to exact content, recipients, channel and case version.

## What v1.2 demonstrates

A process-local lock makes consumption atomic, and returned snapshots cannot change the stored brief or outbox. Fallback assignment is not evidence that an alert was delivered.

Six tests, including two concurrent attempts to use one valid approval and attempted mutations of returned snapshots. The outbox is simulated and process-local; there is no persistence after restart or real delivery.

[Previous standalone ZIP v1.1](https://8a7ee474-fbbd-47c5-98e1-612cc2700a8f.usrfiles.com/archives/ff6583_1be4af483e5f4683b533e454b10fa09b.zip) · [Previous source v1.1](https://github.com/jlkreiss/trm-agentic-innovation-studio-public/tree/main/examples/human-handoff/v1)

## Primary sources

the NIST AI RMF Core on documented oversight, [Official reference](https://airc.nist.gov/airmf-resources/airmf/5-sec-core/) ; Google SRE on explicit transfer of responsibility, [Official reference](https://sre.google/sre-book/managing-incidents/) .

## Where this fits in the collection

Permission asks whether we may act. Unknown Outcome asks whether an attempted action happened. Decision Receipt explains the recorded decision. Handoff transfers an unresolved decision. Recovery corrects an established effect.

- [A Decision Receipt for AI Agents](https://therebelmarketer00.wixsite.com/the-rebel-marketer/post/a-decision-receipt-for-ai-agents)
- [An Action Permission Card for AI Agents](https://therebelmarketer00.wixsite.com/the-rebel-marketer/post/an-action-permission-card-for-ai-agents)
- [A Recovery Card for AI Agents](https://therebelmarketer00.wixsite.com/the-rebel-marketer/post/a-recovery-card-for-ai-agents)
- [The Agent Has No Reply. Did It Book the Seat?](https://therebelmarketer00.wixsite.com/the-rebel-marketer/post/the-agent-has-no-reply-did-it-book-the-seat)

**Reuse.** Editorial text, non-software template and designated illustration: [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Attribute Jacques-Louis Kreiss / Agentic Innovation Studio / The Rebel Marketer and indicate changes. Python and tests: [AGPL-3.0-only](https://github.com/jlkreiss/trm-agentic-innovation-studio-public/blob/main/LICENSE-AGPL-3.0.txt).
