#!/usr/bin/env python3
"""Render verified resume facts to a clean DOCX and matching PDF."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path


def read_json(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return value


def write_json(path: Path, value: dict) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def find_soffice() -> str:
    candidates = [
        shutil.which("soffice"),
        "/Applications/LibreOffice.app/Contents/MacOS/soffice",
        "/usr/bin/soffice",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return candidate
    raise RuntimeError("LibreOffice/soffice is required to create the matching PDF")


def approved(value: dict) -> bool:
    return value.get("verification_status") == "verified" and value.get("approved_for_use") is True


def date_range(position: dict) -> str:
    start = str(position.get("start_date") or "")
    end = str(position.get("end_date") or "Present")
    return " - ".join(part for part in (start, end) if part)


def add_right_tab(paragraph, text: str, width_inches: float = 7.35) -> None:
    from docx.enum.text import WD_TAB_ALIGNMENT
    from docx.shared import Inches
    paragraph.paragraph_format.tab_stops.add_tab_stop(Inches(width_inches), WD_TAB_ALIGNMENT.RIGHT)
    paragraph.add_run("\t" + text)


def set_run(run, *, name="Arial", size=9.5, bold=None, italic=None) -> None:
    from docx.oxml.ns import qn
    from docx.shared import Pt
    run.font.name = name
    run._element.get_or_add_rPr().rFonts.set(qn("w:ascii"), name)
    run._element.get_or_add_rPr().rFonts.set(qn("w:hAnsi"), name)
    run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic


def add_section_heading(document, title: str) -> None:
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Pt
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.space_before = Pt(5)
    paragraph.paragraph_format.space_after = Pt(2)
    run = paragraph.add_run(title.upper())
    set_run(run, size=9.5, bold=True)
    borders = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "000000")
    borders.append(bottom)
    paragraph._p.get_or_add_pPr().append(borders)


def source_link_text(profile: dict) -> str:
    identity = profile.get("identity") or {}
    location = identity.get("location") or {}
    parts = [identity.get("canonical_email"), identity.get("phone")]
    location_text = ", ".join(part for part in (location.get("city"), location.get("region")) if part)
    if location_text:
        parts.append(location_text)
    for link in profile.get("links") or []:
        if link.get("include_on_resume") and link.get("url"):
            parts.append(link["url"])
    return " | ".join(str(part) for part in parts if part)


def render_docx(profile: dict, facts: dict, selected_bullets: list[dict], output_path: Path) -> None:
    try:
        from docx import Document
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.shared import Inches, Pt
    except ImportError as error:
        raise RuntimeError(
            "DOCX generation requires python-docx. Run this script with the Codex bundled Python runtime."
        ) from error

    document = Document()
    section = document.sections[0]
    section.top_margin = Inches(0.5)
    section.bottom_margin = Inches(0.5)
    section.left_margin = Inches(0.55)
    section.right_margin = Inches(0.55)
    section.header_distance = Inches(0.25)
    section.footer_distance = Inches(0.25)
    normal = document.styles["Normal"]
    normal.font.name = "Arial"
    normal.font.size = Pt(9.5)
    normal.paragraph_format.space_after = Pt(0)
    normal.paragraph_format.line_spacing = 1.0
    bullet_style = document.styles["List Bullet"]
    bullet_style.font.name = "Arial"
    bullet_style.font.size = Pt(9.2)
    bullet_style.paragraph_format.left_indent = Inches(0.18)
    bullet_style.paragraph_format.first_line_indent = Inches(-0.14)
    bullet_style.paragraph_format.space_after = Pt(1)
    bullet_style.paragraph_format.line_spacing = 1.0

    identity = profile.get("identity") or {}
    name = identity.get("preferred_name") or identity.get("legal_name")
    if not name:
        raise ValueError("candidate profile needs a preferred or legal name")
    name_paragraph = document.add_paragraph()
    name_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    name_paragraph.paragraph_format.space_after = Pt(1)
    set_run(name_paragraph.add_run(str(name)), size=18, bold=True)
    contact = source_link_text(profile)
    if contact:
        contact_paragraph = document.add_paragraph()
        contact_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        contact_paragraph.paragraph_format.space_after = Pt(4)
        set_run(contact_paragraph.add_run(contact), size=8.5)

    positions = [item for item in facts.get("positions", []) if approved(item)]
    bullets_by_position: dict[str, list[str]] = {str(item.get("position_id")): [] for item in positions}
    for item in selected_bullets:
        position_id = str(item.get("position_id") or "")
        if position_id in bullets_by_position:
            bullets_by_position[position_id].append(str(item["text"]))
    if positions:
        add_section_heading(document, "Experience")
    for position in positions:
        organization = str(position.get("organization") or "")
        location = str(position.get("location") or "")
        paragraph = document.add_paragraph()
        paragraph.paragraph_format.space_after = Pt(0)
        set_run(paragraph.add_run(organization), bold=True)
        if location:
            add_right_tab(paragraph, location)
            for run in paragraph.runs[1:]:
                set_run(run)
        detail = document.add_paragraph()
        detail.paragraph_format.space_after = Pt(1)
        set_run(detail.add_run(str(position.get("title") or "")), italic=True)
        dates = date_range(position)
        if dates:
            add_right_tab(detail, dates)
            for run in detail.runs[1:]:
                set_run(run)
        for bullet in bullets_by_position.get(str(position.get("position_id")), []):
            paragraph = document.add_paragraph(style="List Bullet")
            paragraph.paragraph_format.keep_together = True
            set_run(paragraph.add_run(bullet), size=9.2)

    education = facts.get("education") or []
    if education:
        add_section_heading(document, "Education")
    for item in education:
        institution = str(item.get("institution") or item.get("school") or "")
        degree = str(item.get("degree") or item.get("credential") or "")
        line = document.add_paragraph()
        line.paragraph_format.space_after = Pt(0)
        set_run(line.add_run(institution), bold=True)
        dates = str(item.get("graduation_date") or item.get("end_date") or "")
        if dates:
            add_right_tab(line, dates)
            for run in line.runs[1:]:
                set_run(run)
        if degree:
            detail = document.add_paragraph()
            detail.paragraph_format.space_after = Pt(1)
            set_run(detail.add_run(degree), italic=True)

    skills = facts.get("skills") or []
    if skills:
        add_section_heading(document, "Skills")
        for item in skills:
            category = str(item.get("category") or item.get("label") or "Skills")
            values = item.get("items") or item.get("values") or []
            if isinstance(values, str):
                values = [values]
            paragraph = document.add_paragraph()
            paragraph.paragraph_format.space_after = Pt(1)
            set_run(paragraph.add_run(category + ": "), bold=True)
            set_run(paragraph.add_run(", ".join(str(value) for value in values)))

    core_properties = document.core_properties
    core_properties.title = f"{name} Resume"
    core_properties.author = str(name)
    core_properties.subject = "Professional resume"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    document.save(output_path)


def selected_resume_bullets(facts: dict, plan: dict | None) -> list[dict]:
    available = {item.get("bullet_id"): item for item in facts.get("bullets", []) if approved(item)}
    if plan and plan.get("selected_bullets"):
        selected = []
        for choice in plan["selected_bullets"]:
            bullet = available.get(choice.get("bullet_id"))
            if not bullet:
                raise ValueError(f"selected bullet is not verified and approved: {choice.get('bullet_id')}")
            selected.append({
                "bullet_id": bullet["bullet_id"],
                "position_id": bullet["position_id"],
                "text": choice.get("rendered_text") or bullet["canonical_text"],
            })
        return selected
    return [
        {"bullet_id": item["bullet_id"], "position_id": item["position_id"], "text": item["canonical_text"]}
        for item in available.values()
    ]


def convert_to_pdf(docx_path: Path, pdf_path: Path) -> None:
    soffice = find_soffice()
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="job-search-lo-") as directory:
        profile = Path(directory) / "profile"
        profile.mkdir()
        env = dict(os.environ)
        env["HOME"] = directory
        env["TMPDIR"] = directory
        completed = subprocess.run(
            [
                soffice,
                "--headless",
                f"-env:UserInstallation=file://{profile}",
                "--convert-to",
                "pdf",
                "--outdir",
                str(pdf_path.parent),
                str(docx_path),
            ],
            check=False,
            capture_output=True,
            text=True,
            env=env,
        )
    generated = pdf_path.parent / f"{docx_path.stem}.pdf"
    if completed.returncode != 0 or not generated.is_file() or generated.stat().st_size == 0:
        raise RuntimeError(f"PDF conversion failed: {completed.stderr.strip() or completed.stdout.strip()}")
    if generated != pdf_path:
        generated.replace(pdf_path)


def pdf_page_count(path: Path) -> int:
    try:
        from pypdf import PdfReader
    except ImportError as error:
        raise RuntimeError("PDF verification requires pypdf; use the Codex bundled Python runtime") from error
    return len(PdfReader(str(path)).pages)


def relative(path: Path, workspace: Path) -> str:
    try:
        return str(path.relative_to(workspace))
    except ValueError:
        return str(path)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("--plan", type=Path, default=None, help="Optional resume-tailoring-plan.json")
    parser.add_argument("--name", default="canonical-resume", help="Output filename stem")
    args = parser.parse_args()

    workspace = args.workspace.expanduser().resolve()
    config = read_json(workspace / "job-search-config.json")
    profile_path = workspace / str(config.get("candidate_profile_path", "candidate-profile.json"))
    fact_bank_path = workspace / str(config.get("resume_fact_bank_path", "data/resume-facts.json"))
    output_directory = workspace / str(config.get("tailored_resume_directory", "resumes/tailored"))
    profile = read_json(profile_path)
    facts = read_json(fact_bank_path)
    plan_path = args.plan.expanduser().resolve() if args.plan else None
    plan = read_json(plan_path) if plan_path else None

    if not any(approved(item) for item in facts.get("positions", [])):
        raise ValueError("resume-facts.json needs at least one verified, approved position")
    selected = selected_resume_bullets(facts, plan)
    if not selected:
        raise ValueError("resume-facts.json needs at least one verified, approved bullet")

    stem = args.name.strip().replace("/", "-") or "canonical-resume"
    docx_path = output_directory / f"{stem}.docx"
    pdf_path = output_directory / f"{stem}.pdf"
    render_docx(profile, facts, selected, docx_path)
    convert_to_pdf(docx_path, pdf_path)
    pages = pdf_page_count(pdf_path)
    max_pages = int(((profile.get("resume") or {}).get("default_format") or {}).get("max_pages") or 1)
    if pages > max_pages:
        raise RuntimeError(f"Rendered resume is {pages} pages; configured maximum is {max_pages}")

    now = datetime.now(timezone.utc).isoformat()
    generated_outputs = {
        "docx_path": relative(docx_path, workspace),
        "pdf_path": relative(pdf_path, workspace),
        "page_count": pages,
        "generated_at": now,
    }
    profile.setdefault("resume", {})["generated_outputs"] = generated_outputs
    write_json(profile_path, profile)
    if plan is not None and plan_path is not None:
        plan["output"] = {
            "source_document": relative(docx_path, workspace),
            "pdf_path": relative(pdf_path, workspace),
            "page_count": pages,
        }
        write_json(plan_path, plan)
    print(json.dumps({**generated_outputs, "verified_bullet_count": len(selected)}, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, json.JSONDecodeError, RuntimeError) as error:
        print(json.dumps({"error": str(error)}, indent=2), file=sys.stderr)
        raise SystemExit(1)
