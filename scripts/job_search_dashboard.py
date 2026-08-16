#!/usr/bin/env python3
"""Serve and open a read-only local dashboard for a job-search workspace."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import webbrowser
from dataclasses import dataclass
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


DEFAULT_PORT = 8765
SERVER_VERSION = "1.1.0"
MAX_PORT_ATTEMPTS = 20


def clean_markdown(value: str) -> str:
    value = re.sub(r"!\[([^]]*)\]\([^)]+\)", r"\1", value)
    value = re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", value)
    value = re.sub(r"[*_`~]", "", value)
    value = value.replace("<br>", " ").replace("<br/>", " ").replace("<br />", " ")
    return re.sub(r"\s+", " ", value).strip()


def split_table_row(line: str) -> list[str]:
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|"):
        line = line[:-1]

    cells: list[str] = []
    current: list[str] = []
    escaped = False
    for character in line:
        if escaped:
            current.append(character)
            escaped = False
        elif character == "\\":
            escaped = True
            current.append(character)
        elif character == "|":
            cells.append("".join(current).strip())
            current = []
        else:
            current.append(character)
    cells.append("".join(current).strip())
    return cells


def slugify(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


def normalize_identity(value: str) -> str:
    value = clean_markdown(value).lower().replace("&", "and")
    return re.sub(r"[^a-z0-9]+", "", value)


def role_identity(company: str, role: str) -> str:
    return f"{normalize_identity(company)}::{normalize_identity(role)}"


def stable_role_id(company: str, role: str) -> str:
    readable = slugify(f"{company}-{role}")[:64]
    suffix = hashlib.sha1(f"{company}|{role}".encode("utf-8")).hexdigest()[:8]
    return f"{readable}-{suffix}"


def canonical_stage(raw_status: str) -> dict[str, str]:
    normalized = clean_markdown(raw_status).lower().replace("–", "-").replace("—", "-")
    checks = (
        (("offer",), "offer", "Offer", "interview", "success"),
        (("interviewing",), "interviewing", "Interviewing", "interview", "success"),
        (("recruiter screen", "phone interview", "phone screen"), "recruiter_screen", "Recruiter screen", "interview", "success"),
        (("ready to submit",), "ready_to_submit", "Ready to submit", "preparing", "warning"),
        (("ready for review", "awaiting candidate review"), "ready_for_review", "Ready for review", "preparing", "warning"),
        (("waiting", "action needed", "approved - browser"), "waiting_for_candidate", "Waiting for action", "preparing", "warning"),
        (("materials", "draft"), "materials_drafting", "Materials drafted", "preparing", "accent"),
        (("validated",), "validated", "Validated", "preparing", "accent"),
        (("found", "unverified"), "found", "Found", "preparing", "neutral"),
        (("submitted", "applied"), "submitted", "Submitted", "submitted", "info"),
        (("rejected",), "rejected", "Rejected", "closed", "muted"),
        (("closed", "stale"), "closed", "Closed", "closed", "muted"),
        (("withdrawn",), "withdrawn", "Withdrawn", "closed", "muted"),
        (("hold",), "hold", "On hold", "closed", "muted"),
    )
    for needles, key, label, group, tone in checks:
        if any(needle in normalized for needle in needles):
            return {"key": key, "label": label, "group": group, "tone": tone}
    return {"key": "other", "label": clean_markdown(raw_status) or "Unknown", "group": "other", "tone": "neutral"}


def referral_key(raw_status: str) -> str:
    normalized = clean_markdown(raw_status).lower().replace("–", "-").replace("—", "-")
    if "referred" in normalized:
        return "referred"
    if "referral offered" in normalized:
        return "offered"
    if "replied" in normalized:
        return "replied"
    if "outreach sent" in normalized:
        return "sent"
    if "connection requested" in normalized:
        return "connection_requested"
    if "draft" in normalized or "unsent" in normalized:
        return "drafted"
    if "contact" in normalized:
        return "contacts_found"
    if "research" in normalized:
        return "research_queued"
    if "not applicable" in normalized:
        return "not_applicable"
    if "no credible path" in normalized:
        return "no_path"
    if "declined" in normalized:
        return "declined"
    return "not_started"


def parse_tracker(tracker_path: Path) -> tuple[list[dict[str, Any]], str | None, list[str]]:
    warnings: list[str] = []
    if not tracker_path.exists():
        return [], None, [f"Tracker not found: {tracker_path}"]

    text = tracker_path.read_text(encoding="utf-8")
    updated_match = re.search(r"^Last updated:\s*(.+)$", text, flags=re.MULTILINE | re.IGNORECASE)
    last_updated = clean_markdown(updated_match.group(1)) if updated_match else None

    section_match = re.search(
        r"^##\s+Overall application status[^\n]*\n(?P<body>.*?)(?=^##\s+|\Z)",
        text,
        flags=re.MULTILINE | re.DOTALL | re.IGNORECASE,
    )
    if not section_match:
        return [], last_updated, ["Could not find the Overall application status table."]

    table_lines = [line for line in section_match.group("body").splitlines() if line.strip().startswith("|")]
    if len(table_lines) < 3:
        return [], last_updated, ["The Overall application status table is empty or malformed."]

    headers = [clean_markdown(cell).lower() for cell in split_table_row(table_lines[0])]
    expected = ["company", "role", "applied / staged", "latest evidence", "current stage", "referral status", "next action"]
    if headers != expected:
        warnings.append(f"Tracker columns changed. Expected {expected}; found {headers}.")

    roles: list[dict[str, Any]] = []
    for line_number, line in enumerate(table_lines[2:], start=3):
        cells = split_table_row(line)
        if len(cells) != len(headers):
            warnings.append(f"Skipped malformed tracker row {line_number}.")
            continue
        row = dict(zip(headers, cells))
        company = clean_markdown(row.get("company", ""))
        role = clean_markdown(row.get("role", ""))
        if not company or not role:
            continue
        raw_stage = clean_markdown(row.get("current stage", ""))
        stage = canonical_stage(raw_stage)
        raw_referral = clean_markdown(row.get("referral status", ""))
        roles.append(
            {
                "id": stable_role_id(company, role),
                "identity": role_identity(company, role),
                "company": company,
                "role": role,
                "applied_staged": clean_markdown(row.get("applied / staged", "")),
                "latest_evidence": clean_markdown(row.get("latest evidence", "")),
                "stage_raw": raw_stage,
                "stage": stage,
                "referral_status": raw_referral or "Not started",
                "referral_key": referral_key(raw_referral),
                "next_action": clean_markdown(row.get("next action", "")),
                "source_type": "tracker",
                "job_id": None,
                "official_url": None,
                "location": None,
                "work_mode": None,
                "compensation": None,
                "fit_score": None,
                "last_validated_at": None,
                "validation_status": None,
                "validation_evidence": None,
                "active_application_surface": None,
                "resume_version": None,
                "answers_file": None,
                "rationale": [],
                "gaps": [],
            }
        )
    return roles, last_updated, warnings


def load_job_records(jobs_directory: Path) -> tuple[list[dict[str, Any]], list[str]]:
    records: list[dict[str, Any]] = []
    warnings: list[str] = []
    if not jobs_directory.exists():
        return records, [f"Jobs directory not found: {jobs_directory}"]

    for job_path in sorted(jobs_directory.glob("*/job.json")):
        if job_path.parent.name.startswith("_"):
            continue
        try:
            record = json.loads(job_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            warnings.append(f"Could not read {job_path.name} in {job_path.parent.name}: {error}")
            continue
        company = clean_markdown(str(record.get("company", "")))
        role = clean_markdown(str(record.get("role", "")))
        if not company or not role:
            warnings.append(f"Skipped {job_path}: missing company or role.")
            continue
        records.append(record)
    return records, warnings


def derived_next_action(stage: dict[str, str], referral_status: str) -> str:
    if stage["key"] == "validated":
        return "Prepare the application package."
    if stage["key"] == "materials_drafting":
        return "Review the package before entering the application."
    if stage["key"] in {"ready_for_review", "waiting_for_candidate"}:
        return "Review and approve the prepared application."
    if stage["key"] == "ready_to_submit":
        return "Revalidate, review, and approve submission."
    if stage["key"] == "submitted" and referral_key(referral_status) == "not_started":
        return "Research a credible referral path."
    return ""


def add_record_details(role: dict[str, Any], record: dict[str, Any]) -> dict[str, Any]:
    location = record.get("location") or {}
    compensation = record.get("compensation") or {}
    validation = record.get("validation") or {}
    application = record.get("application") or {}
    referral = record.get("referral") or {}
    fit = record.get("fit") or {}

    role.update(
        {
            "job_id": record.get("job_id"),
            "official_url": record.get("official_url"),
            "location": location.get("display"),
            "work_mode": location.get("work_mode"),
            "compensation": compensation.get("display"),
            "fit_score": fit.get("score"),
            "last_validated_at": validation.get("checked_at"),
            "validation_status": validation.get("status"),
            "validation_evidence": validation.get("evidence"),
            "active_application_surface": validation.get("active_application_surface"),
            "resume_version": application.get("resume_version"),
            "answers_file": application.get("answers_file"),
            "rationale": fit.get("rationale") or [],
            "gaps": fit.get("gaps") or [],
        }
    )
    return role


def role_from_record(record: dict[str, Any]) -> dict[str, Any]:
    company = clean_markdown(str(record.get("company", "")))
    role_name = clean_markdown(str(record.get("role", "")))
    application = record.get("application") or {}
    referral = record.get("referral") or {}
    raw_stage = clean_markdown(str(application.get("status") or record.get("validation", {}).get("status") or "Found — unverified"))
    raw_referral = clean_markdown(str(referral.get("status") or "Not started"))
    stage = canonical_stage(raw_stage)
    role = {
        "id": str(record.get("job_id") or stable_role_id(company, role_name)),
        "identity": role_identity(company, role_name),
        "company": company,
        "role": role_name,
        "applied_staged": clean_markdown(str(application.get("applied_at") or "Not submitted")),
        "latest_evidence": clean_markdown(str(record.get("validation", {}).get("evidence") or "")),
        "stage_raw": raw_stage,
        "stage": stage,
        "referral_status": raw_referral,
        "referral_key": referral_key(raw_referral),
        "next_action": derived_next_action(stage, raw_referral),
        "source_type": "job_record",
    }
    return add_record_details(role, record)


def role_needs_action(role: dict[str, Any]) -> bool:
    stage_key = role["stage"]["key"]
    if stage_key in {
        "recruiter_screen",
        "interviewing",
        "waiting_for_candidate",
        "ready_for_review",
        "ready_to_submit",
        "materials_drafting",
        "validated",
    }:
        return True
    if stage_key == "submitted" and role.get("referral_key") in {
        "not_started",
        "research_queued",
        "contacts_found",
        "drafted",
    }:
        return True
    return False


def role_sort_key(role: dict[str, Any]) -> tuple[int, str, str]:
    priority = {
        "recruiter_screen": 0,
        "interviewing": 0,
        "offer": 0,
        "waiting_for_candidate": 1,
        "ready_to_submit": 1,
        "ready_for_review": 2,
        "materials_drafting": 2,
        "validated": 3,
        "found": 4,
        "submitted": 5,
        "hold": 6,
        "rejected": 7,
        "closed": 7,
        "withdrawn": 7,
    }.get(role["stage"]["key"], 6)
    return priority, role["company"].lower(), role["role"].lower()


def load_pipeline(workspace: Path) -> dict[str, Any]:
    config_path = workspace / "job-search-config.json"
    config: dict[str, Any] = {}
    warnings: list[str] = []
    if config_path.exists():
        try:
            config = json.loads(config_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            warnings.append(f"Could not read job-search-config.json: {error}")

    tracker_path = workspace / str(config.get("tracker_path", "job-search-tracker.md"))
    jobs_directory = workspace / str(config.get("jobs_directory", "jobs"))
    onboarding_status_path = workspace / str(config.get("onboarding_status_path", "onboarding-status.json"))
    onboarding: dict[str, Any] | None = None
    if onboarding_status_path.exists():
        try:
            value = json.loads(onboarding_status_path.read_text(encoding="utf-8"))
            if isinstance(value, dict):
                onboarding = value
            else:
                warnings.append("onboarding-status.json is not a JSON object.")
        except (OSError, json.JSONDecodeError) as error:
            warnings.append(f"Could not read onboarding-status.json: {error}")
    else:
        warnings.append("Onboarding status has not been generated yet. Run the profile checker.")
    roles, tracker_updated, tracker_warnings = parse_tracker(tracker_path)
    records, record_warnings = load_job_records(jobs_directory)
    warnings.extend(tracker_warnings)
    warnings.extend(record_warnings)

    roles_by_identity = {role["identity"]: role for role in roles}
    for record in records:
        identity = role_identity(str(record.get("company", "")), str(record.get("role", "")))
        if identity in roles_by_identity:
            add_record_details(roles_by_identity[identity], record)
            roles_by_identity[identity]["source_type"] = "tracker_and_job_record"
        else:
            role = role_from_record(record)
            roles.append(role)
            roles_by_identity[identity] = role

    for role in roles:
        role["needs_action"] = role_needs_action(role)
    roles.sort(key=role_sort_key)

    summary = {
        "total": len(roles),
        "needs_action": sum(1 for role in roles if role["needs_action"]),
        "interviews": sum(1 for role in roles if role["stage"]["group"] == "interview"),
        "submitted": sum(1 for role in roles if role["stage"]["group"] == "submitted"),
        "preparing": sum(1 for role in roles if role["stage"]["group"] == "preparing"),
        "closed": sum(1 for role in roles if role["stage"]["group"] == "closed"),
    }
    newest_mtime = max(
        [path.stat().st_mtime for path in [tracker_path, onboarding_status_path, *jobs_directory.glob("*/job.json")] if path.exists()],
        default=time.time(),
    )
    return {
        "workspace": str(workspace),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source_updated_at": datetime.fromtimestamp(newest_mtime, timezone.utc).isoformat(),
        "tracker_last_updated": tracker_updated,
        "read_only": True,
        "summary": summary,
        "onboarding": onboarding,
        "roles": roles,
        "warnings": warnings,
    }


@dataclass(frozen=True)
class DashboardContext:
    workspace: Path
    assets_directory: Path


class DashboardHandler(BaseHTTPRequestHandler):
    server_version = f"JobSearchDashboard/{SERVER_VERSION}"
    context: DashboardContext

    def log_message(self, message_format: str, *args: object) -> None:
        sys.stderr.write(f"[{self.log_date_time_string()}] {message_format % args}\n")

    def send_bytes(self, body: bytes, content_type: str, status: int = 200) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, payload: dict[str, Any], status: int = 200) -> None:
        self.send_bytes(json.dumps(payload, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8", status)

    def do_GET(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler API
        path = urlparse(self.path).path
        if path in {"/", "/index.html"}:
            self.send_asset("index.html", "text/html; charset=utf-8")
            return
        if path == "/pretext.js":
            self.send_asset("pretext.js", "text/javascript; charset=utf-8")
            return
        if path == "/api/health":
            self.send_json(
                {
                    "ok": True,
                    "version": SERVER_VERSION,
                    "workspace": str(self.context.workspace),
                    "read_only": True,
                }
            )
            return
        if path == "/api/pipeline":
            try:
                self.send_json(load_pipeline(self.context.workspace))
            except Exception as error:  # Keep the UI available and show a useful error.
                self.send_json({"error": str(error), "read_only": True}, status=500)
            return
        self.send_json({"error": "Not found"}, status=404)

    def send_asset(self, name: str, content_type: str) -> None:
        asset = (self.context.assets_directory / name).resolve()
        if asset.parent != self.context.assets_directory.resolve() or not asset.is_file():
            self.send_json({"error": "Asset not found"}, status=404)
            return
        self.send_bytes(asset.read_bytes(), content_type)


def make_handler(context: DashboardContext) -> type[DashboardHandler]:
    class BoundDashboardHandler(DashboardHandler):
        pass

    BoundDashboardHandler.context = context
    return BoundDashboardHandler


def health_for_port(port: int, timeout: float = 0.35) -> dict[str, Any] | None:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=timeout) as response:
            payload = json.load(response)
            return payload if isinstance(payload, dict) else None
    except (OSError, urllib.error.URLError, json.JSONDecodeError):
        return None


def port_available(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind(("127.0.0.1", port))
        except OSError:
            return False
    return True


def reusable_dashboard(health: dict[str, Any] | None, workspace: str) -> bool:
    return bool(
        health
        and health.get("workspace") == workspace
        and health.get("version") == SERVER_VERSION
    )


def launch(workspace: Path, preferred_port: int, should_open: bool) -> str:
    workspace_string = str(workspace)
    selected_port: int | None = None
    for port in range(preferred_port, preferred_port + MAX_PORT_ATTEMPTS):
        health = health_for_port(port)
        if reusable_dashboard(health, workspace_string):
            selected_port = port
            break
        if health is None and port_available(port):
            selected_port = port
            break

    if selected_port is None:
        raise RuntimeError(f"No available local port in {preferred_port}-{preferred_port + MAX_PORT_ATTEMPTS - 1}.")

    if not health_for_port(selected_port):
        workspace_hash = hashlib.sha1(workspace_string.encode("utf-8")).hexdigest()[:10]
        log_path = Path(tempfile.gettempdir()) / f"job-search-dashboard-{workspace_hash}.log"
        log_file = log_path.open("ab")
        command = [
            sys.executable,
            str(Path(__file__).resolve()),
            str(workspace),
            "--serve",
            "--port",
            str(selected_port),
        ]
        subprocess.Popen(
            command,
            stdin=subprocess.DEVNULL,
            stdout=log_file,
            stderr=log_file,
            start_new_session=True,
            close_fds=True,
        )
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            health = health_for_port(selected_port)
            if reusable_dashboard(health, workspace_string):
                break
            time.sleep(0.08)
        else:
            raise RuntimeError(f"Dashboard did not start. See {log_path}.")

    url = f"http://127.0.0.1:{selected_port}/"
    if should_open:
        webbrowser.open(url, new=2)
    return url


def serve(workspace: Path, port: int) -> None:
    assets_directory = Path(__file__).resolve().parent.parent / "assets" / "dashboard"
    if not (assets_directory / "index.html").is_file():
        raise FileNotFoundError(f"Dashboard assets not found: {assets_directory}")
    context = DashboardContext(workspace=workspace, assets_directory=assets_directory)
    server = ThreadingHTTPServer(("127.0.0.1", port), make_handler(context))
    print(f"Job-search dashboard: http://127.0.0.1:{port}/", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path, help="Job-search workspace containing job-search-config.json")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help=f"Preferred loopback port (default: {DEFAULT_PORT})")
    parser.add_argument("--serve", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--open", action="store_true", help="Open the dashboard in the default browser")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    workspace = args.workspace.expanduser().resolve()
    if not workspace.is_dir():
        print(f"Workspace does not exist: {workspace}", file=sys.stderr)
        return 2
    if args.port < 1024 or args.port > 65535:
        print("Port must be between 1024 and 65535.", file=sys.stderr)
        return 2
    if args.serve:
        serve(workspace, args.port)
        return 0
    try:
        print(launch(workspace, args.port, args.open))
    except RuntimeError as error:
        print(str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
