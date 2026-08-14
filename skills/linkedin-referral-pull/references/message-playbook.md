# LinkedIn message playbook

Use the contact's current conversation state, not one universal template. Preserve the candidate's natural voice and favor short, specific language.

## Voice evidence and calibration

Read the workspace's style learnings, copy history, and successful examples before using any pattern below. The authority order is: verified sent copy with a useful outcome, other verified sent copy, candidate-edited draft, successful historical example, assistant draft, then generic template. A candidate's edits should change the next draft; do not repeatedly regenerate the wording they removed.

For each message, retain these versions when they exist:

- `assistant_draft` — the proposed starting point;
- `user_edited_draft` — the candidate's revised version before sending;
- `final_sent_copy` — the exact sent text, only after live verification or explicit candidate confirmation.

Record the response or outcome separately. Diff the versions and turn repeated changes into a concise `style_learnings` rule. Keep all examples and personal voice data in the candidate workspace, never in the plugin.

## Default midpoint style

Aim between unstructured casual copy and polished corporate copy: natural enough to sound typed by a person, structured enough that the relevance and ask are obvious.

- Prefer two short sentences and roughly 140–230 characters when the current visible LinkedIn limit allows it.
- Use contractions and plain language: "I applied," "I came across," "was curious what you think," "would love your candid take," and "if you're open to connecting."
- Give one credible reason for reaching out, then name the role or area and ask for perspective.
- Vary sentence shape across a batch. Do not make every note start with "Fellow..." or read like a mail-merge.
- Keep résumé detail to one relevant credibility clause. Avoid a miniature biography.
- Do not force a tribe claim. Shared identity language should be both true and symmetric.

## General copy rules

- Lead with one real shared anchor or one concise credibility/relevance anchor.
- Ask for perspective before asking for help.
- Avoid generic praise, résumé summaries, and lists of commonalities.
- Do not imply the contact is on the hiring team unless verified.
- A connection note must fit LinkedIn's current visible character limit; use the profile preference, commonly 300 characters, as the stricter cap.
- Keep links and attachments out of the opener unless the context requires them.

## Connection request

When there is a narrow, symmetric shared anchor:

> Hey [Name]! We both [specific verified overlap]. I applied for [role] and would love your candid take on [company/team] if you're open to connecting.

When the overlap is relevant but not truly shared:

> Hey [Name]! I'm a [one relevant candidate context]. I applied for [role] and was curious what you think about building product at [Company]—open to connecting?

Use "fellow [group]" only when the contact clearly belongs to the same specific group. Same broad function alone usually does not justify it.

## Existing connection or first DM

> Hey [Name] — we [single truthful shared context]. I came across a [role/team] at [Company] and wanted your perspective: how have you liked working there?

## Accepted connection, no conversation yet

> Thanks for connecting, [Name]. I’m looking at [specific role/team] and thought your perspective as a fellow [shared tribe] would be especially useful. How has your experience at [Company] been?

## Positive reply without an offer

First engage with what they said. If the role is live and the exchange is warm:

> That’s really helpful—thank you. I’m planning to apply to [exact role]. Based on what you know of the team, would you feel comfortable referring me, or pointing me to the right person? No worries if not.

## They offer help or a referral

> Thank you so much—I really appreciate it. I’m looking at [exact role title]: [official live URL]. I’ve attached the matching résumé. Do you happen to know anything about the team or where this role sits?

Do not send the role link or résumé until both have been checked. If they ask for specific submission details, answer those exact questions and keep the referral state separate from the final submission confirmation.

## Neutral reply

Answer their question, acknowledge their perspective, and ask one natural follow-up. Do not force a referral ask into an exchange that has not become positive or helpful.

## Decline or cannot help

> Totally understand—thanks for getting back to me, and I appreciate the perspective.

Close the request unless they provide another route.

## One no-response follow-up

After the configured business-day delay and only once:

> Hey [Name] — resurfacing this once in case it got buried. I’d still value your quick take on [Company/team] as a fellow [shared tribe]. No pressure at all.

If there is no reply, mark the contact stale. Do not keep nudging.

## Review checklist

Before presenting a draft, verify:

- the anchor is true, approved, and supported by evidence;
- the person's name, employer, role, and connection state are current;
- the message matches the conversation state;
- no referral is requested in the opener;
- any job link is the exact live official role;
- any promised attachment exists and is the correct version;
- the draft reflects the candidate's latest verified voice learnings;
- the draft is queued for approval, not sent;
- any sent status or `final_sent_copy` is supported by live evidence or explicit candidate confirmation.
