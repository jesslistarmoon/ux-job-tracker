"""Regression checks for shortlist loading and saving."""

from copy import deepcopy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import shortlist


class ShortlistTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        shutil.copytree(shortlist.ROOT / "examples", self.root / "examples")
        shutil.copy(shortlist.ROOT / "criteria.md", self.root)
        self.original_root = shortlist.ROOT
        self.patch = patch.object(shortlist, "ROOT", self.root)
        self.patch.start()
        self.addCleanup(self.patch.stop)

    def proposal(self):
        batch = shortlist.load_batch()
        ranked = []
        excluded = []
        for posting in batch["postings"]:
            review = posting["review"]
            if shortlist.eligibility(review) == "ineligible" or review["status"] == "skip":
                excluded.append({"id": posting["id"], "reason": "Known eligibility blocker"})
            else:
                ranked.append({"id": posting["id"], "rank": len(ranked) + 1,
                               "reasons": ["Work matches the criteria"],
                               "checks": ["Confirm eligibility and availability"]})
        return dict(batch, ranked=ranked, excluded=excluded)

    def test_real_batches_and_legacy_records(self):
        self.assertEqual(len(shortlist.load_batch()["postings"]), 10)
        original = shortlist.load_batch("output.json")
        self.assertEqual(len(original["postings"]), 10)
        self.assertEqual(shortlist.eligibility(original["postings"][0]["review"]), "uncertain")

    def test_missing_and_malformed_versions(self):
        source = self.root / "examples/aclu/output-revised.json"
        source.unlink()
        with self.assertRaisesRegex(ValueError, "aclu"):
            shortlist.load_batch()
        source.write_text("{}")
        with self.assertRaisesRegex(ValueError, "aclu"):
            shortlist.load_batch()

    def test_save_and_duplicate_preserve_complete_file(self):
        record = self.proposal()
        path = self.root / shortlist.save_shortlist("demo", record)
        original = path.read_bytes()
        self.assertEqual(json.loads(original), record)
        with self.assertRaisesRegex(ValueError, "already exists"):
            shortlist.save_shortlist("demo", record)
        self.assertEqual(path.read_bytes(), original)

    def test_coverage_duplicates_and_ranks(self):
        record = self.proposal()
        batch = shortlist.load_batch()
        missing = deepcopy(record)
        missing["ranked"].pop()
        with self.assertRaisesRegex(ValueError, "Every posting"):
            shortlist.validate_shortlist(missing, batch)
        duplicate = deepcopy(record)
        duplicate["excluded"].append({"id": duplicate["ranked"][0]["id"], "reason": "duplicate"})
        with self.assertRaisesRegex(ValueError, "more than once"):
            shortlist.validate_shortlist(duplicate, batch)
        bad_rank = deepcopy(record)
        bad_rank["ranked"][0]["rank"] = True
        with self.assertRaisesRegex(ValueError, "consecutive"):
            shortlist.validate_shortlist(bad_rank, batch)

    def test_ineligible_skipped_and_uncertain_rules(self):
        record = self.proposal()
        excluded = record["excluded"].pop()
        record["ranked"].append({"id": excluded["id"], "rank": len(record["ranked"]) + 1,
                                 "reasons": ["test"], "checks": ["test"]})
        with self.assertRaisesRegex(ValueError, "must be excluded"):
            shortlist.validate_shortlist(record, shortlist.load_batch())
        record = self.proposal()
        record["ranked"][0]["checks"] = []
        with self.assertRaisesRegex(ValueError, "eligibility check"):
            shortlist.validate_shortlist(record, shortlist.load_batch())
        record = self.proposal()
        batch = shortlist.load_batch()
        posting_id = record["ranked"][0]["id"]
        for posting in batch["postings"]:
            if posting["id"] == posting_id:
                posting["review"]["status"] = "skip"
        record["postings"] = batch["postings"]
        with self.assertRaisesRegex(ValueError, "must be excluded"):
            shortlist.validate_shortlist(record, batch)

    def test_changed_criteria_or_source_rejected(self):
        record = self.proposal()
        criteria = self.root / "criteria.md"
        criteria.write_text(criteria.read_text() + "\nPrefer remote.\n")
        with self.assertRaisesRegex(ValueError, "criteria_sha256"):
            shortlist.save_shortlist("changed", record)
        record = self.proposal()
        source = self.root / "examples/aclu/output-revised.json"
        source.write_text(source.read_text() + "\n")
        with self.assertRaisesRegex(ValueError, "postings"):
            shortlist.save_shortlist("changed", record)
        self.assertFalse((self.root / "shortlists").exists())

    def test_paths_and_symlinks(self):
        record = self.proposal()
        with self.assertRaises(ValueError):
            shortlist.save_shortlist("../outside", record)
        with self.assertRaises(ValueError):
            shortlist.load_batch("../output.json")
        target = self.root / "examples/aclu/output-revised.json"
        backup = self.root / "record.json"
        target.rename(backup)
        target.symlink_to(backup)
        with self.assertRaises(ValueError):
            shortlist.load_batch()

    def test_all_excluded_is_valid(self):
        record = self.proposal()
        record["excluded"] += [{"id": entry["id"], "reason": "User excluded this role"}
                               for entry in record["ranked"]]
        record["ranked"] = []
        shortlist.save_shortlist("empty-shortlist", record)
        self.assertEqual(json.loads((self.root / "shortlists/empty-shortlist.json").read_text())["ranked"], [])

    def test_cli_entry_points(self):
        load = subprocess.run([sys.executable, str(self.original_root / "shortlist.py"), "load"],
                              capture_output=True, text=True, check=True)
        batch = json.loads(load.stdout)
        self.assertEqual(len(batch["postings"]), 10)
        failed = subprocess.run([sys.executable, str(self.original_root / "shortlist.py"), "save", "../bad"],
                                input="{}", capture_output=True, text=True)
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn("Shortlist failed", failed.stderr)


if __name__ == "__main__":
    unittest.main()
