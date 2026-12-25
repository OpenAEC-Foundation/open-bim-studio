# SPDX-FileCopyrightText: Open BIM Studio contributors
# SPDX-License-Identifier: MPL-2.0
"""Keep the inventory tied to actual inputs without making a legal assessment."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[2]


class LicenceInventoryTests(unittest.TestCase):
    def test_existing_notices_and_locked_packages_are_accounted_for(self):
        inventory = (ROOT / "docs/notes/licences.md").read_text(encoding="utf-8")
        for path in (ROOT / "installer/licenses").glob("*.txt"):
            self.assertIn(path.name, inventory)
        for path in (ROOT / "ui/shell/fonts").glob("*.ttf"):
            self.assertIn(path.name, inventory)
        self.assertIn("ui/shell/icons/README.md", inventory)
        lock = (ROOT / "exchange/ifcx/save/Cargo.lock").read_text(encoding="utf-8")
        packages = re.findall(r'^name = "([^"]+)"\nversion = "([^"]+)"', lock, re.M)
        self.assertIn("ifcx-save", dict(packages))
        for name, version in packages:
            self.assertIn(f"{name} {version}", inventory)
        self.assertIn("licences.md", (ROOT / "docs/risks.md").read_text(encoding="utf-8"))
        for path in re.findall(r"\]\(([^)]+)\)", inventory):
            if "://" not in path:
                self.assertTrue((ROOT / "docs/notes" / path).exists(), path)

    def test_check_is_manual_read_only_and_runs_the_real_linter(self):
        workflow = (ROOT / ".github/workflows/reuse.yml").read_text(encoding="utf-8")
        self.assertIn("workflow_dispatch:", workflow)
        self.assertNotRegex(workflow, r"(?m)^\s*(push|pull_request|schedule|workflow_run):")
        self.assertIn("contents: read", workflow)
        self.assertIn("reuse lint", workflow)
        self.assertNotIn("continue-on-error", workflow)
        self.assertNotIn("|| true", workflow)

    def test_mpl_notice_matches_source_license(self):
        def normalized(path):
            return " ".join((ROOT / path).read_text(encoding="utf-8").split())
        self.assertEqual(normalized("LICENSE"), normalized("LICENSES/MPL-2.0.txt"))
