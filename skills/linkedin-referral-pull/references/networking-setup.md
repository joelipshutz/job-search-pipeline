# Networking profile setup

Build a durable map of the candidate's real affiliations before optimizing outreach. The map should be broad enough to discover connections but precise enough to avoid vague or creepy messages.

## 1. Start from existing evidence

Read the candidate profile, resume fact bank, canonical resume, prior outreach files, and any successful conversation examples. Create the configured `referrals/linkedin-networking-profile.json` from the blank asset if it does not exist.

Every signal needs a source, verification state, visibility, and outreach approval. Do not promote an inference to a confirmed fact.

## 2. Ask the candidate for their full connection surface

Use one compact intake round, grouped so the candidate can answer freely. Ask for anything they want available for matching across:

- employers, teams, products, functions, specialties, customers, and industries;
- schools, programs, cohorts, fellowships, accelerators, and certifications;
- military service, branch, occupational specialty, units, installations, deployments, and veteran organizations;
- cities, regions, countries, and communities where they have genuinely lived or worked;
- professional organizations, conferences, alumni groups, volunteer work, creator communities, and recurring events;
- genuine hobbies or identities they are comfortable using in professional outreach;
- meaningful mutual contacts and which names may be mentioned;
- outreach examples that worked or failed, including the reply and outcome;
- assistant drafts the candidate edited, the edited text, and exact sent copy when known;
- preferred voice, message length, follow-up timing, daily contact limit, and topics to avoid.

Do not require sensitive details. Let the candidate mark any signal as public, private context, or never use.

## 3. Review the candidate's own LinkedIn profile

When browser access is available and the user has asked for setup or a LinkedIn pull:

1. Verify the signed-in account is the candidate's account.
2. Open the candidate's profile and inspect the visible About, Experience, Education, licenses and certifications, volunteer work, organizations, location, and relevant public interests.
3. Compare visible facts with the local evidence. Add new facts as `linkedin_verified`; retain conflicts as unresolved notes.
4. Save the exact profile URL and review timestamp.

Do not use hidden DOM data, cookies, local storage, or third-party enrichment. If browser access is unavailable, set LinkedIn status to `pending_review` or `unavailable`; do not pretend the review occurred.

## 4. Normalize signals

Use stable IDs and one record per usable signal. Prefer separate records for an employer, team, function, and domain because each has a different specificity. Include dates and locations when known so overlap can be verified.

Allowed verification states:

- `user_confirmed`
- `linkedin_verified`
- `document_verified`
- `unverified`

Allowed visibility states:

- `public`
- `private_context`
- `never_use`

Only `approved_for_outreach: true` signals may appear in copy.

## 5. Record examples and readiness

Store source references and a short pattern summary for successful examples; keep raw conversations in the user's workspace. Separate assistant drafts, candidate edits, verified sent copy, and outcomes so later runs can learn instead of overwriting history. Summarize repeated edits as candidate-specific style rules—for example, preferred length, directness, opener shape, or words to avoid. Mark setup complete only after the candidate intake and LinkedIn profile review are both complete or the candidate explicitly declines the LinkedIn review. A partially seeded profile remains useful, but report the limitation.
