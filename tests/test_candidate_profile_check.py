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
                "fact_bank_path": "data/resume-facts.json",
            }
        )
        profile["job_search"]["target_titles"] = ["Product Manager"]
        profile["job_search"]["work_modes"] = ["remote"]
        profile_path.write_text(json.dumps(profile), encoding="utf-8")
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

    def test_legacy_profile_warns_but_does_not_block(self):
        temporary, workspace = self.make_ready_base(referrals_required=False)
        self.addCleanup(temporary.cleanup)

        returncode, result = self.run_checker(workspace)

        self.assertEqual(returncode, 0)
        self.assertTrue(result["complete"])
        self.assertTrue(any("partially seeded" in warning for warning in result["warnings"]))


if __name__ == "__main__":
    unittest.main()
