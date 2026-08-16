# Privacy boundary

Job Search Pipeline is designed as two separate directories with different sharing rules.

## Public: the plugin repository

Safe to publish:

- workflow skills and references;
- scripts that contain no candidate data;
- JSON schemas;
- blank templates and synthetic examples;
- tests and documentation.

The public repository may identify its author in the license and plugin metadata. It must not contain a real candidate profile or job-search activity.

## Private: the candidate workspace

Never publish or copy into the plugin repository:

- names used for applications, personal email addresses, phone numbers, locations, or demographic answers;
- resumes, career histories, metrics, source documents, and tailored resume files;
- job trackers, application answers, confirmations, employer responses, compensation answers, or interview records;
- LinkedIn contacts, referral research, message drafts, sent messages, or conversation history;
- local tokens, cookies, credentials, `.env` files, or identity-verification artifacts.

Create this workspace somewhere outside the plugin checkout, such as `~/Documents/My Job Search/`. The setup script enforces that separation.

## Before sharing

From the plugin repository, run:

```bash
python3 scripts/check_public_repo.py
```

Then review the complete tracked history, not only the current working tree. A `.gitignore` rule does not remove data that was already committed.

If private data was ever committed, stop sharing the repository. Remove the data from the full Git history, rotate any exposed credentials, and only then publish a clean repository.
