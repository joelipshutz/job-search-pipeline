#!/usr/bin/env python3
"""Validate candidate onboarding, persist status, and report machine-readable readiness."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from schema_utils import validate_json


REQUIRED_SECTIONS = {
    "identity",
    "resume",
    "standing_answers",
    "job_search",
    "approval_policy",
}
NETWORKING_SECTION = "referrals"
STATUS_SECTIONS = (
    "identity",
    "resume",
    "resume_outputs",
    "standing_answers",
    "job_search",
    "approval_policy",
    "referrals",
)


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        value = json.load(handle)
    if not isinstance(value, dict):
        raise ValueError("top-level JSON value must be an object")
    return value


def nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def resolve_path(workspace: Path, value: Any) -> Path | None:
    if not nonempty(value):
        return None
    path = Path(str(value)).expanduser()
    return path if path.is_absolute() else workspace / path


def file_is_nonempty(path: Path | None) -> bool:
    return bool(path and path.is_file() and path.stat().st_size > 0)


def source_is_available(path: Path | None) -> bool:
    return bool(path and (path.is_dir() or file_is_nonempty(path)))


def write_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def status_section() -> dict[str, Any]:
    return {"status": "not_started", "blockers": [], "warnings": []}


def validate_against_asset(value: dict[str, Any], plugin_root: Path, schema_name: str, label: str) -> list[str]:
    schema = load_json(plugin_root / "assets" / schema_name)
    return [f"{label}{error[1:]}" for error in validate_json(value, schema)]


def output_payload(
    *,
    workspace: Path,
    profile_path: Path,
    fact_bank_path: Path,
    networking_profile_path: Path,
    status_path: Path,
    sections: dict[str, dict[str, Any]],
    global_blockers: list[str],
    warnings: list[str],
    schema_errors: list[str],
    write_status: bool,
) -> dict[str, Any]:
    for section in sections.values():
        section["blockers"] = sorted(set(section["blockers"]))
        section["warnings"] = sorted(set(section["warnings"]))
        if schema_errors and section["blockers"]:
            section["status"] = "invalid" if any("schema" in item for item in section["blockers"]) else "in_progress"
        elif not section["blockers"]:
            section["status"] = "ready"
        else:
            section["status"] = "in_progress"

    blockers = sorted(set(global_blockers + [item for section in sections.values() for item in section["blockers"]]))
    warnings = sorted(set(warnings + [item for section in sections.values() for item in section["warnings"]]))
    ready_count = sum(1 for section in sections.values() if section["status"] == "ready")
    progress = round(ready_count * 100 / len(sections))
    ready = not blockers and not schema_errors
    has_any_progress = ready_count > 0 or any(section["status"] == "in_progress" for section in sections.values())
    overall_status = "invalid" if schema_errors else "ready" if ready else "in_progress" if has_any_progress else "not_started"
    next_action = blockers[0] if blockers else None
    generated_at = datetime.now(timezone.utc).isoformat()
    status = {
        "$schema": "./schemas/onboarding-status.schema.json",
        "schema_version": "1.0.0",
        "generated_at": generated_at,
        "overall_status": overall_status,
        "progress_percent": progress,
        "ready": ready,
        "sections": sections,
        "blockers": blockers,
        "warnings": warnings,
        "next_action": next_action,
        "custom_fields": {},
    }
    if write_status:
        write_json(status_path, status)
    payload = {
        "valid": not schema_errors,
        "complete": ready,
        "setup_required": not ready,
        "overall_status": overall_status,
        "progress_percent": progress,
        "workspace": str(workspace),
        "profile_path": str(profile_path),
        "fact_bank_path": str(fact_bank_path),
        "networking_profile_path": str(networking_profile_path),
        "onboarding_status_path": str(status_path),
        "sections": sections,
        "missing": blockers,
        "warnings": warnings,
    }
    if schema_errors:
        payload["errors"] = sorted(set(schema_errors))
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path, help="Job-search workspace directory")
    parser.add_argument("--no-write-status", action="store_true", help="Print readiness without updating onboarding-status.json")
    args = parser.parse_args()

    workspace = args.workspace.expanduser().resolve()
    plugin_root = Path(__file__).resolve().parent.parent
    config_path = workspace / "job-search-config.json"
    profile_path = workspace / "candidate-profile.json"
    fact_bank_path = workspace / "data" / "resume-facts.json"
    networking_profile_path = workspace / "referrals" / "linkedin-networking-profile.json"
    status_path = workspace / "onboarding-status.json"
    sections = {name: status_section() for name in STATUS_SECTIONS}
    global_blockers: list[str] = []
    warnings: list[str] = []
    schema_errors: list[str] = []

    try:
        config = load_json(config_path)
        schema_errors.extend(validate_against_asset(config, plugin_root, "job-search-config.schema.json", "job-search-config.json"))
        profile_path = workspace / str(config.get("candidate_profile_path", "candidate-profile.json"))
        fact_bank_path = workspace / str(config.get("resume_fact_bank_path", "data/resume-facts.json"))
        networking_profile_path = workspace / str(config.get("linkedin_networking_profile_path", "referrals/linkedin-networking-profile.json"))
        status_path = workspace / str(config.get("onboarding_status_path", "onboarding-status.json"))
    except (OSError, ValueError, json.JSONDecodeError) as error:
        schema_errors.append(f"invalid job-search-config.json: {error}")
        global_blockers.append("valid_config")
        payload = output_payload(
            workspace=workspace,
            profile_path=profile_path,
            fact_bank_path=fact_bank_path,
            networking_profile_path=networking_profile_path,
            status_path=status_path,
            sections=sections,
            global_blockers=global_blockers,
            warnings=warnings,
            schema_errors=schema_errors,
            write_status=not args.no_write_status,
        )
        print(json.dumps(payload, indent=2, sort_keys=True))
        return 1

    if not profile_path.exists():
        sections["identity"]["blockers"].append("candidate-profile.json")
        payload = output_payload(
            workspace=workspace,
            profile_path=profile_path,
            fact_bank_path=fact_bank_path,
            networking_profile_path=networking_profile_path,
            status_path=status_path,
            sections=sections,
            global_blockers=global_blockers,
            warnings=warnings,
            schema_errors=schema_errors,
            write_status=not args.no_write_status,
        )
        print(json.dumps(payload, indent=2, sort_keys=True))
        return 2

    try:
        profile = load_json(profile_path)
        profile_schema_errors = validate_against_asset(profile, plugin_root, "candidate-profile.schema.json", "candidate-profile.json")
        schema_errors.extend(profile_schema_errors)
        if profile_schema_errors:
            sections["identity"]["blockers"].append("candidate-profile.json schema validation")
    except (OSError, ValueError, json.JSONDecodeError) as error:
        profile = {}
        schema_errors.append(f"invalid candidate profile JSON: {error}")
        sections["identity"]["blockers"].append("valid_candidate_profile")

    setup = profile.get("setup") if isinstance(profile.get("setup"), dict) else {}
    required = set(setup.get("required_sections") or [])
    completed = set(setup.get("completed_sections") or [])
    for name in sorted(REQUIRED_SECTIONS - required):
        sections[name]["blockers"].append(f"setup.required_sections[{name}]")
    for name in sorted(REQUIRED_SECTIONS - completed):
        sections[name]["blockers"].append(f"setup.completed_sections[{name}]")
    referrals_required = NETWORKING_SECTION in required
    if referrals_required and NETWORKING_SECTION not in completed:
        sections["referrals"]["blockers"].append("setup.completed_sections[referrals]")
    if setup.get("status") != "complete":
        global_blockers.append("setup.status=complete")
    if not setup.get("completed_at"):
        global_blockers.append("setup.completed_at")

    identity = profile.get("identity") if isinstance(profile.get("identity"), dict) else {}
    location = identity.get("location") if isinstance(identity.get("location"), dict) else {}
    for field in ("legal_name", "preferred_name", "canonical_email"):
        if not nonempty(identity.get(field)):
            sections["identity"]["blockers"].append(f"identity.{field}")
    if not nonempty(location.get("country")):
        sections["identity"]["blockers"].append("identity.location.country")

    resume = profile.get("resume") if isinstance(profile.get("resume"), dict) else {}
    if not nonempty(resume.get("source_directory")):
        sections["resume"]["blockers"].append("resume.source_directory")
    profile_sources = resume.get("sources") if isinstance(resume.get("sources"), list) else []
    if not profile_sources:
        sections["resume"]["blockers"].append("resume.sources[at_least_one]")
    canonical_source_id = resume.get("canonical_source_id")
    if not nonempty(canonical_source_id):
        sections["resume"]["blockers"].append("resume.canonical_source_id")
    source_by_id = {item.get("source_id"): item for item in profile_sources if isinstance(item, dict)}
    if canonical_source_id and canonical_source_id not in source_by_id:
        sections["resume"]["blockers"].append("resume.canonical_source_id resolves to a registered source")
    for index, source in enumerate(profile_sources):
        if not isinstance(source, dict) or not nonempty(source.get("path")):
            sections["resume"]["blockers"].append(f"resume.sources[{index}].path")
            continue
        source_path = resolve_path(workspace, source["path"])
        if source.get("kind") != "manual" and not source_is_available(source_path):
            sections["resume"]["blockers"].append(f"resume source exists: {source.get('path')}")

    fact_bank: dict[str, Any] = {}
    if not fact_bank_path.exists():
        sections["resume"]["blockers"].append("data/resume-facts.json")
    else:
        try:
            fact_bank = load_json(fact_bank_path)
            fact_errors = validate_against_asset(fact_bank, plugin_root, "resume-facts.schema.json", "resume-facts.json")
            schema_errors.extend(fact_errors)
            if fact_errors:
                sections["resume"]["blockers"].append("resume-facts.json schema validation")
        except (OSError, ValueError, json.JSONDecodeError) as error:
            schema_errors.append(f"invalid resume fact bank JSON: {error}")
            sections["resume"]["blockers"].append("valid_resume_fact_bank")

    fact_sources = {item.get("source_id"): item for item in fact_bank.get("sources", []) if isinstance(item, dict)}
    canonical_fact_source = fact_sources.get(canonical_source_id)
    if canonical_source_id and not canonical_fact_source:
        sections["resume"]["blockers"].append("canonical resume is registered in resume-facts.json")
    elif canonical_fact_source and canonical_fact_source.get("ingestion_status") not in {"complete", "manual"}:
        sections["resume"]["blockers"].append("canonical resume ingestion_status=complete_or_manual")
    verified_positions = [item for item in fact_bank.get("positions", []) if isinstance(item, dict) and item.get("verification_status") == "verified" and item.get("approved_for_use") is True]
    verified_bullets = [item for item in fact_bank.get("bullets", []) if isinstance(item, dict) and item.get("verification_status") == "verified" and item.get("approved_for_use") is True]
    if not verified_positions:
        sections["resume"]["blockers"].append("resume-facts.positions[verified_and_approved]")
    if not verified_bullets:
        sections["resume"]["blockers"].append("resume-facts.bullets[verified_and_approved]")

    generated = resume.get("generated_outputs") if isinstance(resume.get("generated_outputs"), dict) else {}
    generated_docx = resolve_path(workspace, generated.get("docx_path"))
    generated_pdf = resolve_path(workspace, generated.get("pdf_path"))
    generated_ready = file_is_nonempty(generated_docx) and file_is_nonempty(generated_pdf)
    canonical_record = source_by_id.get(canonical_source_id) or {}
    editable_record = source_by_id.get(resume.get("editable_source_id")) or {}
    existing_ready = (
        canonical_record.get("kind") == "pdf"
        and file_is_nonempty(resolve_path(workspace, canonical_record.get("path")))
        and editable_record.get("kind") == "docx"
        and file_is_nonempty(resolve_path(workspace, editable_record.get("path")))
    )
    if not (generated_ready or existing_ready):
        sections["resume_outputs"]["blockers"].append("resume outputs include non-empty DOCX and PDF files")
    page_count = generated.get("page_count")
    max_pages = ((resume.get("default_format") or {}).get("max_pages") if isinstance(resume.get("default_format"), dict) else None)
    if generated_ready and (not isinstance(page_count, int) or page_count < 1):
        sections["resume_outputs"]["blockers"].append("resume.generated_outputs.page_count")
    if generated_ready and isinstance(page_count, int) and isinstance(max_pages, int) and page_count > max_pages:
        sections["resume_outputs"]["blockers"].append(f"resume page_count<={max_pages}")

    job_search = profile.get("job_search") if isinstance(profile.get("job_search"), dict) else {}
    if not job_search.get("target_titles"):
        sections["job_search"]["blockers"].append("job_search.target_titles[at_least_one]")
    if not job_search.get("work_modes"):
        sections["job_search"]["blockers"].append("job_search.work_modes[at_least_one]")
    weights = job_search.get("scoring_weights") if isinstance(job_search.get("scoring_weights"), dict) else {}
    if not weights:
        sections["job_search"]["blockers"].append("job_search.scoring_weights")
    else:
        try:
            total = sum(float(value) for value in weights.values())
            if abs(total - 100.0) > 0.001:
                sections["job_search"]["blockers"].append(f"job_search.scoring_weights_sum_100[current={total:g}]")
        except (TypeError, ValueError):
            sections["job_search"]["blockers"].append("job_search.scoring_weights[numeric_values]")

    policy = profile.get("approval_policy") if isinstance(profile.get("approval_policy"), dict) else {}
    for field in ("browser_filling", "substantive_answer_entry", "application_submission", "external_messages", "sensitive_fields", "ai_directed_instructions"):
        if not nonempty(policy.get(field)):
            sections["approval_policy"]["blockers"].append(f"approval_policy.{field}")

    if networking_profile_path.exists():
        try:
            networking = load_json(networking_profile_path)
            network_errors = validate_against_asset(networking, plugin_root, "linkedin-networking-profile.schema.json", "linkedin-networking-profile.json")
            schema_errors.extend(network_errors)
            if network_errors:
                sections["referrals"]["blockers"].append("linkedin-networking-profile.json schema validation")
            networking_setup = networking.get("setup") if isinstance(networking.get("setup"), dict) else {}
            if referrals_required:
                if networking_setup.get("status") != "complete":
                    sections["referrals"]["blockers"].append("linkedin_networking_profile.setup.status=complete")
                if not networking_setup.get("user_intake_completed_at"):
                    sections["referrals"]["blockers"].append("linkedin_networking_profile.setup.user_intake_completed_at")
                linkedin_profile = networking_setup.get("linkedin_profile") if isinstance(networking_setup.get("linkedin_profile"), dict) else {}
                if linkedin_profile.get("status") not in {"reviewed", "declined"}:
                    sections["referrals"]["blockers"].append("linkedin_networking_profile.setup.linkedin_profile.status=reviewed_or_declined")
            elif networking_setup.get("status") != "complete":
                sections["referrals"]["warnings"].append("LinkedIn networking profile is partially seeded; complete setup before affinity-based outreach")
        except (OSError, ValueError, json.JSONDecodeError) as error:
            schema_errors.append(f"invalid LinkedIn networking profile JSON: {error}")
            sections["referrals"]["blockers"].append("valid_linkedin_networking_profile")
    elif referrals_required:
        sections["referrals"]["blockers"].append("referrals/linkedin-networking-profile.json")
    else:
        sections["referrals"]["warnings"].append("Complete LinkedIn networking setup before affinity-based outreach")

    payload = output_payload(
        workspace=workspace,
        profile_path=profile_path,
        fact_bank_path=fact_bank_path,
        networking_profile_path=networking_profile_path,
        status_path=status_path,
        sections=sections,
        global_blockers=global_blockers,
        warnings=warnings,
        schema_errors=schema_errors,
        write_status=not args.no_write_status,
    )
    print(json.dumps(payload, indent=2, sort_keys=True))
    if schema_errors:
        return 1
    return 0 if payload["complete"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
