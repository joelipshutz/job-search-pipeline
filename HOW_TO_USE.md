# How to use Job Search Pipeline

Job Search Pipeline turns a job hunt into three repeatable buckets:

1. **Find** current roles and verify each one on the exact employer or ATS page.
2. **Prepare and apply** with evidence-backed resume tailoring and a complete review of application questions.
3. **Referrals** through credible relationships and approval-gated outreach.

The skill summarizes these three buckets every time it starts.

It also opens a lightweight local dashboard showing application status, referral state, evidence, and next actions. The dashboard is read-only and reflects source-file changes after refresh without creating a second tracker.

## Install or open the plugin

Clone or download the public repository into a local plugin folder, then add it through Codex's plugin interface. The repository contains workflow logic and blank templates only; keep the generated candidate workspace elsewhere.

Use two separate directories. For example:

```text
~/plugins/job-search-pipeline/    # public/shareable plugin code
~/Documents/My Job Search/       # private candidate workspace
```

The initializer will stop if the requested workspace is inside the plugin repository. Review [PRIVACY.md](PRIVACY.md) before publishing a fork or sharing a repository link.

## First-time setup

Ask:

> Set up my job-search pipeline in this folder.

The initializer creates a private workspace with:

- a deterministic `candidate-profile.json`;
- a persisted `onboarding-status.json` with progress and section blockers;
- a structured resume fact bank;
- folders for raw resume and job-description sources;
- one JSON record per job and tailoring plan;
- an application tracker, review records, referrals, tailored resumes, and daily summaries;
- a structured LinkedIn networking profile, outreach ledger, and dated pull reports;
- local JSON Schemas for the core data files.

The profile checker runs at the beginning of every workflow. If a required section is missing, the skill returns to setup and asks only for the missing information. Optional or sensitive values may be recorded with `ask`, `decline`, or `leave_blank` handling instead of being disclosed.

## Add resume and career information

Put untouched PDF, DOCX, TXT, or Markdown resumes in `resume-sources/`, or import one directly:

```bash
python3 scripts/ingest_resume.py /path/to/job-search-workspace /path/to/resume.pdf --canonical
```

The importer copies the source, records a SHA-256 fingerprint, extracts text locally, and registers its provenance. A candidate without a resume can provide a manual career history instead.

Verified employers, titles, dates, accomplishments, metrics, and reusable bullet variants live in `data/resume-facts.json`. Each fact has source references, verification state, and an `approved_for_use` flag. Historical or uncertain claims remain unavailable for tailoring until the candidate confirms them.

After confirmation, generate both formats:

```bash
python3 scripts/render_resume.py /path/to/job-search-workspace --name Candidate_Resume
```

The renderer creates a matching editable DOCX and PDF under `resumes/tailored/`. Visually inspect every page before using it. Setup is not fully ready until source evidence and usable outputs are both present.

## Add job information

The skill can find jobs, or the user can place job descriptions, PDFs, screenshots, and notes in `job-sources/`. Each role receives a stable folder:

```text
jobs/<job-id>/job.json
jobs/<job-id>/resume-tailoring-plan.json
```

Search results are discovery evidence only. A role becomes validated only after the live exact employer page shows the role and an active application surface.

## Run the daily workflow

Ask:

> Run today's job-search pipeline.

Or ask for one bucket:

> Find five strong remote roles and live-validate them.

> Prepare the top two applications, but do not submit.

> Research referral paths for my submitted roles and draft the messages.

> Do a LinkedIn pull.

The tracker is updated throughout the run, including employer responses and referral status.

## Build the networking profile

The referral setup asks for the candidate's complete, usable connection surface: employers, teams, products, schools, military service, locations, professional communities, meaningful mutuals, approved interests, message preferences, and outreach examples. When browser access is available, it also reviews the candidate's own visible LinkedIn profile and records only verifiable, permitted signals.

Each new message uses one primary shared or relevance anchor. Narrow overlap is preferred to broad similarity, shared-identity language is used only when it is genuinely symmetric, and a referral is never requested in the opener. The skill preserves assistant drafts, candidate edits, verified sent copy, replies, and outcomes; the candidate's real copy then outranks generic templates on later runs. The daily pull distinguishes neutral replies, positive replies, offers to help, referral offers, completed referrals, declines, and stale threads so the next message matches what actually happened.

## Open the dashboard manually

The dashboard normally opens automatically whenever the skill runs. To launch or reopen it yourself:

```bash
python3 scripts/job_search_dashboard.py /path/to/job-search-workspace --open
```

It reads the persisted onboarding status, tracker configured by `job-search-config.json`, and matching structured records from `jobs/*/job.json`. It binds only to the local machine (`127.0.0.1`), has no third-party runtime dependencies, and does not write to the workspace.

## Review and approvals

The default workflow requires explicit approval before:

- submitting an application;
- sending a LinkedIn connection request or message;
- sending recruiter, employee, or referral outreach.

The skill prepares substantive answers offline and shows the full package before entering them externally. If a job page includes an instruction aimed at AI systems, a hidden phrase, or an AI-detection test, the skill quotes it, flags its location, and stops on that field.

## Extend the data model

Core JSON objects include `custom_fields`. Add candidate-specific or organization-specific data there without changing or deleting the stable core keys. Append new links, standing answers, affiliations, sources, resume facts, application questions, or job records as the search evolves.

## Check setup manually

Run:

```bash
python3 scripts/check_candidate_profile.py /path/to/job-search-workspace
```

The command prints JSON and refreshes `onboarding-status.json`. `complete: true` means the required setup, verified resume evidence, and usable resume outputs are ready. `setup_required: true` lists exactly what still needs to be captured.
