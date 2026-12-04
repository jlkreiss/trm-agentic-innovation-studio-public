# An Action Permission Card for AI Agents

**Agentic Innovation Studio · Field pattern 02 · Editorial revision 2 · Runnable example v1.2**

“Draft an email about releasing the seat. Don’t do anything yet.” The coordinator reads the draft and replies, “Looks good.” If the agent treats that as permission to release and send, someone else may take the seat and the participant receives a message that cannot be recalled. If the recipient or session changes while approval is pending, even a genuine “send it” may refer to a different action.

**[Download the ZIP · v1.2](https://8a7ee474-fbbd-47c5-98e1-612cc2700a8f.usrfiles.com/archives/ff6583_1b61d42125774d45af3a44d456d83056.zip)**

[Source](https://github.com/jlkreiss/trm-agentic-innovation-studio-public/blob/main/examples/action-permission/v1.2/action_permission.py) · [Tests](https://github.com/jlkreiss/trm-agentic-innovation-studio-public/blob/main/examples/action-permission/v1.2/test_action_permission.py) · [Instructions](https://github.com/jlkreiss/trm-agentic-innovation-studio-public/blob/main/examples/action-permission/v1.2/README.md) · [Illustrated article on The Rebel Marketer](https://therebelmarketer00.wixsite.com/the-rebel-marketer/post/an-action-permission-card-for-ai-agents)

![An envelope and a workshop ticket wait before a violet line, with an empty seat beyond it.](https://static.wixstatic.com/media/ff6583_bde9f557cde846b780c4e23856ea02fd~mv2.png)

## The rule

approval belongs to one exact side effect, not to the conversation. Show the reviewer what will change, record their decision and bind it to what the adapter will receive. Before dispatch, recheck scope, payload and expiry and claim that approval. A successful claim only permits an attempt. A timeout does not retroactively revoke the permission, prove failure, or justify a second attempt. Use the Unknown Outcome Protocol when the effect is uncertain.

## Copy the template

```text
Operation and target:
Exact payload:
Consequence and reversibility:
Explicit exclusions:
Authority and approval ID:
Expiry and single-use claim:
Evidence needed to verify the result:
```

### Worked example · W-104

- RELEASE W-104 for the named session
- No recipient or message in its payload
- Seat becomes available
- No email, refund or movement to another session
- Coordinator approves this release only
- One claim until the exercise expiry
- Check the booking provider. SEND to participant@example.invalid with the approved notice text would be a separate action. Here it remains a draft.

## Run the example

Python 3.10+ · Standard library only

```sh
python3 action_permission.py
python3 -m unittest -v test_action_permission
```

In the demo the release is the only simulated effect; no email is sent. The fourteen tests distinguish expiry at the boundary, a stale approval after changed fields, a fabricated approval record and a simulated timeout after one adapter call. The CLI trace does not inject the timeout; the tests do.

Claims and exact approvals survive restart in the retained SQLite ledger. Distinct approvals cannot relaunch the same canonical action, but a lost ledger or a newly minted action ID is outside this guarantee. It does not authenticate reviewers. In production remove direct write-tool access, store claims durably and verify the external effect independently.

## What v1.2 demonstrates

A durable SQLite claim is committed before the adapter call and belongs to the business action, not the approval token. An uncertain or in-flight operation is blocked even after a new approval.

Fourteen tests, including a child-process exit after the durable claim and reapproval after an uncertain result. The result depends on the intact ledger and application-controlled canonical IDs. The sample does not authenticate reviewers or verify a live provider.

[Previous standalone ZIP v1.1](https://8a7ee474-fbbd-47c5-98e1-612cc2700a8f.usrfiles.com/archives/ff6583_d07d9dabb7b84f94b6328b622343ebc4.zip) · [Previous source v1.1](https://github.com/jlkreiss/trm-agentic-innovation-studio-public/tree/main/examples/action-permission/v1)

## Primary sources

OpenAI Agents SDK on the approval and resume boundary, [Official reference](https://openai.github.io/openai-agents-python/human_in_the_loop/) ; IETF RFC 9396 on structured authorization as a design analogy, [Official reference](https://www.rfc-editor.org/rfc/rfc9396.html#section-2) . The sample implements neither SDK nor OAuth.

## Where this fits in the collection

Permission asks whether we may act. Unknown Outcome asks whether an attempted action happened. Decision Receipt explains the recorded decision. Handoff transfers an unresolved decision. Recovery corrects an established effect.

- [A Decision Receipt for AI Agents](https://therebelmarketer00.wixsite.com/the-rebel-marketer/post/a-decision-receipt-for-ai-agents)
- [A Human Handoff Brief for AI Agents](https://therebelmarketer00.wixsite.com/the-rebel-marketer/post/a-human-handoff-brief-for-ai-agents)
- [A Recovery Card for AI Agents](https://therebelmarketer00.wixsite.com/the-rebel-marketer/post/a-recovery-card-for-ai-agents)
- [The Agent Has No Reply. Did It Book the Seat?](https://therebelmarketer00.wixsite.com/the-rebel-marketer/post/the-agent-has-no-reply-did-it-book-the-seat)

**Reuse.** Editorial text, non-software template and designated illustration: [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Attribute Jacques-Louis Kreiss / Agentic Innovation Studio / The Rebel Marketer and indicate changes. Python and tests: [AGPL-3.0-only](https://github.com/jlkreiss/trm-agentic-innovation-studio-public/blob/main/LICENSE-AGPL-3.0.txt).
