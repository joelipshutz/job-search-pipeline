import json
import sys
import tempfile
import unittest
from pathlib import Path


PLUGIN_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLUGIN_ROOT / "scripts"))

import job_search_dashboard as dashboard  # noqa: E402


TRACKER = """# Example tracker

Last updated: 2026-08-13

## Overall application status — 2026-08-13

| Company | Role | Applied / staged | Latest evidence | Current stage | Referral status | Next action |
|---|---|---:|---|---|---|---|
| Example Co | Staff Product Manager | 2026-08-12 | Receipt received | **Submitted** | Drafted — unsent | Review referral note |
| Screen Co | Product Lead | Prior application | Recruiter emailed | **Recruiter screen — action needed** | Not applicable | Schedule call |

## Another section
"""


def record(job_id, company, role, status="Validated"):
    return {
        "job_id": job_id,
        "company": company,
        "role": role,
        "official_url": "https://example.com/job",
        "location": {"display": "Remote — US", "work_mode": "remote"},
        "compensation": {"display": "$200K–$250K"},
        "validation": {
            "status": "validated",
            "checked_at": "2026-08-13",
            "evidence": "Exact role and active application form were visible.",
            "active_application_surface": True,
        },
        "fit": {"score": 9.2, "rationale": ["Consumer product"], "gaps": []},
        "application": {"status": status, "applied_at": None, "resume_version": None, "answers_file": None},
        "referral": {"status": "Not started"},
    }


class DashboardTests(unittest.TestCase):
    def make_workspace(self):
        temporary = tempfile.TemporaryDirectory()
        workspace = Path(temporary.name)
        (workspace / "jobs" / "example").mkdir(parents=True)
        (workspace / "jobs" / "new-role").mkdir(parents=True)
        (workspace / "job-search-config.json").write_text(
            json.dumps({
                "tracker_path": "job-search-tracker.md",
                "jobs_directory": "jobs",
                "onboarding_status_path": "onboarding-status.json",
            }),
            encoding="utf-8",
        )
        onboarding = json.loads((PLUGIN_ROOT / "assets" / "onboarding-status-template.json").read_text(encoding="utf-8"))
        onboarding.update({"overall_status": "ready", "progress_percent": 100, "ready": True, "next_action": None})
        for section in onboarding["sections"].values():
            section["status"] = "ready"
        (workspace / "onboarding-status.json").write_text(json.dumps(onboarding), encoding="utf-8")
        (workspace / "job-search-tracker.md").write_text(TRACKER, encoding="utf-8")
        (workspace / "jobs" / "example" / "job.json").write_text(
            json.dumps(record("example", "Example Co", "Staff Product Manager", "Submitted")),
            encoding="utf-8",
        )
        (workspace / "jobs" / "new-role" / "job.json").write_text(
            json.dumps(record("new-role", "New Co", "Lead PM, Growth", "Materials drafted")),
            encoding="utf-8",
        )
        return temporary, workspace

    def test_pipeline_merges_tracker_and_structured_records(self):
        temporary, workspace = self.make_workspace()
        self.addCleanup(temporary.cleanup)

        payload = dashboard.load_pipeline(workspace)

        self.assertEqual(payload["summary"]["total"], 3)
        self.assertEqual(payload["summary"]["interviews"], 1)
        self.assertEqual(payload["summary"]["submitted"], 1)
        self.assertEqual(payload["summary"]["preparing"], 1)
        self.assertEqual(payload["warnings"], [])
        self.assertTrue(payload["onboarding"]["ready"])
        self.assertEqual(payload["onboarding"]["progress_percent"], 100)

        example = next(role for role in payload["roles"] if role["company"] == "Example Co")
        self.assertEqual(example["source_type"], "tracker_and_job_record")
        self.assertEqual(example["fit_score"], 9.2)
        self.assertTrue(example["needs_action"])

    def test_stage_normalization(self):
        self.assertEqual(dashboard.canonical_stage("Submitted — no response")["key"], "submitted")
        self.assertEqual(dashboard.canonical_stage("Recruiter screen — action needed")["group"], "interview")
        self.assertEqual(dashboard.canonical_stage("Materials drafted")["group"], "preparing")
        self.assertEqual(dashboard.canonical_stage("Rejected")["group"], "closed")
        self.assertEqual(dashboard.canonical_stage("Awaiting candidate review")["key"], "ready_for_review")

    def test_tracker_parser_reports_missing_table(self):
        with tempfile.TemporaryDirectory() as directory:
            tracker = Path(directory) / "tracker.md"
            tracker.write_text("# No pipeline here", encoding="utf-8")
            roles, _, warnings = dashboard.parse_tracker(tracker)
            self.assertEqual(roles, [])
            self.assertTrue(warnings)

    def test_dashboard_reuse_requires_current_version(self):
        workspace = "/tmp/example-workspace"
        current = {"workspace": workspace, "version": dashboard.SERVER_VERSION}
        stale = {"workspace": workspace, "version": "1.0.0"}
        wrong_workspace = {"workspace": "/tmp/other", "version": dashboard.SERVER_VERSION}

        self.assertTrue(dashboard.reusable_dashboard(current, workspace))
        self.assertFalse(dashboard.reusable_dashboard(stale, workspace))
        self.assertFalse(dashboard.reusable_dashboard(wrong_workspace, workspace))
        self.assertFalse(dashboard.reusable_dashboard(None, workspace))


if __name__ == "__main__":
    unittest.main()
