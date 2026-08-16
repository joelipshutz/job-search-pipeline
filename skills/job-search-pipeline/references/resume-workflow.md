# Resume ingestion and output

Use this workflow during first-run setup and whenever the candidate changes their canonical resume.

## 1. Register and extract the source

Resolve the Codex bundled Python runtime and run:

```bash
<bundled-python> <plugin-root>/scripts/ingest_resume.py <workspace-path> <resume-path> --canonical
```

For a matching editable DOCX, run the command again with `--editable`. The script copies the source into the private workspace, hashes it, registers it in the candidate profile and fact bank, and writes extracted text under `data/resume-extracted/`. It supports PDF, DOCX, TXT, and Markdown. If a PDF is image-only or extraction returns no text, use the PDF skill's visual/OCR path and record that intervention honestly.

## 2. Structure evidence

Read the extracted text completely. Populate `data/resume-facts.json` with stable source, position, bullet, education, and skill records. Every material fact needs a `source_ref` with a useful locator. Start uncertain claims as `needs_confirmation` and `approved_for_use: false`.

Show the candidate a compact confirmation review covering employers, titles, dates, education, metrics, and claims that would materially change positioning. After confirmation, mark only supported items `verified` and `approved_for_use: true`. Do not infer missing metrics or silently correct ambiguous dates.

## 3. Generate both formats

If the candidate supplied an approved editable template, preserve that visual system. Otherwise use the plugin's compact black-and-white resume renderer:

```bash
<bundled-python> <plugin-root>/scripts/render_resume.py <workspace-path> --name canonical-resume
```

For a role-specific resume, pass the exact tailoring plan:

```bash
<bundled-python> <plugin-root>/scripts/render_resume.py <workspace-path> --plan <workspace-path>/jobs/<job-id>/resume-tailoring-plan.json --name <job-id>
```

The renderer uses only verified, approved positions and bullets, writes DOCX and PDF outputs, records paths and page count, and fails if the configured maximum page count is exceeded.

## 4. Render and inspect

Use the bundled document skill to render the final DOCX to page PNGs with PDF emission. Inspect every page at full size. Verify no clipping, overlaps, missing glyphs, broken bullets, awkward wrapping, or accidental extra pages. Reopen the final PDF with the PDF skill and verify that it is non-empty, readable, and has the recorded page count.

Do not mark `resume_outputs` ready until both final files exist and visual QA passes. Keep render intermediates outside the candidate deliverable folders.

## 5. Refresh readiness

Run `check_candidate_profile.py` again. It updates `onboarding-status.json`; the dashboard will show Resume facts and Resume files independently so the candidate can see the exact remaining work.
