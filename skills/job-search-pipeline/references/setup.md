# First-run setup

Use setup to create a reliable local source of truth before application execution.

## 1. Initialize the workspace

Prefer:

```bash
python3 <plugin-root>/scripts/init_job_search_workspace.py <workspace-path>
```

This creates:

- `candidate-profile.json`
- `onboarding-status.json`
- `job-search-config.json`
- `data/resume-facts.json`
- `resume-sources/`
- `job-sources/`
- `jobs/`
- `job-search-tracker.csv`
- `applications/`
- `resumes/tailored/`
- `referrals/`
- `referrals/linkedin-networking-profile.json`
- `referrals/linkedin-outreach-ledger.json`
- `referrals/linkedin-pulls/`
- `daily/`

Do not overwrite an existing file unless the user explicitly asks.

Run the deterministic setup check:

```bash
python3 <plugin-root>/scripts/check_candidate_profile.py <workspace-path>
```

The checker validates the profile, fact bank, and networking profile against their schemas and atomically persists `onboarding-status.json`. Use its `missing` list to ask only for incomplete required sections. Keep setup status `incomplete` until all required sections are reviewed. Then set `setup.status` to `complete`, add every required section to `completed_sections`, set `completed_at`, and rerun the checker. Exit code `2` means setup is incomplete; exit code `1` means one or more JSON files are invalid.

## 2. Candidate identity and links

Confirm and record under `identity` and `links`:

- legal name and preferred name;
- canonical application email and phone;
- current city, state/province, and country;
- LinkedIn, portfolio, GitHub, personal site, and other approved links;
- ordinary pronouns only if the candidate wants them used;
- the exact email addresses or older data that must never be used.

## 3. Resume evidence

Read `resume-workflow.md` completely before handling a resume. Put untouched candidate-supplied PDFs, DOCX files, TXT files, and Markdown resumes in `resume-sources/`, then run the resume ingester so the source is copied, hashed, and extracted reproducibly. Identify:

- canonical current resume PDF;
- matching editable source;
- historical resumes allowed as factual sources;
- portfolio or work samples;
- a fact bank at `data/resume-facts.json` containing corroborated titles, dates, accomplishments, metrics, domains, tools, bullet variants, and source references.

Give every source a stable `source_id`. Give every position and bullet a stable ID. Mark unsupported or placeholder claims `do_not_use`; mark material historical-only claims `needs_confirmation` and `approved_for_use: false`. Ask before promoting them to verified. Never modify the raw source file to make the JSON appear supported.

After the candidate confirms the structured facts, render the canonical resume in both editable DOCX and matching PDF form. Visually inspect every rendered page before declaring resume setup ready. The onboarding checker treats usable source evidence and usable resume outputs as separate requirements.

## 4. Standing application answers

Ask for and record only what the candidate chooses to provide as separate `standing_answers` records:

- work authorization by country;
- current or future sponsorship needs;
- relocation, travel, hybrid/on-site, and onboarding preferences;
- compensation expectations or minimums;
- education details and GPA if they want it stored;
- demographic survey defaults;
- disability and accommodation preferences;
- protected-veteran status;
- consent preferences for recruiting messages, identity verification, talent communities, and data retention;
- references and background-check constraints;
- any answer that should always be declined or left blank.

Do not collapse materially different questions into one standing answer. Store question patterns, exact answer, jurisdiction/scope, source, confirmation date, and handling. A candidate may explicitly choose `ask`, `decline`, `leave_blank`, or `auto_use` instead of disclosing a value.

## 5. Target-role strategy

Confirm:

- target titles and seniority;
- preferred product domains and company stages;
- strengths to foreground;
- undesirable positioning;
- preferred locations and work modes;
- compensation floor and stretch range;
- industries, companies, contract types, or travel requirements to exclude;
- target daily or weekly application volume.

Create an explicit scoring rubric in `job_search.scoring_weights`. A suggested default is:

- role/domain match — 25%;
- demonstrated candidate strengths — 25%;
- seniority and scope — 15%;
- location/work mode — 15%;
- compensation — 10%;
- company/product interest — 10%.

Adapt the weights to the user.

## 6. Approval policy

Record explicit rules under `approval_policy` for:

- whether browser/computer use may fill applications;
- whether forms may be filled before review;
- who must approve substantive answers;
- who must approve final submission;
- who must approve LinkedIn connections, messages, email, and referral outreach;
- handling of sensitive fields;
- handling of AI-directed or hidden instructions in application text.

Default to no external submission or communication without explicit approval.

## 7. Referral graph and successful model

Read the `linkedin-referral-pull` skill's `references/networking-setup.md` completely. Create the configured LinkedIn networking profile and outreach ledger.

Ask the candidate, in one compact intake, to share the connection surface they want available for matching: employers, teams, products, functions, schools, fellowships, military service, locations, professional groups, volunteer work, communities, approved hobbies or identities, meaningful mutuals, successful and failed outreach examples, voice preferences, and forbidden topics. Let them mark signals public, private context, or never use.

When browser access is available, verify the signed-in identity and review the candidate's own visible LinkedIn profile for About, Experience, Education, certifications, volunteer work, organizations, location, and relevant public interests. Reconcile those facts with local evidence. Never inspect hidden browser data or infer sensitive traits. If access is unavailable or the candidate declines, record that honestly.

Also capture genuine affiliation signals under `referrals.affiliations` for compatibility with the base profile. New work should use the structured networking profile as the detailed source of truth.

Ask the candidate for one or more outreach threads that worked. Record the successful structure, tone, specificity, ask, reply, and outcome. Store raw messages and outcomes locally; do not bundle personal conversations into the plugin.

## 8. Setup review

Show a concise setup summary with:

- confirmed facts;
- unknown or sensitive items still requiring input;
- target-role rubric;
- approval gates;
- networking-profile readiness and any pending LinkedIn self-profile review;
- resume-evidence readiness and DOCX/PDF output readiness as separate lines;
- persisted onboarding progress from `onboarding-status.json`;
- tracker location;
- the proposed daily operating volume.

Preserve user-defined additions under `custom_fields` at the nearest relevant level. New answer records, affiliations, links, exclusions, and resume facts may be appended without changing the core schema.

Do not begin external application entry until the candidate confirms the setup is materially correct and the profile checker returns `complete: true`.
