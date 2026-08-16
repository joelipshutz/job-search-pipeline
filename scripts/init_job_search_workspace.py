#!/usr/bin/env python3
"""Initialize a local job-search workspace without overwriting existing files."""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path


def copy_if_missing(source: Path, destination: Path) -> str:
    if destination.exists():
        return f"kept existing {destination}"
    shutil.copy2(source, destination)
    return f"created {destination}"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path, help="Directory for the job-search workspace")
    args = parser.parse_args()

    plugin_root = Path(__file__).resolve().parent.parent
    assets = plugin_root / "assets"
    workspace = args.workspace.expanduser().resolve()

    try:
        workspace.relative_to(plugin_root)
    except ValueError:
        pass
    else:
        parser.error(
            "The candidate workspace must be outside the public plugin repository. "
            "Choose a separate private directory."
        )

    workspace.mkdir(parents=True, exist_ok=True)
    for relative in (
        "applications",
        "data",
        "data/resume-extracted",
        "daily",
        "jobs/_template",
        "job-sources",
        "referrals",
        "referrals/linkedin-pulls",
        "resume-sources",
        "resumes/tailored",
        "schemas",
    ):
        (workspace / relative).mkdir(parents=True, exist_ok=True)

    results = [
        copy_if_missing(assets / "job-search-config-template.json", workspace / "job-search-config.json"),
        copy_if_missing(assets / "candidate-profile-template.json", workspace / "candidate-profile.json"),
        copy_if_missing(assets / "onboarding-status-template.json", workspace / "onboarding-status.json"),
        copy_if_missing(assets / "resume-facts-template.json", workspace / "data" / "resume-facts.json"),
        copy_if_missing(assets / "job-search-tracker-template.csv", workspace / "job-search-tracker.csv"),
        copy_if_missing(assets / "daily-review-template.md", workspace / "daily" / "daily-review-template.md"),
        copy_if_missing(
            assets / "application-record-template.md",
            workspace / "applications" / "application-record-template.md",
        ),
        copy_if_missing(assets / "job-record-template.json", workspace / "jobs" / "_template" / "job.json"),
        copy_if_missing(
            assets / "resume-tailoring-plan-template.json",
            workspace / "jobs" / "_template" / "resume-tailoring-plan.json",
        ),
        copy_if_missing(assets / "resume-sources-readme.md", workspace / "resume-sources" / "README.md"),
        copy_if_missing(assets / "job-sources-readme.md", workspace / "job-sources" / "README.md"),
        copy_if_missing(
            assets / "linkedin-networking-profile-template.json",
            workspace / "referrals" / "linkedin-networking-profile.json",
        ),
        copy_if_missing(
            assets / "linkedin-outreach-ledger-template.json",
            workspace / "referrals" / "linkedin-outreach-ledger.json",
        ),
        copy_if_missing(
            assets / "linkedin-pull-template.md",
            workspace / "referrals" / "linkedin-pulls" / "linkedin-pull-template.md",
        ),
    ]

    for schema_name in (
        "job-search-config.schema.json",
        "candidate-profile.schema.json",
        "onboarding-status.schema.json",
        "resume-facts.schema.json",
        "job-record.schema.json",
        "resume-tailoring-plan.schema.json",
        "linkedin-networking-profile.schema.json",
        "linkedin-outreach-ledger.schema.json",
    ):
        results.append(copy_if_missing(assets / schema_name, workspace / "schemas" / schema_name))

    print("\n".join(results))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
