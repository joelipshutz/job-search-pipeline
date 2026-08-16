#!/usr/bin/env python3
"""Register a resume source and extract reviewable text into a private workspace."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from xml.etree import ElementTree


SUPPORTED = {".pdf": "pdf", ".docx": "docx", ".txt": "txt", ".md": "markdown"}


def slugify(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-") or "resume"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def extract_pdf(path: Path) -> str:
    try:
        from pypdf import PdfReader
    except ImportError as error:
        raise RuntimeError(
            "PDF extraction requires pypdf. Run this script with the Codex bundled Python runtime."
        ) from error
    reader = PdfReader(str(path))
    pages = []
    for number, page in enumerate(reader.pages, start=1):
        pages.append(f"--- Page {number} ---\n{page.extract_text() or ''}".strip())
    return "\n\n".join(pages).strip()


def extract_docx(path: Path) -> str:
    namespace = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    with zipfile.ZipFile(path) as archive:
        document = ElementTree.fromstring(archive.read("word/document.xml"))
    paragraphs: list[str] = []
    for paragraph in document.findall(".//w:p", namespace):
        text = "".join(node.text or "" for node in paragraph.findall(".//w:t", namespace)).strip()
        if text:
            paragraphs.append(text)
    return "\n".join(paragraphs)


def read_json(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return value


def write_json(path: Path, value: dict) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def relative_to_workspace(path: Path, workspace: Path) -> str:
    try:
        return str(path.relative_to(workspace))
    except ValueError:
        return str(path)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("source", type=Path)
    parser.add_argument("--canonical", action="store_true", help="Make this the canonical resume source")
    parser.add_argument("--editable", action="store_true", help="Make this the editable resume source")
    parser.add_argument("--label", default=None)
    args = parser.parse_args()

    workspace = args.workspace.expanduser().resolve()
    source = args.source.expanduser().resolve()
    if not source.is_file():
        parser.error(f"Resume source does not exist: {source}")
    kind = SUPPORTED.get(source.suffix.lower())
    if not kind:
        parser.error("Supported resume formats are PDF, DOCX, TXT, and Markdown")

    config = read_json(workspace / "job-search-config.json")
    profile_path = workspace / str(config.get("candidate_profile_path", "candidate-profile.json"))
    fact_bank_path = workspace / str(config.get("resume_fact_bank_path", "data/resume-facts.json"))
    source_directory = workspace / str(config.get("resume_source_directory", "resume-sources"))
    extracted_directory = workspace / "data" / "resume-extracted"
    source_directory.mkdir(parents=True, exist_ok=True)
    extracted_directory.mkdir(parents=True, exist_ok=True)

    digest = sha256(source)
    source_id = f"{slugify(source.stem)}-{digest[:8]}"
    destination = source_directory / source.name
    if source != destination:
        if destination.exists() and sha256(destination) != digest:
            destination = source_directory / f"{source.stem}-{digest[:8]}{source.suffix.lower()}"
        if not destination.exists():
            shutil.copy2(source, destination)

    if kind == "pdf":
        text = extract_pdf(destination)
    elif kind == "docx":
        text = extract_docx(destination)
    else:
        text = destination.read_text(encoding="utf-8")
    if not text.strip():
        raise RuntimeError("No readable text was extracted from the resume source")

    extracted_path = extracted_directory / f"{source_id}.txt"
    extracted_path.write_text(text.strip() + "\n", encoding="utf-8")
    now = datetime.now(timezone.utc).isoformat()
    profile = read_json(profile_path)
    fact_bank = read_json(fact_bank_path)
    profile_resume = profile.setdefault("resume", {})
    profile_sources = profile_resume.setdefault("sources", [])
    if args.canonical:
        for item in profile_sources:
            item["canonical"] = False
    profile_record = {
        "source_id": source_id,
        "path": relative_to_workspace(destination, workspace),
        "kind": kind,
        "label": args.label or source.name,
        "canonical": bool(args.canonical),
        "allowed_for_facts": True,
        "custom_fields": {"sha256": digest, "extracted_text_path": relative_to_workspace(extracted_path, workspace)},
    }
    profile_sources[:] = [item for item in profile_sources if item.get("source_id") != source_id]
    profile_sources.append(profile_record)
    if args.canonical or not profile_resume.get("canonical_source_id"):
        profile_resume["canonical_source_id"] = source_id
        profile_record["canonical"] = True
    if args.editable or (kind == "docx" and not profile_resume.get("editable_source_id")):
        profile_resume["editable_source_id"] = source_id
    profile_record["canonical"] = profile_resume.get("canonical_source_id") == source_id

    fact_sources = fact_bank.setdefault("sources", [])
    if args.canonical:
        for item in fact_sources:
            item["canonical"] = False
    fact_sources[:] = [item for item in fact_sources if item.get("source_id") != source_id]
    fact_sources.append({
        "source_id": source_id,
        "path": relative_to_workspace(destination, workspace),
        "kind": kind,
        "label": args.label or source.name,
        "canonical": profile_resume.get("canonical_source_id") == source_id,
        "sha256": digest,
        "ingestion_status": "complete",
        "ingested_at": now,
        "custom_fields": {"extracted_text_path": relative_to_workspace(extracted_path, workspace)},
    })
    fact_bank["last_reviewed_at"] = now
    write_json(profile_path, profile)
    write_json(fact_bank_path, fact_bank)
    print(json.dumps({
        "source_id": source_id,
        "kind": kind,
        "source_path": relative_to_workspace(destination, workspace),
        "extracted_text_path": relative_to_workspace(extracted_path, workspace),
        "characters_extracted": len(text),
        "next_action": "Read the extracted text, populate resume-facts.json with sourced claims, and ask the candidate to confirm material facts.",
    }, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, json.JSONDecodeError, RuntimeError) as error:
        print(json.dumps({"error": str(error)}, indent=2), file=sys.stderr)
        raise SystemExit(1)
