# A Decision Receipt for AI Agents

**Agentic Innovation Studio · Field pattern 01 · Editorial revision 2 · Runnable example v1.2**

The workshop agent checks whether it can move a participant’s reservation. The booking system shows no free seats. The agent recommends the waiting list, but the coordinator hasn’t recorded a decision. The participant gets a message anyway: “You’ve been waitlisted. Contact support to appeal.” The recommendation was real; the waitlist decision and appeal route were not established. The person might stop looking for alternatives because of a status the agent invented.

**[Download the ZIP · v1.2](https://8a7ee474-fbbd-47c5-98e1-612cc2700a8f.usrfiles.com/archives/ff6583_b2b0160e07e84c9e878ff242e39c9d9a.zip)**

[Source](https://github.com/jlkreiss/trm-agentic-innovation-studio-public/blob/main/examples/decision-receipt/v1.2/decision_receipt.py) · [Tests](https://github.com/jlkreiss/trm-agentic-innovation-studio-public/blob/main/examples/decision-receipt/v1.2/test_decision_receipt.py) · [Instructions](https://github.com/jlkreiss/trm-agentic-innovation-studio-public/blob/main/examples/decision-receipt/v1.2/README.md) · [Illustrated article on The Rebel Marketer](https://therebelmarketer00.wixsite.com/the-rebel-marketer/post/a-decision-receipt-for-ai-agents)

![A paper receipt with a small violet mark rests on a dark charcoal surface.](https://static.wixstatic.com/media/ff6583_03bac81cada84be1878462183cf0a23a~mv2.png)

## The rule

generate the receipt from the authoritative decision event and verified public evidence, not from the model’s account of its own reasoning. A receipt can explain a decision without proving that a separate booking action happened.

## What the system knows and can say

- Recommendation only → “The agent recommends the waiting list. No final decision has been recorded.”
- Final recorded waitlist decision → “Your request was put on the waiting list.” This does not imply a seat was reserved.
- Verified availability check → “No seats were available at the time of the check.” This is not a finding of ineligibility.
- Missing reason → say the verified reason is unavailable. Missing verified review route → do not invent one.

## Copy the template

```text
Decision and status:
Verified reason:
Remaining uncertainty:
Verified review owner, channel and deadline if provided:
Stable public reference and time:
```

### Worked example · W-104

- Final waitlist decision
- No seats at the check
- A seat may open later
- Ask the fictional workshop coordinator through the booking help desk, quote W-104-DEC-01
- Recorded 4 December 2026, 10:00 CET.

## Run the example

Python 3.10+ · Standard library only

```sh
python3 decision_receipt.py
python3 -m unittest -v test_decision_receipt
```

The demo prints JSON with reference W-104-DEC-01 and status final. The six tests cover, among other things, an unmapped reason, a missing review route, and a recommendation that must stay a recommendation.

The program does not check whether the outcome has really been recorded outside the supplied input, whether the contact is reachable, or whether the reference is anonymous or unique. An unrecognized uncertainty code produces a generic notice; its raw content is not reproduced. In production, review omissions, bind status to the system of record and keep the restricted evidence separate from the participant’s copy. If the decision changes, issue a new receipt rather than rewriting the old one.

## What v1.2 demonstrates

An unmapped uncertainty now produces a generic notice without echoing raw input; known reasons and known uncertainties stay visible.

Six tests, including a recorded reason paired with an unmapped uncertainty and misleading free text. The supplied decision and review route still have to be verified by the host.

[Previous standalone ZIP v1.1](https://8a7ee474-fbbd-47c5-98e1-612cc2700a8f.usrfiles.com/archives/ff6583_24a5532a3849465db54c2f8a99157482.zip) · [Previous source v1.1](https://github.com/jlkreiss/trm-agentic-innovation-studio-public/tree/main/examples/decision-receipt/v1)

## Primary sources

NIST AI RMF Core, [Official reference](https://airc.nist.gov/airmf-resources/airmf/5-sec-core/) (documentation and oversight principles, not a certificate of compliance).

## Where this fits in the collection

Permission asks whether we may act. Unknown Outcome asks whether an attempted action happened. Decision Receipt explains the recorded decision. Handoff transfers an unresolved decision. Recovery corrects an established effect.

- [An Action Permission Card for AI Agents](https://therebelmarketer00.wixsite.com/the-rebel-marketer/post/an-action-permission-card-for-ai-agents)
- [A Human Handoff Brief for AI Agents](https://therebelmarketer00.wixsite.com/the-rebel-marketer/post/a-human-handoff-brief-for-ai-agents)
- [A Recovery Card for AI Agents](https://therebelmarketer00.wixsite.com/the-rebel-marketer/post/a-recovery-card-for-ai-agents)
- [The Agent Has No Reply. Did It Book the Seat?](https://therebelmarketer00.wixsite.com/the-rebel-marketer/post/the-agent-has-no-reply-did-it-book-the-seat)

**Reuse.** Editorial text, non-software template and designated illustration: [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Attribute Jacques-Louis Kreiss / Agentic Innovation Studio / The Rebel Marketer and indicate changes. Python and tests: [AGPL-3.0-only](https://github.com/jlkreiss/trm-agentic-innovation-studio-public/blob/main/LICENSE-AGPL-3.0.txt).
