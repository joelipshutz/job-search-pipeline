# Job Search Pipeline

A reusable Codex workflow for running a job search from first setup through applications and referral outreach.

See [HOW_TO_USE.md](HOW_TO_USE.md) for installation, first-run setup, daily commands, data files, and approval behavior.

## What it does

- Creates a deterministic private JSON candidate profile plus a persisted, machine-readable onboarding status that every check-in can inspect.
- Imports PDF, DOCX, TXT, and Markdown resumes into a structured, provenance-aware evidence workflow.
- Produces matching editable DOCX and PDF resumes from approved facts and verifies that usable outputs exist before setup is called ready.
- Maintains a canonical tracker with live-role evidence, application state, resume/answer versions, employer responses, and referral status.
- Opens a lightweight read-only local dashboard with searchable status, referral, evidence, and next-action views.
- Runs a daily three-part loop: source live roles, prepare applications, and pursue credible referrals.
- Adds a dedicated daily LinkedIn pull that audits replies, finds uncovered referral paths, and drafts state-aware outreach around one honest shared or relevance anchor.
- Learns the candidate's voice from edits, verified sent copy, replies, and outcomes instead of treating generic templates as canonical.
- Requires the exact official application page and active form before calling a role validated.
- Requires explicit approval before submitting an application, requesting a connection, or sending a message.
- Flags application instructions aimed at AI systems or hidden-phrase tests instead of following them.

## Privacy

The plugin uses a strict two-directory model:

- **Public plugin repository:** reusable skills, scripts, schemas, blank templates, tests, and documentation only.
- **Private candidate workspace:** identity, email and phone, resumes, career history, application answers, tracker, job records, contacts, messages, and employer responses.

Create the private workspace outside this repository. The initializer refuses to create a workspace inside the plugin checkout, and `.gitignore` provides a second defensive layer. Before publishing or sharing changes, run:

```bash
python3 scripts/check_public_repo.py
```

See [PRIVACY.md](PRIVACY.md) for the complete boundary and recovery instructions. Each user's real data stays local and is never part of the shareable repository.

## First use

Install the local document dependencies once:

```bash
python3 -m pip install -r requirements.txt
```

For a clean Codex install, clone the repository into `~/plugins/job-search-pipeline`, then ask Codex:

> Add this job-search-pipeline folder to my personal plugin marketplace, install it, and start a new setup task.

Codex will create the local marketplace entry and install the plugin. Candidate data is created in a separate directory that the user chooses.

Then ask:

> Set up my job-search pipeline in this folder.

The setup flow creates `candidate-profile.json` and `onboarding-status.json`, validates required sections and evidence, and creates the tracker and working folders. If the profile is incomplete, every later run automatically returns to the exact missing setup section. It does not transmit or submit anything.

Users can drop PDFs, DOCX files, or text resumes into `resume-sources/` and job descriptions into `job-sources/`. Verified claims and reusable bullet variants live in `data/resume-facts.json`; role-specific facts and tailoring choices live under `jobs/<job-id>/`.

## Workspace layout

```text
candidate-profile.json
onboarding-status.json
job-search-config.json
data/resume-facts.json
resume-sources/
job-sources/
jobs/<job-id>/job.json
jobs/<job-id>/resume-tailoring-plan.json
applications/
resumes/tailored/
referrals/
referrals/linkedin-networking-profile.json
referrals/linkedin-outreach-ledger.json
referrals/linkedin-pulls/
daily/
schemas/
job-search-tracker.csv
```

The plugin includes only blank examples and schemas. Generated candidate workspaces should never be committed to this repository. The local dashboard shows onboarding progress and section-level blockers before the role pipeline.

## Daily use

Ask Codex:

> Run today's job-search pipeline.

The daily loop:

1. Finds and live-validates a small batch of strong roles.
2. Prepares tailored resumes and exact application answers for review.
3. Researches credible referral paths and drafts opinion-first outreach.

For LinkedIn work alone, ask:

> Do a LinkedIn pull.

The pull checks new conversation state when browser access is available, identifies offered referrals, finds contacts for uncovered submitted roles, and queues the exact replies, connection notes, or low-pressure asks for approval. It never sends or reacts automatically.

All external application submissions and outreach remain approval-gated.

## Resume workflow

Import a source resume:

```bash
python3 scripts/ingest_resume.py /path/to/job-search-workspace /path/to/resume.pdf --canonical
```

After extracted claims are reviewed and approved in `data/resume-facts.json`, generate the editable and delivery formats:

```bash
python3 scripts/render_resume.py /path/to/job-search-workspace --name Candidate_Resume
```

The renderer writes a DOCX and matching PDF under `resumes/tailored/`. The setup checker separately reports source-evidence readiness and output readiness.

Whenever the skill starts, it briefly restates the three operating buckets—find, prepare/apply, and referrals—so the user can immediately see what it covers and what will happen next.

## Local dashboard

Every skill run opens the dashboard in the default browser. It merges the canonical cross-role tracker with richer `jobs/*/job.json` records and refreshes from disk every minute. The server is dependency-free, binds only to `127.0.0.1`, and is read-only.

To open it manually:

```bash
python3 scripts/job_search_dashboard.py /path/to/job-search-workspace --open
```

The dashboard reads only local files, binds only to `127.0.0.1`, and does not upload candidate data.
