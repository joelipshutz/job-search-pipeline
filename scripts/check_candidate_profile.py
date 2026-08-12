#!/usr/bin/env python3
"""Deterministically report whether a job-search candidate profile is ready."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


REQUIRED_SECTIONS = {
    "identity",
    "resume",
    "standing_answers",
    "job_search",
    "approval_policy",
}


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        value = json.load(handle)
    if not isinstance(value, dict):
        raise ValueError("top-level JSON value must be an object")
    return value


def nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path, help="Job-search workspace directory")
    args = parser.parse_args()

    workspace = args.workspace.expanduser().resolve()
    config_path = workspace / "job-search-config.json"
    profile_path = workspace / "candidate-profile.json"
    fact_bank_path = workspace / "data" / "resume-facts.json"
    missing: list[str] = []
    warnings: list[str] = []

    try:
        if config_path.exists():
            config = load_json(config_path)
            profile_path = workspace / str(config.get("candidate_profile_path", "candidate-profile.json"))
            fact_bank_path = workspace / str(config.get("resume_fact_bank_path", "data/resume-facts.json"))
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(json.dumps({
            "valid": False,
            "complete": False,
            "setup_required": True,
            "workspace": str(workspace),
            "errors": [f"invalid job-search-config.json: {exc}"],
            "missing": ["valid_config"],
            "warnings": [],
        }, indent=2, sort_keys=True))
        return 1

    if not profile_path.exists():
        print(json.dumps({
            "valid": True,
            "complete": False,
            "setup_required": True,
            "workspace": str(workspace),
            "profile_path": str(profile_path),
            "missing": ["candidate-profile.json"],
            "warnings": [],
        }, indent=2, sort_keys=True))
        return 2

    try:
        profile = load_json(profile_path)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(json.dumps({
            "valid": False,
            "complete": False,
            "setup_required": True,
            "workspace": str(workspace),
            "profile_path": str(profile_path),
            "errors": [f"invalid candidate profile JSON: {exc}"],
            "missing": ["valid_candidate_profile"],
            "warnings": [],
        }, indent=2, sort_keys=True))
        return 1

    setup = profile.get("setup") if isinstance(profile.get("setup"), dict) else {}
    required = set(setup.get("required_sections") or [])
    completed = set(setup.get("completed_sections") or [])
    for section in sorted(REQUIRED_SECTIONS - required):
        missing.append(f"setup.required_sections[{section}]")
    for section in sorted(REQUIRED_SECTIONS - completed):
        missing.append(f"setup.completed_sections[{section}]")
    if setup.get("status") != "complete":
        missing.append("setup.status=complete")
    if not setup.get("completed_at"):
        missing.append("setup.completed_at")

    identity = profile.get("identity") if isinstance(profile.get("identity"), dict) else {}
    location = identity.get("location") if isinstance(identity.get("location"), dict) else {}
    for field in ("legal_name", "preferred_name", "canonical_email"):
        if not nonempty(identity.get(field)):
            missing.append(f"identity.{field}")
    if not nonempty(location.get("country")):
        missing.append("identity.location.country")

    resume = profile.get("resume") if isinstance(profile.get("resume"), dict) else {}
    if not nonempty(resume.get("source_directory")):
        missing.append("resume.source_directory")
    sources = resume.get("sources") if isinstance(resume.get("sources"), list) else []
    if not sources:
        missing.append("resume.sources[at_least_one]")
    if not nonempty(resume.get("fact_bank_path")):
        missing.append("resume.fact_bank_path")
    if not fact_bank_path.exists():
        missing.append("data/resume-facts.json")
    for index, source in enumerate(sources):
        if not isinstance(source, dict) or not nonempty(source.get("path")):
            missing.append(f"resume.sources[{index}].path")
            continue
        source_path = Path(str(source["path"])).expanduser()
        if not source_path.is_absolute():
            source_path = workspace / source_path
        if source.get("kind") != "manual" and not source_path.exists():
            warnings.append(f"resume source not found: {source_path}")

    job_search = profile.get("job_search") if isinstance(profile.get("job_search"), dict) else {}
    if not job_search.get("target_titles"):
        missing.append("job_search.target_titles[at_least_one]")
    if not job_search.get("work_modes"):
        missing.append("job_search.work_modes[at_least_one]")
    weights = job_search.get("scoring_weights") if isinstance(job_search.get("scoring_weights"), dict) else {}
    if not weights:
        missing.append("job_search.scoring_weights")
    else:
        try:
            total = sum(float(value) for value in weights.values())
            if abs(total - 100.0) > 0.001:
                missing.append(f"job_search.scoring_weights_sum_100[current={total:g}]")
        except (TypeError, ValueError):
            missing.append("job_search.scoring_weights[numeric_values]")

    policy = profile.get("approval_policy") if isinstance(profile.get("approval_policy"), dict) else {}
    for field in (
        "browser_filling",
        "substantive_answer_entry",
        "application_submission",
        "external_messages",
        "sensitive_fields",
        "ai_directed_instructions",
    ):
        if not nonempty(policy.get(field)):
            missing.append(f"approval_policy.{field}")

    missing = sorted(set(missing))
    result = {
        "valid": True,
        "complete": not missing,
        "setup_required": bool(missing),
        "workspace": str(workspace),
        "profile_path": str(profile_path),
        "fact_bank_path": str(fact_bank_path),
        "missing": missing,
        "warnings": sorted(set(warnings)),
    }
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if not missing else 2


if __name__ == "__main__":
    raise SystemExit(main())
