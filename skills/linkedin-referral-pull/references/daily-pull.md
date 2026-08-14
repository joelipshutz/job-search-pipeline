# Daily LinkedIn pull

Run at most once per local calendar day unless the user explicitly asks to refresh or force another pull.

## 1. Establish state

1. Read the last pull timestamp from the outreach ledger.
2. Read ledger `style_learnings`, contact `copy_history`, and successful networking examples before drafting.
3. Read submitted roles and identify those without `Referred`, `Referral offered`, or another credible active path.
4. Open LinkedIn only when the user requested the pull and browser access is available.
5. Verify the signed-in profile before inspecting messages or connection state.

If browser access or authentication is unavailable, record the limitation and continue with offline role and contact work. Do not say that messages were checked.

## 2. Audit the inbox

Inspect every unread thread, every thread updated since the last successful pull, and newly accepted connections awaiting a first message. For each:

1. capture only the facts needed for the workflow;
2. classify the state;
3. identify any explicit offer, question, decline, referral confirmation, or routing suggestion;
4. draft the next response from the message playbook;
5. queue any proposed reaction separately from the written response.

Never automatically react, like, connect, or send. A friendly reply is not a referral offer.

## 3. Advance referral opportunities

- `help_offered` or `referral_offered`: prepare a warm reply with the exact live role, correct résumé, and one team question.
- `replied_positive_no_offer`: draft a low-pressure referral or routing ask after acknowledging the substance of the reply.
- `replied_neutral`: answer naturally without asking for a referral.
- `declined`: thank them and close the loop.
- `connected_no_reply`: allow one follow-up after the configured delay, then mark stale.

Revalidate the role before including it in any message. A referral becomes `referral_submitted` only with explicit evidence that the contact completed it.

## 4. Fill coverage gaps

For each submitted role without coverage:

1. find credible current employees or routing contacts;
2. verify their current role and connection degree from visible, current evidence;
3. score possible shared anchors using the tribe-matching reference;
4. choose one primary and normally one backup;
5. draft the right opener for the current connection state;
6. respect the configured daily new-contact limit.

If no credible contact or anchor exists, record `no_credible_path` and move on.

## 5. Persist the pull

Update the outreach ledger, role referral fields, and canonical tracker. Write a dated summary under the configured LinkedIn pull directory containing:

- messages reviewed and state changes;
- drafts and optional reactions awaiting approval;
- new contact candidates with the selected anchor and evidence;
- roles still lacking coverage;
- exact approvals needed;
- checks blocked by missing browser access or authentication.

Set `last_pull_at` only after a live inbox audit succeeds. An offline-only pass may have its own dated summary but must not masquerade as a successful inbox pull.

After the candidate edits or sends a message, reconcile the ledger before the next drafting batch:

1. preserve the assistant draft;
2. capture the candidate-edited text when supplied;
3. capture exact final sent text only when the interface verifies it or the candidate confirms it;
4. record the reply and outcome without treating friendliness as a referral;
5. compare versions and update durable style learnings;
6. let verified sent copy and outcomes outweigh generic templates on the next run.

Never guess an exact sent set from phrases such as "most of those." Keep uncertain contacts in their last verified state and record the general style feedback separately.
