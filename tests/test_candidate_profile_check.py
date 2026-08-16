import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


PLUGIN_ROOT = Path(__file__).resolve().parents[1]
INITIALIZER = PLUGIN_ROOT / "scripts" / "init_job_search_workspace.py"
CHECKER = PLUGIN_ROOT / "scripts" / "check_candidate_profile.py"


class CandidateProfileCheckTests(unittest.TestCase):
    def make_ready_base(self, referrals_required=True):
        temporary = tempfile.TemporaryDirectory()
        workspace = Path(temporary.name)
        subprocess.run([sys.executable, str(INITIALIZER), str(workspace)], check=True, capture_output=True)

        profile_path = workspace / "candidate-profile.json"
        profile = json.loads(profile_path.read_text(encoding="utf-8"))
        required = ["identity", "resume", "standing_answers", "job_search", "approval_policy"]
        if referrals_required:
            required.append("referrals")
        profile["setup"].update(
            {
                "status": "complete",
                "required_sections": required,
                "completed_sections": list(required),
                "completed_at": "2026-08-13T12:00:00-07:00",
            }
        )
        profile["identity"].update(
            {"legal_name": "Example Candidate", "preferred_name": "Example", "canonical_email": "example@example.com"}
        )
        profile["identity"]["location"]["country"] = "US"
        profile["resume"].update(
            {
                "source_directory": "resume-sources",
                "sources": [
                    {
                        "source_id": "manual-career-history",
                        "path": "manual",
                        "kind": "manual",
                        "label": "Manual career history",
                        "canonical": True,
                        "allowed_for_facts": True,
                    }
                ],
                "canonical_source_id": "manual-career-history",
                "fact_bank_path": "data/resume-facts.json",
                "generated_outputs": {
                    "docx_path": "resumes/tailored/canonical.docx",
                    "pdf_path": "resumes/tailored/canonical.pdf",
                    "page_count": 1,
                    "generated_at": "2026-08-13T12:00:00-07:00",
                },
            }
        )
        profile["job_search"]["target_titles"] = ["Product Manager"]
        profile["job_search"]["work_modes"] = ["remote"]
        profile_path.write_text(json.dumps(profile), encoding="utf-8")

        (workspace / "resumes" / "tailored" / "canonical.docx").write_bytes(b"test-docx")
        (workspace / "resumes" / "tailored" / "canonical.pdf").write_bytes(b"test-pdf")
        fact_path = workspace / "data" / "resume-facts.json"
        facts = json.loads(fact_path.read_text(encoding="utf-8"))
        source_ref = {"source_id": "manual-career-history", "locator": "candidate-provided history"}
        facts["sources"] = [
            {
                "source_id": "manual-career-history",
                "path": "manual",
                "kind": "manual",
                "label": "Manual career history",
                "canonical": True,
                "sha256": None,
                "ingestion_status": "manual",
                "ingested_at": "2026-08-13T12:00:00-07:00",
                "custom_fields": {},
            }
        ]
        facts["positions"] = [
            {
                "position_id": "example-pm",
                "organization": "Example Co",
                "title": "Product Manager",
                "start_date": "2020",
                "end_date": None,
                "location": "Remote",
                "source_refs": [source_ref],
                "verification_status": "verified",
                "approved_for_use": True,
                "custom_fields": {},
            }
        ]
        facts["bullets"] = [
            {
                "bullet_id": "example-impact",
                "position_id": "example-pm",
                "canonical_text": "Built and launched a verified example product.",
                "variants": [],
                "metrics": [],
                "tags": ["product"],
                "source_refs": [source_ref],
                "verification_status": "verified",
                "approved_for_use": True,
                "notes": None,
                "custom_fields": {},
            }
        ]
        fact_path.write_text(json.dumps(facts), encoding="utf-8")
        return temporary, workspace

    def run_checker(self, workspace):
        completed = subprocess.run(
            [sys.executable, str(CHECKER), str(workspace)],
            check=False,
            capture_output=True,
            text=True,
        )
        return completed.returncode, json.loads(completed.stdout)

    def test_new_profile_requires_completed_networking_setup(self):
        temporary, workspace = self.make_ready_base(referrals_required=True)
        self.addCleanup(temporary.cleanup)

        returncode, result = self.run_checker(workspace)

        self.assertEqual(returncode, 2)
        self.assertIn("linkedin_networking_profile.setup.status=complete", result["missing"])
        self.assertIn("linkedin_networking_profile.setup.user_intake_completed_at", result["missing"])

    def test_completed_networking_setup_passes(self):
        temporary, workspace = self.make_ready_base(referrals_required=True)
        self.addCleanup(temporary.cleanup)
        networking_path = workspace / "referrals" / "linkedin-networking-profile.json"
        networking = json.loads(networking_path.read_text(encoding="utf-8"))
        networking["setup"].update(
            {
                "status": "complete",
                "user_intake_completed_at": "2026-08-13T12:00:00-07:00",
                "linkedin_profile": {
                    "status": "declined",
                    "profile_url": None,
                    "checked_at": None,
                },
                "last_reviewed_at": "2026-08-13T12:00:00-07:00",
            }
        )
        networking_path.write_text(json.dumps(networking), encoding="utf-8")

        returncode, result = self.run_checker(workspace)

        self.assertEqual(returncode, 0)
        self.assertTrue(result["complete"])
        status = json.loads((workspace / "onboarding-status.json").read_text(encoding="utf-8"))
        self.assertTrue(status["ready"])
        self.assertEqual(status["progress_percent"], 100)
        self.assertEqual(status["sections"]["resume_outputs"]["status"], "ready")

    def test_legacy_profile_warns_but_does_not_block(self):
        temporary, workspace = self.make_ready_base(referrals_required=False)
        self.addCleanup(temporary.cleanup)

        returncode, result = self.run_checker(workspace)

        self.assertEqual(returncode, 0)
        self.assertTrue(result["complete"])
        self.assertTrue(any("partially seeded" in warning for warning in result["warnings"]))

    def test_unverified_fact_bank_blocks_readiness(self):
        temporary, workspace = self.make_ready_base(referrals_required=False)
        self.addCleanup(temporary.cleanup)
        fact_path = workspace / "data" / "resume-facts.json"
        facts = json.loads(fact_path.read_text(encoding="utf-8"))
        facts["positions"] = []
        facts["bullets"] = []
        fact_path.write_text(json.dumps(facts), encoding="utf-8")

        returncode, result = self.run_checker(workspace)

        self.assertEqual(returncode, 2)
        self.assertIn("resume-facts.positions[verified_and_approved]", result["missing"])
        self.assertIn("resume-facts.bullets[verified_and_approved]", result["missing"])

    def test_invalid_profile_schema_returns_invalid_status(self):
        temporary, workspace = self.make_ready_base(referrals_required=False)
        self.addCleanup(temporary.cleanup)
        profile_path = workspace / "candidate-profile.json"
        profile = json.loads(profile_path.read_text(encoding="utf-8"))
        profile["resume"]["default_format"]["file_type"] = "rtf"
        profile_path.write_text(json.dumps(profile), encoding="utf-8")

        returncode, result = self.run_checker(workspace)

        self.assertEqual(returncode, 1)
        self.assertFalse(result["valid"])
        self.assertEqual(result["overall_status"], "invalid")
        status = json.loads((workspace / "onboarding-status.json").read_text(encoding="utf-8"))
        self.assertEqual(status["overall_status"], "invalid")


if __name__ == "__main__":
    unittest.main()
