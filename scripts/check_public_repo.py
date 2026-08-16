#!/usr/bin/env python3
"""Fail when the public plugin repository contains likely candidate data."""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path


PLUGIN_ROOT = Path(__file__).resolve().parent.parent

PRIVATE_ROOT_NAMES = {
    "candidate-profile.json",
    "candidate-profile.md",
    "job-search-config.json",
    "job-search-tracker.csv",
    "job-search-tracker.md",
    "application-confirmations.md",
    "resume-fact-bank.md",
}
PRIVATE_ROOT_DIRECTORIES = {
    "applications",
    "daily",
    "data",
    "job-sources",
    "jobs",
    "output",
    "referrals",
    "resume-sources",
    "resumes",
    "tmp",
}
PRIVATE_DOCUMENT_EXTENSIONS = {".doc", ".docx", ".pdf", ".rtf"}
ABSOLUTE_HOME_PATTERN = re.compile("(?:/Us" + "ers/|/ho" + "me/|[A-Za-z]:\\\\\\\\Us" + "ers\\\\\\\\)")
EMAIL_PATTERN = re.compile(r"(?<![\w.-])[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}(?![\w.-])", re.I)
PUBLIC_EMAIL_DOMAINS = {"example.com", "users.noreply.github.com"}


def tracked_files() -> list[Path]:
    completed = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=PLUGIN_ROOT,
        check=True,
        capture_output=True,
    )
    return [Path(value.decode()) for value in completed.stdout.split(b"\0") if value]


def inspect_file(relative: Path) -> list[str]:
    issues: list[str] = []
    if relative.name in PRIVATE_ROOT_NAMES and len(relative.parts) == 1:
        issues.append("private workspace file at repository root")
    if relative.parts and relative.parts[0] in PRIVATE_ROOT_DIRECTORIES:
        issues.append("private workspace directory is tracked")
    if relative.suffix.lower() in PRIVATE_DOCUMENT_EXTENSIONS:
        issues.append("candidate document type is tracked")

    path = PLUGIN_ROOT / relative
    try:
        text = path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return issues

    if ABSOLUTE_HOME_PATTERN.search(text):
        issues.append("machine-specific home path found")
    for email in EMAIL_PATTERN.findall(text):
        domain = email.rsplit("@", 1)[-1].lower()
        if domain not in PUBLIC_EMAIL_DOMAINS:
            issues.append("non-example email address found")
            break
    return issues


def main() -> int:
    violations = []
    for relative in tracked_files():
        for issue in inspect_file(relative):
            violations.append({"path": relative.as_posix(), "issue": issue})

    result = {"safe_to_share": not violations, "violations": violations}
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if not violations else 1


if __name__ == "__main__":
    raise SystemExit(main())
