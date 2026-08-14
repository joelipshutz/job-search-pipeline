---
name: linkedin-referral-pull
description: "Run a daily LinkedIn referral workflow: build or refresh the candidate's networking profile, inspect LinkedIn messages and connection state, rank contacts by one verified shared tribe, draft state-aware connection and referral messages, and update referral tracking. Use when the user says LinkedIn pull, asks to check LinkedIn messages, find referrals, draft LinkedIn outreach, or improve connection and referral copy."
---

# LinkedIn Referral Pull

Turn LinkedIn outreach into a small, daily, state-aware referral pipeline. The objective is not maximum volume. It is to find one genuine reason the candidate and contact recognize each other as part of the same narrow group, then open with a credible request for perspective.

Keep all personal profile data, contacts, conversations, and drafts in the user's job-search workspace. Never add them to this plugin.

## Start every run

1. Identify the job-search workspace and run the base profile checker:

   ```bash
   python3 <plugin-root>/scripts/check_candidate_profile.py <workspace-path>
   ```

2. Read `candidate-profile.json`, the configured LinkedIn networking profile, outreach ledger, tracker, submitted-role records, and recent referral files.
3. State whether the networking profile is ready, partially seeded, or needs setup.
4. State which work will happen: inbox audit, reply drafting, referral discovery, or networking setup.

If the networking profile is missing or incomplete, read `references/networking-setup.md` completely and build as much of it as the available evidence supports. A pending LinkedIn self-profile review blocks only claims that depend on that review; it does not block safe work based on already verified sources.

## Read the right references

- For choosing shared context and ranking contacts, read `references/tribe-matching.md` completely.
- For any message drafting, read `references/message-playbook.md` completely.
- For a daily or inbox pull, read `references/daily-pull.md` completely.

## Voice-learning rule

Treat the candidate's actual language as evidence. Before drafting, read any `style_learnings` and `copy_history` in the outreach ledger plus the successful examples in the networking profile. Use this authority order:

1. verified final sent copy with a useful outcome;
2. verified final sent copy;
3. candidate-edited drafts;
4. successful historical examples;
5. assistant drafts;
6. generic patterns in this plugin.

Candidate edits are decisions, not cosmetic noise. Compare each candidate-edited or verified-sent version with the assistant draft and persist the durable difference locally: length, directness, opener, anchor phrasing, ask, punctuation, and words the candidate removed or added. Never store candidate-specific copy or personal voice data in the plugin itself.

Do not label text `final_sent_copy`, change a contact to `connection_requested`, or set `last_outbound_at` unless the live interface verifies the action or the candidate confirms the exact contact and copy. A statement such as "I sent most" is enough to learn the general style preference, but not enough to guess which messages were sent.

## One-anchor rule

Every opener must land on one primary reason for the outreach. Use at most one supporting clue. Prefer the smallest truthful shared set: same team beats same employer; same military specialty beats military generally; same school beats working in tech. Use explicit shared-language such as "fellow" or "we both" only when the relationship is genuinely symmetric and specific. If no meaningful shared tribe exists, use concise candidate credibility plus specific role or domain relevance. Never invent a connection or stack a list of weak similarities.

The opener should prove the shared context briefly, then ask for perspective about the company, team, or work. Do not ask for a referral in the first message.

## Conversation state machine

Track each contact in one state:

- `candidate_found`
- `connection_note_drafted`
- `connection_requested`
- `connected_no_reply`
- `replied_neutral`
- `replied_positive_no_offer`
- `help_offered`
- `referral_asked`
- `referral_offered`
- `referral_submitted`
- `declined`
- `no_credible_path`
- `stale`

Use the visible conversation to determine the state; do not infer a referral from friendliness. `Outreach sent` and `Referral offered` are not the same as `Referred`.

## Approval and privacy rules

1. Never click Connect, Follow, Like, Celebrate, Send, or Submit without explicit approval for that action or a clearly identified batch.
2. Read-only inspection is allowed when the user asks for a pull and browser access is available. Verify the signed-in LinkedIn identity before drawing conclusions.
3. Do not inspect cookies, local storage, private browser data, or hidden page internals.
4. Do not infer protected or sensitive traits. Never use health, religion, politics, family status, race, ethnicity, sexual orientation, disability, or other intimate facts as outreach affinity unless the user explicitly supplied and approved the exact signal for this use.
5. A signal marked `private_context` may help rank contacts but must not appear in copy without explicit approval. A signal marked `never_use` may not be used for selection or copy.
6. Revalidate every role before including its link in a referral message. Confirm the correct tailored resume before attaching it.

## Output contract

End every pull with a concise review queue:

- new or changed inbox threads and the detected state;
- referral opportunities that need a response;
- submitted roles still lacking credible coverage;
- new contacts ranked by their single strongest shared anchor;
- exact draft messages or reactions ready for approval;
- tracker and ledger changes made;
- the exact external actions awaiting approval.

If live browser access is unavailable, say which inbox or profile checks remain blocked, complete all safe offline research and drafting, and do not imply that LinkedIn was checked.
