# SPDX-License-Identifier: MPL-2.0
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import issue_groups as plan


class IssueGroups(unittest.TestCase):
    def test_inventory(self):
        issues = [n for group in plan.GROUPS.values() for n in group.issues]
        self.assertEqual(len(issues), len(set(issues)))
        self.assertFalse(plan.HELD.intersection(issues))
        for group in plan.GROUPS.values():
            self.assertTrue(group.checks)
            for path in group.checks:
                self.assertTrue((ROOT / path).is_file(), path)

    def test_only_live_issues_and_no_unclassified_work_lost(self):
        text = plan.report({161, 181, 178, 68, 99999}, [])
        self.assertIn("#161, #181", text)
        self.assertIn("Open laten", text)
        self.assertIn("#68", text)
        self.assertIn("#178", text)
        self.assertIn("Nog indelen", text)
        self.assertIn("#99999", text)
        self.assertNotIn("#177", text)
        self.assertNotIn("#129", text)

    def test_shared_changes_expand_the_checks(self):
        checks = plan.checks_for(["exchange/ifcx/bim_file.dl"])
        self.assertIn("exchange/ifcx/tests/ifcx_validation.dl", checks)
        self.assertIn("automation/tests/api_save_refused.dl", checks)
        self.assertIn("structural/steel/tests/steel_library.dl", checks)
        for shared in ("units/files/seam.txt", "bim/bim_model.dl", "unknown/file.dl"):
            self.assertEqual(plan.checks_for([shared]), plan.all_checks())
        self.assertEqual(plan.checks_for([r"views\sheets\foo.dl"]),
                         plan.checks_for(["views/sheets/foo.dl"]))
