import json
import subprocess
import sys
import unittest
from pathlib import Path


PLUGIN_ROOT = Path(__file__).resolve().parents[1]
INITIALIZER = PLUGIN_ROOT / "scripts" / "init_job_search_workspace.py"
PRIVACY_CHECK = PLUGIN_ROOT / "scripts" / "check_public_repo.py"


class PrivacyBoundaryTests(unittest.TestCase):
    def test_initializer_refuses_workspace_inside_plugin_repo(self):
        completed = subprocess.run(
            [sys.executable, str(INITIALIZER), str(PLUGIN_ROOT / "private-workspace-test")],
            check=False,
            capture_output=True,
            text=True,
        )

        self.assertNotEqual(completed.returncode, 0)
        self.assertIn("must be outside", completed.stderr)
        self.assertFalse((PLUGIN_ROOT / "private-workspace-test").exists())

    def test_public_repository_contains_no_candidate_workspace(self):
        completed = subprocess.run(
            [sys.executable, str(PRIVACY_CHECK)],
            check=False,
            capture_output=True,
            text=True,
        )
        result = json.loads(completed.stdout)

        self.assertEqual(completed.returncode, 0, result)
        self.assertTrue(result["safe_to_share"])
        self.assertEqual(result["violations"], [])


if __name__ == "__main__":
    unittest.main()
