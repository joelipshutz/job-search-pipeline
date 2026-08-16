# Resume sources

Drop untouched candidate-provided resume sources here: PDF, DOCX, TXT, or Markdown. Do not commit candidate files to the public plugin repository.

Use `scripts/ingest_resume.py` to copy, fingerprint, and extract each supplied source. Register it in `candidate-profile.json` and `data/resume-facts.json` with a stable ID, source type, path, and provenance. A manually supplied career history may be recorded as a `manual` source.

Extracted text is an intake aid, not a verified fact. Confirm material titles, dates, claims, and metrics before marking them `verified` and `approved_for_use`. Once the evidence bank is ready, use `scripts/render_resume.py` to create matching DOCX and PDF outputs and visually inspect every page.
