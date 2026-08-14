import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


PLUGIN_ROOT = Path(__file__).resolve().parents[1]
INITIALIZER = PLUGIN_ROOT / "scripts" / "init_job_search_workspace.py"


class LinkedInOutreachLedgerTests(unittest.TestCase):
    def test_template_and_schema_support_voice_learning(self):
        template = json.loads(
            (PLUGIN_ROOT / "assets" / "linkedin-outreach-ledger-template.json").read_text(encoding="utf-8")
        )
        schema = json.loads(
            (PLUGIN_ROOT / "assets" / "linkedin-outreach-ledger.schema.json").read_text(encoding="utf-8")
        )

        self.assertEqual(template["style_learnings"], [])
        self.assertIn("style_learnings", schema["properties"])
        contact_properties = schema["properties"]["contacts"]["items"]["properties"]
        self.assertIn("copy_history", contact_properties)
        version_types = contact_properties["copy_history"]["items"]["properties"]["version_type"]["enum"]
        self.assertEqual(
            version_types,
            ["assistant_draft", "user_edited_draft", "final_sent_copy"],
        )

    def test_initializer_seeds_voice_learning_ledger(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            subprocess.run([sys.executable, str(INITIALIZER), str(workspace)], check=True, capture_output=True)
            ledger = json.loads(
                (workspace / "referrals" / "linkedin-outreach-ledger.json").read_text(encoding="utf-8")
            )
            self.assertEqual(ledger["style_learnings"], [])


if __name__ == "__main__":
    unittest.main()
