import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


PLUGIN_ROOT = Path(__file__).resolve().parents[1]
INITIALIZER = PLUGIN_ROOT / "scripts" / "init_job_search_workspace.py"
INGESTER = PLUGIN_ROOT / "scripts" / "ingest_resume.py"
RENDERER = PLUGIN_ROOT / "scripts" / "render_resume.py"
CHECKER = PLUGIN_ROOT / "scripts" / "check_candidate_profile.py"


class ResumeWorkflowTests(unittest.TestCase):
    def make_workspace(self):
        temporary = tempfile.TemporaryDirectory()
        workspace = Path(temporary.name)
        subprocess.run([sys.executable, str(INITIALIZER), str(workspace)], check=True, capture_output=True)
        return temporary, workspace

    def test_text_resume_ingestion_registers_source_and_extracted_text(self):
        temporary, workspace = self.make_workspace()
        self.addCleanup(temporary.cleanup)
        source = workspace.parent / f"{workspace.name}-resume.txt"
        source.write_text("Example Candidate\nProduct Manager at Example Co\n", encoding="utf-8")
        self.addCleanup(lambda: source.unlink(missing_ok=True))

        completed = subprocess.run(
            [sys.executable, str(INGESTER), str(workspace), str(source), "--canonical"],
            check=True,
            capture_output=True,
            text=True,
        )
        result = json.loads(completed.stdout)
        profile = json.loads((workspace / "candidate-profile.json").read_text(encoding="utf-8"))
        facts = json.loads((workspace / "data" / "resume-facts.json").read_text(encoding="utf-8"))

        self.assertEqual(profile["resume"]["canonical_source_id"], result["source_id"])
        self.assertTrue(profile["resume"]["sources"][0]["canonical"])
        self.assertEqual(facts["sources"][0]["ingestion_status"], "complete")
        self.assertTrue(facts["sources"][0]["canonical"])
        self.assertTrue((workspace / result["extracted_text_path"]).is_file())
        self.assertEqual(len(facts["sources"][0]["sha256"]), 64)

    @unittest.skipUnless(shutil.which("soffice"), "LibreOffice is required")
    def test_verified_facts_render_to_docx_and_pdf(self):
        try:
            import docx  # noqa: F401
            import pypdf  # noqa: F401
        except ImportError:
            self.skipTest("python-docx and pypdf are required")

        temporary, workspace = self.make_workspace()
        self.addCleanup(temporary.cleanup)
        source = workspace.parent / f"{workspace.name}-resume.txt"
        source.write_text("Example Candidate\nProduct Manager at Example Co\n", encoding="utf-8")
        self.addCleanup(lambda: source.unlink(missing_ok=True))
        ingested = subprocess.run(
            [sys.executable, str(INGESTER), str(workspace), str(source), "--canonical"],
            check=True,
            capture_output=True,
            text=True,
        )
        source_id = json.loads(ingested.stdout)["source_id"]

        profile_path = workspace / "candidate-profile.json"
        profile = json.loads(profile_path.read_text(encoding="utf-8"))
        required = ["identity", "resume", "standing_answers", "job_search", "approval_policy"]
        profile["setup"].update({
            "status": "complete",
            "required_sections": required,
            "completed_sections": required,
            "completed_at": "2026-08-15T12:00:00Z",
        })
        profile["identity"].update({
            "legal_name": "Example Candidate",
            "preferred_name": "Example Candidate",
            "canonical_email": "example@example.com",
            "phone": "555-0100",
        })
        profile["identity"]["location"].update({"city": "Los Angeles", "region": "CA", "country": "US"})
        profile["job_search"]["target_titles"] = ["Product Manager"]
        profile["job_search"]["work_modes"] = ["remote"]
        profile_path.write_text(json.dumps(profile), encoding="utf-8")

        facts_path = workspace / "data" / "resume-facts.json"
        facts = json.loads(facts_path.read_text(encoding="utf-8"))
        source_ref = {"source_id": source_id, "locator": "lines 1-2"}
        facts["positions"] = [{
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
        }]
        facts["bullets"] = [{
            "bullet_id": "example-impact",
            "position_id": "example-pm",
            "canonical_text": "Built and launched a customer-facing product using verified source evidence.",
            "variants": [],
            "metrics": [],
            "tags": ["product"],
            "source_refs": [source_ref],
            "verification_status": "verified",
            "approved_for_use": True,
            "notes": None,
            "custom_fields": {},
        }]
        facts["education"] = [{"institution": "Example University", "degree": "B.A."}]
        facts["skills"] = [{"category": "Product", "items": ["Strategy", "Experimentation"]}]
        facts_path.write_text(json.dumps(facts), encoding="utf-8")

        rendered = subprocess.run(
            [sys.executable, str(RENDERER), str(workspace), "--name", "Example_Candidate_Resume"],
            check=True,
            capture_output=True,
            text=True,
        )
        outputs = json.loads(rendered.stdout)
        self.assertTrue((workspace / outputs["docx_path"]).is_file())
        self.assertTrue((workspace / outputs["pdf_path"]).is_file())
        self.assertEqual(outputs["page_count"], 1)

        checked = subprocess.run(
            [sys.executable, str(CHECKER), str(workspace)],
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(checked.returncode, 0, checked.stdout + checked.stderr)
        self.assertTrue(json.loads(checked.stdout)["complete"])


if __name__ == "__main__":
    unittest.main()
