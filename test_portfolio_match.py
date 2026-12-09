from copy import deepcopy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import portfolio_match as matching


class PortfolioMatchTests(unittest.TestCase):
    def setUp(self):
        self.original_root = matching.ROOT
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        shutil.copytree(matching.ROOT / "examples", self.root / "examples")
        shutil.copytree(matching.ROOT / "portfolios", self.root / "portfolios")
        patcher = patch.object(matching, "ROOT", self.root)
        patcher.start()
        self.addCleanup(patcher.stop)

    def proposal(self):
        packet = matching.load_packet("doordash")
        packet["project_order"] = [
            {"project_id": project["id"], "rank": rank, "reason": "Demonstrated product behavior"}
            for rank, project in enumerate(packet["portfolio"]["projects"], 1)
        ]
        packet["mappings"] = [
            {"requirement_index": index, "requirement": text, "status": "gap",
             "evidence": [], "explanation": "The summary does not establish this requirement."}
            for index, text in enumerate(packet["job"]["required"])
        ]
        packet["preparation_questions"] = ["Confirm contribution and Figma use."]
        return packet

    def test_real_inputs_and_cli(self):
        packet = matching.load_packet("doordash")
        self.assertEqual(len(packet["portfolio"]["projects"]), 2)
        self.assertEqual(len(packet["job"]["required"]), 4)
        result = subprocess.run(
            [sys.executable, str(self.original_root / "portfolio_match.py"), "load", "doordash"],
            capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(result.stdout)["posting_id"], "doordash")
        legacy = matching.load_packet("doordash", "output.json")
        self.assertIn("required", legacy["job"])

    def test_portfolio_duplicate_ids_and_bad_schema(self):
        original = matching.load_packet("doordash")["portfolio"]
        altered = deepcopy(original)
        altered["projects"].append(deepcopy(altered["projects"][0]))
        with self.assertRaisesRegex(ValueError, "Duplicate project"):
            matching.validate_portfolio(altered)
        altered = deepcopy(original)
        altered["projects"][0]["evidence"].append(deepcopy(altered["projects"][0]["evidence"][0]))
        with self.assertRaisesRegex(ValueError, "Duplicate evidence"):
            matching.validate_portfolio(altered)
        altered = deepcopy(original)
        altered["projects"][0]["evidence"][0]["source"] = ""
        with self.assertRaises(ValueError):
            matching.validate_portfolio(altered)

    def test_pending_and_unknown_evidence(self):
        for evidence_id in ("user-testing", "made-up"):
            record = self.proposal()
            record["mappings"][0].update(
                status="supported",
                evidence=[{"project_id": "motion-kitchen", "evidence_id": evidence_id}])
            with self.assertRaisesRegex(ValueError, "documented fact"):
                matching.validate_match(record, matching.load_packet("doordash"))

    def test_missing_and_duplicate_requirements_and_project_order(self):
        packet = matching.load_packet("doordash")
        record = self.proposal()
        record["mappings"].pop()
        with self.assertRaisesRegex(ValueError, "every required"):
            matching.validate_match(record, packet)
        record = self.proposal()
        record["mappings"][1]["requirement_index"] = 0
        with self.assertRaisesRegex(ValueError, "unique"):
            matching.validate_match(record, packet)
        record = self.proposal()
        record["project_order"][1]["project_id"] = "motion-kitchen"
        with self.assertRaisesRegex(ValueError, "duplicate project"):
            matching.validate_match(record, packet)

    def test_all_gaps_save_and_retry(self):
        record = self.proposal()
        saved = self.root / matching.save_match("demo", record, "doordash")
        original = saved.read_bytes()
        self.assertEqual(json.loads(original), record)
        with self.assertRaisesRegex(ValueError, "already exists"):
            matching.save_match("demo", record, "doordash")
        self.assertEqual(saved.read_bytes(), original)

    def test_changed_sources(self):
        record = self.proposal()
        path = self.root / "portfolios/course-projects.json"
        path.write_text(path.read_text() + "\n")
        with self.assertRaisesRegex(ValueError, "sources changed"):
            matching.save_match("stale", record, "doordash")
        self.assertFalse((self.root / "matches").exists())

    def test_paths_symlinks_and_missing_inputs(self):
        for posting_id, version, portfolio in (
            ("../outside", "output.json", "course-projects.json"),
            ("doordash", "../output.json", "course-projects.json"),
            ("doordash", "output.json", "../secret.json"),
        ):
            with self.assertRaises(ValueError):
                matching.load_packet(posting_id, version, portfolio)
        with self.assertRaisesRegex(ValueError, "missing"):
            matching.load_packet("missing")
        target = self.root / "portfolios/course-projects.json"
        backup = self.root / "portfolio-backup.json"
        target.rename(backup)
        target.symlink_to(backup)
        with self.assertRaises(ValueError):
            matching.load_packet("doordash")

    def test_partial_support_requires_valid_references(self):
        packet = matching.load_packet("doordash")
        record = self.proposal()
        record["mappings"][3].update(
            status="partial",
            evidence=[{"project_id": "motion-kitchen", "evidence_id": "interactive-prototypes"}],
            explanation="Working prototypes are documented; Figma use is still open.")
        matching.validate_match(record, packet)
        record["mappings"][3]["evidence"] = []
        with self.assertRaisesRegex(ValueError, "need evidence"):
            matching.validate_match(record, packet)


if __name__ == "__main__":
    unittest.main()
