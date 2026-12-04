# The Agent Has No Reply. Did It Book the Seat?

**Agentic Innovation Studio · Field pattern 05 · v1.0**  
**Technical name:** An Unknown Outcome Protocol for AI Agents

The agent has permission to reserve one seat for a participant in workshop W‑104. It sends the request. Then silence. The booking might not have reached the service. Or the service might already have reserved the seat and lost the reply. Both look the same to the agent. If it retries with a new request, it could reserve another seat. If it says the booking failed, it could send the participant looking for a seat they already have.

**A missing reply is not a failed action.** Make “I cannot establish the outcome yet” a real state in the system, not a sentence the model is expected to remember.

## Why this belongs in an agent’s execution layer

[OpenAI’s Agents SDK](https://openai.github.io/openai-agents-python/human_in_the_loop/) documents pausing for human approval and resuming a run. Approval answers **may we send this request?** It does not answer **did the provider commit the effect?** [Temporal's MCP integration documentation](https://docs.temporal.io/develop/python/integrations/mcp) describes how a tool call may have completed before the worker loses the response, so it may execute more than once under retries. [Amazon’s Builders’ Library](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-apis/) explains using a caller’s stable identifier and detecting a different intent sent with the same identifier. Those are established building blocks. What this studio pattern adds is a concrete contract for the agent’s behavior and language when the evidence does not support a verdict.

This is not a new distributed-systems algorithm. It is a reproducible pattern for applying those ideas to agents, including the cases where ordinary recovery would confidently do the wrong thing.

## The protocol

| What the execution layer knows | What it may do | What the agent may say |
|---|---|---|
| No local claim exists, and this exact action is authorized | Commit the claim before issuing the first request | “I’m requesting the reservation.” |
| A durable claim exists, no matching committed proof | Read provider status or hand off. **Do not send the action again.** | “I can’t yet confirm whether the seat was reserved. I won’t send another request while I check.” |
| A trusted provider confirms the exact action and payload | Store its reference; replay the confirmation, not the effect | “The seat is reserved. Reference: …” |
| Same action ID, changed payload | Reject. Treat a genuinely new request as a new, separately authorized intent | “This request differs from the one already recorded.” |
| An already confirmed action receives conflicting evidence | Preserve the first receipt and flag the conflict for a person | “I found conflicting records; don’t treat this as permission to try again.” |

Do not treat a generic HTTP success code, an acceptance for processing, a screenshot, a model-generated reference, or an unrelated receipt as evidence of a committed effect. Do not treat a timeout, a missing record or an expired lookup as proof that nothing happened. A provider may expose a documented, stable negative terminal state; this sample deliberately implements **no** negative terminal classification.

### What happens when it crashes?

The agent’s claim and the simulated provider’s booking live in two different databases. There is no shared transaction to make the gap disappear.

| Injected failure | Provider count | Next execute | Read-only verification |
|---|---:|---|---|
| No failure | 1 | Replays the confirmed receipt | Confirmed |
| Reply lost after provider commit | 1 | UNKNOWN; no second call | Confirms the original receipt |
| Process terminated after provider commit | 1 | UNKNOWN after restart | Confirms the original receipt |
| Process terminated after local claim, before sending | 0 | UNKNOWN after restart | Still UNKNOWN |
| Eight callers present the same action ID | 1 | Only one call reaches the provider adapter | Confirms the single receipt |

The last-zero case is intentional. The demo accepts an unresolved action to avoid an unsafe replay. It does **not** guarantee eventual execution or exactly-once delivery. Conversely, creating a fresh action ID to “get unstuck” bypasses the identity guard. A test proves this boundary by creating two local bookings with two IDs.

## Transfer card: copy this into an agent design review

> **Action and business identity:**  
> **Authorizing decision and approved immutable payload:**  
> **Stable execution ID (minted by application, never by the model):**  
> **Provider account, endpoint, deduplication contract and retention window:**  
> **Evidence that proves commitment, and how it is authenticated:**  
> **Evidence that could prove final nonexecution, if any:**  
> **Read-only verification window, escalation owner and next deadline:**  
> **Sentence to display while the outcome is unknown:**  
> **Actions prohibited during uncertainty (including fresh IDs, alternate connectors, or compensation without evidence):**  
> **Evidence retention, access, retention expiry and privacy owner:**

**Filled example.** Reserve one seat in W‑104 for a fictional participant. The prior permission is assumed and the workflow assigns *W104-01*. The adapter binds the operation, workshop, participant and provider scope to the ID. The local provider’s persisted booking record confirms that exact intent. A missing record proves nothing. Verification is read-only; with no positive result, an operator checks the provider and contacts the workshop organiser if needed. No second booking or automatic cancellation.

## Run and adapt it

**Python 3.10+**, standard library only. No credentials, network, or real bookings. In the per-fiche ZIP, the source is `unknown_outcome.py`; the regressions are in `test_unknown_outcome.py`. The README has commands and expected results; `example-output.jsonl` contains traces produced by the demonstration. [Download the standalone ZIP v1.0](https://8a7ee474-fbbd-47c5-98e1-612cc2700a8f.usrfiles.com/archives/ff6583_d021c7060e4d48b190864fb5cb2685a4.zip) · [Python source](../examples/unknown-outcome/v1/unknown_outcome.py) · [Tests](../examples/unknown-outcome/v1/test_unknown_outcome.py).

The first request wins a durable local claim, then invokes the adapter. [SQLite’s transaction documentation](https://www.sqlite.org/lang_transaction.html) explains the serialized write transaction used by this sample. Before integrating a real provider:

1. Keep the underlying write tool unavailable to the model. Give it a typed operation that traverses approval and this execution layer. Store the stable ID with the business workflow and use it across alternate routes and restarts.
2. Treat the provider as a separate trust domain. Authenticate and scope lookups and callbacks to the correct account and environment. Bind a real provider’s reference to the approved intent in the adapter. The demo trusts its local provider and does not implement authentication, authorization, cryptographic proof, or tenant isolation.
3. Disable hidden retries or prove they obey the provider’s idempotency scope, payload rules and retention window. Do not assume a local SQL lock makes an HTTP effect atomic. A production worker may instead use a persistent outbox and a documented downstream idempotency contract; an outbox alone does not eliminate duplicate delivery.
4. Define an escalation window and surface uncertainty to the user. Track unresolved outcomes by age, reconciliations, same-key conflicts, and mismatched receipts. If you cannot identify a stable action or obtain trustworthy evidence, keep human control over any repeat action.

**Where it sits in the collection.** Permission Card authorizes the requested action. This protocol establishes whether it took effect. The Decision Receipt can explain the conclusion; the Human Handoff Brief carries unresolved cases and the evidence; the Recovery Card is for a confirmed effect that actually requires repair.

**Licenses:** This article, its non-software template and designated original illustration: CC BY-SA 4.0. Source code and tests: AGPL-3.0-only. Attribution: The Rebel Marketer / Agentic Innovation Studio.

[Read the illustrated article on The Rebel Marketer](https://therebelmarketer00.wixsite.com/the-rebel-marketer/post/the-agent-has-no-reply-did-it-book-the-seat).
