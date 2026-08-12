# Tracker schema and state model

The tracker is the canonical pipeline, not a retrospective summary. Update it during every sourcing, application, response, or referral action.

The tracker is the canonical cross-role view; `jobs/<job-id>/job.json` is the detailed machine-readable record for one role. Keep shared fields synchronized and store the job ID in `notes` or a custom tracker column if the existing tracker supports it.

## Required columns

- `company`
- `role`
- `official_url`
- `source`
- `location`
- `work_mode`
- `compensation`
- `fit_score`
- `discovered_at`
- `last_validated_at`
- `validation_evidence`
- `application_status`
- `resume_version`
- `answers_file`
- `applied_at`
- `submission_confirmation`
- `employer_response`
- `referral_status`
- `referral_contacts`
- `referral_last_action_at`
- `referral_result`
- `next_action`
- `notes`

The referral fields are mandatory even when their value is `Not started` or `Not applicable`.

## Application statuses

Use one of:

- `Found — unverified`
- `Validated`
- `Materials drafting`
- `Waiting for candidate`
- `Ready for review`
- `Ready to submit`
- `Submitted`
- `Recruiter screen`
- `Interviewing`
- `Rejected`
- `Closed`
- `Offer`
- `Withdrawn`
- `Hold`

Do not label a role `Validated` from a search result or cached job description.

## Referral statuses

Use one of:

- `Not started`
- `Research queued`
- `Contacts found`
- `Drafted — unsent`
- `Connection requested`
- `Outreach sent`
- `Replied`
- `Referral offered`
- `Referred`
- `Declined`
- `No credible path`
- `Not applicable`

Record contact names and connection logic separately from status. If more than one contact exists, keep the highest-priority contact first and preserve each outcome in the role's application record.

## Validation evidence

Record a short, auditable statement, for example:

- `Exact Greenhouse page displayed role and active Apply form; checked 2026-08-12 09:15 PT.`
- `Employer board lists role, but exact form could not be opened; unverified.`
- `Exact URL redirected to board with error=true and “job no longer open”; closed.`

## Submission evidence

Prefer, in order:

1. employer success page;
2. employer receipt email;
3. candidate's explicit confirmation;
4. application-history UI.

Record what was actually observed. Never convert a filled form into `Submitted` without submission evidence.

## Referral reporting rule

When any referral connection request or message is sent, update the tracker in the same work session with:

- `referral_status`;
- contact name and connection degree;
- exact action date;
- a link or local path to the approved message;
- whether a referral was merely requested, offered, or actually submitted.

These states are distinct. `Outreach sent` is not `Referred`.
